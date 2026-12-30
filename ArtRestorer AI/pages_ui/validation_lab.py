"""Room VIII. Preview, compare and review. No inference during navigation."""
import json
import math
import pandas as pd
import streamlit as st
from core import evidence as ev, ui, schemas
from core.config import Settings
from core.schemas import safe
from .atelier import configured, WORKS

s=st.session_state


def trial_plate(label,body):
    ui.html('<article class="trial"><div class="acc">'+safe(label)+'</div><p>'+safe(body)+'</p></article>')


def workspace(runs):
    cfg=configured()
    case=ev.TEMPLATES[st.selectbox('Study template',list(ev.TEMPLATES),
        format_func=lambda k:k+'  /  '+ev.TEMPLATES[k]['title'])]
    ui.html('<div class="caseband"><div class="acc">'+safe(case['region']+' · '+case['category'])+
            '</div><h2>'+safe(case['title'])+'</h2><p>'+safe(case['artwork_context'])+'</p></div>')
    left,right=st.columns([.9,1.25],gap='large')
    with left:
        trial_plate('v1 / Original',case['v1_original'])
        st.caption('Evaluation focus · '+case['evaluation_focus'])
    with right:
        trial_plate('v2 / Optimised',case['v2_optimised'])
    with st.expander('Version history & prompt changes'):
        for v in case['version_history']:
            st.write(v['version']+' · '+v['change'])
        st.code(ev.difference(case,case['v2_optimised']),language='diff',wrap_lines=True)
        for note in case['optimisation_notes']:
            st.write('• '+note)
    ui.section_eyebrow('II','Trial design')
    left,right=st.columns(2,gap='large')
    with left:
        temp=st.slider('Temperature',0.,1.,.3,.05)
        tokens=st.slider('Max Output Tokens',256,1800,850)
    with right:
        p=st.slider('Top-P',.1,1.,.9,.05)
        st.slider('Top-K · omitted',1,100,40,disabled=True,help='The OpenAI-compatible route skips Top-K.')
    params=dict(temperature=temp,max_tokens=tokens,top_p=p)
    choice=st.radio('Prompt selection',['v1','v2','Compare both','Custom'],horizontal=True)
    custom=st.text_area('Custom prompt',case['v2_optimised'],key='custom'+case['id'],max_chars=4000) if choice=='Custom' else ''
    versions=['v1','v2'] if choice=='Compare both' else [choice.lower()]
    blind=st.toggle('Blind A/B Review',disabled=len(versions)!=2) and len(versions)==2
    if choice=='Custom' and not custom.strip():
        st.info('Enter a custom instruction to preview it.')
        return
    try:
        model=cfg or Settings('','Unconfigured')
        bodies=[ev.preview(model,case,v,params,custom) for v in versions]
    except ValueError as exc:
        st.error(str(exc))
        return
    with st.expander('Dry-Run Prompt Preview · 0 API calls',expanded=False):
        st.caption('Approximation using four characters per input token. The offline model field is a placeholder.')
        for v,body in zip(versions,bodies):
            estimate=math.ceil(sum(len(m['content']) for m in body['messages'])/4)
            st.caption(f'{v} · about {estimate} input tokens')
            st.code(json.dumps(body,ensure_ascii=False,indent=2),language='json',wrap_lines=True)
    if not cfg:
        st.info('Offline · Inspect any payload above. Live trials require a configured local model. Previews create no scores or logs.')
        return
    st.caption(f'{cfg.model} · Uses up to {len(versions)} live API calls unless cached. A failed request stops the trial.')
    if st.button('Confirm live comparison' if len(versions)==2 else 'Confirm single live run',type='primary'):
        with st.spinner('Waiting for the local model…'):
            records,error=ev.execute(cfg,case,versions,params,custom,blind)
        runs.extend(records)
        if records:
            s.selected_batch=records[0]['batch']
        if error:
            ui.error_banner(error.status,error.detail,error.hint)


def review(group):
    masked=any(r['blind'] and not r['review'] for r in group)
    ui.section_eyebrow('III','Blind review' if masked else 'Response review',group[0]['title'])
    st.caption(ev.TEMPLATES[group[0]['scenario']]['evaluation_focus'])
    with st.form('judge'+group[0]['batch']):
        proposed=[]
        for col,r in zip(st.columns(len(group)),group):
            with col:
                label=('Response '+r['letter'] if r['blind'] else 'Response')
                if not masked:
                    label+=' · '+r['version']+(' · cached' if r['cached'] else '')
                trial_plate(label,r['answer'])
                old=r['review'] or {}
                scores={}
                checked=[]
                st.caption('1 = serious issues · 5 = strong evidence. Confirm each score individually.')
                for criterion in ev.RUBRIC:
                    key=r['id']+criterion
                    scores[criterion]=st.slider(criterion,1,5,old.get('scores',{}).get(criterion,3),key=key)
                    if st.checkbox('I checked '+criterion,criterion in old.get('checked',[]),key=key+'check'):
                        checked.append(criterion)
                notes=st.text_area('Evaluator notes',old.get('notes',''),key=r['id']+'notes',max_chars=3000)
                proposed.append(dict(scores=scores,checked=checked,notes=notes))
        if st.form_submit_button('Save review and reveal versions' if masked else 'Save review'):
            if any(v['checked']!=ev.RUBRIC for v in proposed):
                st.warning('Confirm all five criteria for each response before saving.')
            else:
                for r,v in zip(group,proposed):
                    r['review']=v
                st.rerun()


def chart(title,rows,color):
    if rows:
        st.caption(title)
        st.bar_chart(pd.DataFrame(rows,columns=['Trial','Value']),x='Trial',y='Value',color=color)


def evidence(runs):
    if any(r['blind'] and not r['review'] for r in runs):
        st.info('Save all pending blind reviews to reveal logs and enable downloads.')
        return
    ui.section_eyebrow('IV','Evidence register')
    st.caption('Imported records are unverified. Cache hits have no new latency or token usage. Missing counts are omitted.')
    st.dataframe(pd.DataFrame([ev.row(r) for r in runs]),hide_index=True,width='stretch')
    labels=[r['version']+' · '+r['id'][:6] for r in runs]
    left,right=st.columns(2)
    with left:
        chart('Live request time · ms',[(k,r['latency_ms']) for k,r in zip(labels,runs) if not r['cached']],ev.COLORS[0])
        chart('Unverified source IDs per response',[(k,len(r['dropped_source_ids'])) for k,r in zip(labels,runs)],ev.COLORS[2])
    with right:
        chart('Reported total tokens',[(k,r['usage']['total_tokens']) for k,r in zip(labels,runs)
                                        if not r['cached'] and 'total_tokens' in r['usage']],ev.COLORS[3])
        scores={}
        for r in runs:
            if r['review']:
                scores.setdefault(r['version'],[]).extend(r['review']['scores'].values())
        chart('Mean human rubric score by version · 1–5',[(k,sum(v)/len(v)) for k,v in scores.items()],ev.COLORS[1])
    with st.expander('Inspect payloads, review notes and dropped source IDs'):
        st.json(runs,expanded=False)
    with st.container(horizontal=True):
        for name,func,ext,mime in [('JSON evidence',ev.bundle,'json','application/json'),
                                   ('Markdown Evaluation Report',ev.markdown,'md','text/markdown'),
                                   ('CSV Testing Log',ev.csv_log,'csv','text/csv')]:
            st.download_button(name,func(runs),'validation.'+ext,mime,on_click='ignore')
        snapshot=json.loads(ev.bundle(runs))
        snapshot['journal']=json.loads(schemas.export_desk(s))
        st.download_button('Evidence + Journal',json.dumps(snapshot,ensure_ascii=False),
                           'research.json','application/json',on_click='ignore')


def validation_lab():
    runs=s.setdefault('validation_runs',[])
    ui.html('<div class="eyebrow">Lab & Info / Room 08</div><h1>AI Validation Laboratory</h1>')
    if not runs:
        ui.html('<div class="quietlab">Run a prompt template below to populate live evaluation data.</div>')
    with st.expander('Reload validation evidence'):
        file=st.file_uploader('JSON evidence bundle',type='json')
        if file and st.button('Merge evidence'):
            try:
                incoming=ev.read_bundle(file.getvalue())
                ids={r['id'] for r in runs}
                batches={r['batch'] for r in runs}
                if any(r['id'] not in ids and r['batch'] in batches for r in incoming):
                    raise ValueError('This file conflicts with a trial already on the desk.')
                desk=json.loads(file.getvalue()).get('journal')
                if desk is not None:
                    checked=schemas.read_desk(json.dumps(desk,ensure_ascii=False),WORKS)
                    schemas.merge_desk(s,checked)
                    s.desk_revision=s.get('desk_revision',0)+1
                runs.extend(r for r in incoming if r['id'] not in ids)
                st.success('Import complete. Existing trial IDs were kept.')
            except ValueError as exc:
                st.error(str(exc))
    ui.section_eyebrow('I','Prompt studies',str(len(ev.TEMPLATES))+' fictional cases')
    workspace(runs)
    if runs:
        groups={}
        for r in runs:
            groups.setdefault(r['batch'],[]).append(r)
        ids=list(reversed(groups))
        batch=st.selectbox('Trial to review',ids,key='selected_batch',
             format_func=lambda k:groups[k][0]['title']+' · '+k[:6]+(' · imported' if groups[k][0].get('imported') else ''))
        review(groups[batch])
        evidence(runs)
