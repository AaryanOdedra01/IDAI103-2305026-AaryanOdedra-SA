"""Threaded correspondence. Requests occur only on a deliberate send or regenerate."""
from copy import deepcopy
import streamlit as st
from core import ui,schemas,prompts
from core.schemas import safe
from . import atelier as a

s=st.session_state


def current():
    return s.threads[s.thread_id]


def pick():
    a.select_thread(s.picker)


def start():
    t=current()
    a.new_thread(t['artwork'],t['record_id'])


def suggest(question,lens=None):
    t=current()
    if lens:
        t['lens']=lens
    s.query=t['draft']=question


def context(t):
    d=t['artwork']
    title=d.get('title','Free inquiry')
    ui.html('<div class="contextline"><span class="acc">ACTIVE ARTWORK</span><h3>'+safe(title)+'</h3>'+
            safe(' · '.join(filter(None,[d.get(k) for k in ('artist','period','materials')])))+'</div>')
    with st.expander('Edit or clear artwork context'):
        st.caption('Changing context starts a separate consultation. Earlier correspondence remains available.')
        with st.form('context-'+s.thread_id):
            new=deepcopy(d)
            for field,label in [('title','Artwork title'),('artist','Attribution'),('period','Period'),('materials','Medium'),('origin','Origin')]:
                new[field]=st.text_input(label,value=d.get(field,''),max_chars=220)
            new['description']=st.text_area('Description',value=d.get('description',''),max_chars=1200)
            new['location_notes']=st.text_area('Condition notes',value=d.get('location_notes',''),max_chars=320)
            if st.form_submit_button('Use edited context'):
                if new['title'].strip():
                    a.new_thread(new)
                    st.rerun()
                else:
                    st.error('Add a title or use Clear context.')
        st.button('Clear context',on_click=a.new_thread)


def rail():
    st.button('New Consultation',on_click=start,width='stretch')
    labels={k:v['artwork'].get('title','Free inquiry')[:32]+' · '+k[:4] for k,v in s.threads.items()}
    st.selectbox('Conversation',list(labels),key='picker',on_change=pick,format_func=labels.get)
    ui.html('<div class="eyebrow">15 conservation lenses</div>')
    for group,indices in prompts.THEMES.items():
        with st.expander(group):
            for index in indices:
                lens=prompts.LENSES[index-1]
                st.button(lens,key='lens'+str(index),on_click=suggest,args=(prompts.QUESTIONS[index-1],lens),width='stretch')


def run(t,cfg,regen=False):
    turns=t['turns']
    q=turns[-1]['question'] if regen else s.query.strip()
    lens=turns[-1]['lens'] if regen else t['lens']
    if not q:
        st.error('Write a question or choose a lens first.')
        return
    same=bool(turns and turns[-1]['question']==q and turns[-1]['lens']==lens and
              (regen or turns[-1]['mode'].startswith('Local model')==bool(cfg)))
    wid=t['record_id']
    if cfg:
        history=[dict(question=x['question'],summary=x['answer']['direct_answer'])
                 for x in (turns[:-1] if same else turns)[-2:] if x['mode'].startswith('Local model')]
        prompt=prompts.assistant_prompt(lens,q,t['artwork'],a.catalogue(wid))
        result=a.request(cfg,prompt,wid,schemas.parse_assistant,history,regen)
        if not result:
            return
    else:
        guide=prompts.REGISTRY[lens]['guide']
        result=dict(mode='Offline lens guide · No live AI',answer=schemas.parse_assistant(dict(
            direct_answer=guide,historical_context=a.evidence(wid),references=[wid] if wid else [],
            restoration_proposals=dict(documented=[a.evidence(wid)] if wid else [],speculative=[
                'Compare a labelled digital study against the unchanged reference. Avoid filling gaps without evidence.']),
            alternative_interpretations=['Keep an unresolved passage visible rather than guessing at lost details.'],
            uncertainties_and_limitations=['This is a prewritten lens guide. It has not analysed your question.']),
            [wid] if wid else []))
    entry=dict(result,question=q,lens=lens,artwork=deepcopy(t['artwork']),record_id=wid)
    if same:
        turns[-1]=entry
    else:
        turns.append(entry)
    t['draft']=''
    s.clear_query=True
    st.rerun()


def response(record,key,last):
    b=record['answer']
    ui.html('<article class="letter"><div class="acc">'+safe(record['mode'])+' · '+safe(record['lens'])+
            '</div><h3>'+safe(record['question'])+'</h3><p>'+safe(b['direct_answer'])+'</p></article>')
    with st.expander('Historical & Cultural Context'):
        ui.html('<p>'+safe(b['historical_context'] or 'No historical context supplied.')+'</p>')
    p=b['restoration_proposals']
    if record['record_id']:
        ui.epistemic_block('documented','Catalogue evidence',a.evidence(record['record_id']))
    if p['documented'] and p['documented']!=[a.evidence(record['record_id'])]:
        ui.epistemic_block('technical','Proposed evidence · verify against sources',' '.join(p['documented']))
    if p['speculative']:
        ui.epistemic_block('speculative','Restoration proposals',' '.join(p['speculative']))
    a.cautions(b)
    if last:
        for i,q in enumerate(b['suggested_followups']):
            st.button(q.replace('[','［').replace(']','］'),on_click=suggest,args=(q,),key=key+'next'+str(i))
    a.actions(record,key)


def walkthrough(t):
    with st.expander('Gemini API walkthrough · Offline demonstration',expanded=True):
        st.caption('Concept only · No API key used · No model response or assessment evidence generated')
        part=st.radio('Follow a consultation',['1 · Question','2 · Model role','3 · Review'],
                      horizontal=True,key='walk_part')
        if part.startswith('1'):
            st.write('A visitor selects an artwork and asks a question. Only the relevant text would be shared.')
            st.text(t['artwork'].get('title') or 'Example study · A faded miniature')
            st.text(s.get('query') or 'Could this pale patch be an intentional highlight?')
            st.caption('Use the question box below to preview your own wording here.')
        elif part.startswith('2'):
            st.write('In the proposed design, Gemini would receive the question, selected lens and relevant catalogue context. It would draft possible readings and identify evidence still needed.')
            st.text('Selected lens · '+t['lens'])
            st.write('The photograph stays outside this text consultation. A model cannot inspect the physical object.')
        else:
            st.caption('Handwritten example for the pale patch question · No live AI')
            ui.epistemic_block('documented','Observation','The example describes a pale patch. Its cause has not been established.')
            ui.epistemic_block('speculative','Possible readings','The artist may have left the paper bare for light. Surface wear could produce a similar effect.')
            ui.epistemic_block('limitation','What to verify','Compare an earlier photograph and ask a conservator to examine the surface. Check each citation against the museum record before saving any conclusion.')


def assistant():
    if not s.get('threads'):
        a.new_thread()
    if s.work in a.WORKS and s.work!=s.get('assistant_source'):
        a.new_thread(a.identify(s.work),s.work)
    s.assistant_source=s.work
    t=current()
    s.setdefault('picker',s.thread_id)
    if s.pop('clear_query',False):
        s.query=''
    s.setdefault('query',t['draft'])
    ui.html('<div class="eyebrow">Atelier &nbsp; / &nbsp; Room 03</div><h1>AI Conservation Assistant</h1>')
    context(t)
    walkthrough(t)
    cfg=a.configured()
    left,right=st.columns([1,2.45],gap='large')
    with left:
        with st.container(key='lensrail'):
            rail()
    with right:
        with st.container(key='correspondence'):
            if not cfg:
                a.offline()
                st.caption('Choose a lens for a prewritten study guide. Custom questions require a connected model.')
            turns=t['turns']
            for i,r in enumerate(turns):
                key=s.thread_id+'-'+str(i)
                if i<len(turns)-1:
                    with st.expander(f'Letter {i+1} · '+r['lens']):
                        response(r,key,False)
                else:
                    response(r,key,True)
                    if r.get('cached'):
                        st.caption('Cached from this session')
                        if cfg and st.button('Regenerate'):
                            run(t,cfg,True)
            ui.html('<h2>'+safe(t['lens'])+'</h2>')
            if not turns:
                st.button('Use suggested question',on_click=suggest,args=(prompts.REGISTRY[t['lens']]['question'],))
            t['draft']=st.text_area('Your question',key='query',max_chars=2000,placeholder='Which details should we examine first?')
            if st.button('Send consultation' if cfg else 'Preview offline lens guide',type='primary'):
                run(t,cfg)
            ui.html(f'<p class="acc">{s.get("live_calls",0)} live calls · {s.get("cache_hits",0)} cache hits · {s.get("total_tokens",0)} tokens</p>')
            if turns:
                a.actions(dict(artwork=t['artwork'],turns=turns),'conversation-'+s.thread_id,True)
