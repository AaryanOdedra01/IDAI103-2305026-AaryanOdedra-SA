"""Four-stage dossier with versioned study snapshots."""
import streamlit as st
from core import ui,schemas,prompts
from core.schemas import safe
from . import atelier as a

s=st.session_state
STAGES=['I. Identification','II. Historical & Material','III. Description & Condition','IV. Analysis Intent']
TYPES=['Painting','Manuscript','Sculpture','Tilework','Scroll','Fresco','Textile','Custom']


def reset(wid='',sample=''):
    values=dict.fromkeys(schemas.FIELDS,'')
    values.update(type='Painting',severity='Negligible',damage=[],zone='Unspecified',focus=prompts.LENSES[0],depth='Curatorial Brief')
    if sample:
        wid,loss,zone,pig,note=a.SAMPLES[sample]
    if wid:
        values.update(a.identify(wid))
    if sample:
        values.update(damage=[loss],zone=zone,location_notes=note,severity='Moderate',missing='Simulated loss of local detail')
    values.update(unknown=False,custom='',pigments=[pig] if sample and wid!='AR-008' else [])
    s.dossier=values
    s.link_id=wid
    s.example=sample
    s.stage=STAGES[0]
    s.study=None
    for k in values:
        s.pop('d_'+k,None)


def change(k):
    s.dossier[k]=s['d_'+k]


def bind(k):
    s.setdefault('d_'+k,s.dossier[k])
    return dict(key='d_'+k,on_change=change,args=(k,))


def entry(label,k):
    st.text_input(label,max_chars=220,**bind(k))


def jump(i):
    s.stage=STAGES[i]


def data():
    d=s.dossier
    return {**d,'artist':'Unknown' if d['unknown'] else d['artist'],
            'type':d['custom'] if d['type']=='Custom' else d['type'],
            'palette':', '.join(filter(None,[*d['pigments'],d['palette']]))}


def stage(i):
    if i==0:
        entry('Artwork title','title')
        st.selectbox('Artwork type',TYPES,**bind('type'))
        if s.dossier['type']=='Custom':
            entry('Custom artwork type','custom')
        st.toggle('Artist unknown',**bind('unknown'))
        if not s.dossier['unknown']:
            entry('Artist or attribution','artist')
        entry('Geographic & cultural origin','origin')
    elif i==1:
        entry('Historical period','period')
        entry('Artistic movement','movement')
        entry('Materials & medium','materials')
        st.pills('Pigment studies · illustrative colours',list(a.PIGMENTS),selection_mode='multi',**bind('pigments'))
        entry('Colour palette and observations','palette')
        entry('Brushwork & texture','texture')
    elif i==2:
        st.text_area('Artwork description',max_chars=1200,**bind('description'))
        st.pills('Damage type',a.DAMAGE,selection_mode='multi',**bind('damage'))
        st.selectbox('Damage location',a.ZONES,**bind('zone'))
        entry('Location notes','location_notes')
        st.pills('Reported severity',a.SEVERITY,required=True,**bind('severity'))
        entry('Missing elements','missing')
    else:
        st.selectbox('Desired output focus',prompts.LENSES,**bind('focus'))
        st.radio('Interpretation depth',list(prompts.DEPTHS),**bind('depth'))
        st.caption('Only the title and description are required. Leave uncertain details blank.')


def preview(d):
    filled=sum(bool(d[k]) and d[k]!='Unspecified' for k in schemas.FIELDS)
    value=(a.SEVERITY.index(d['severity'])+1)*20
    wid=s.link_id
    ui.html(f'<div class="dossier"><span class="acc">DOSSIER &nbsp; / &nbsp; {wid or "PRIVATE STUDY"}</span>'
            f'<h2>{safe(d["title"] or "Untitled work")}</h2><p>{safe(d["artist"] or "Attribution pending")}</p>'
            f'<small>Period &amp; medium</small><p>{safe(d["period"] or "Undated")} · {safe(d["materials"] or "Medium pending")}</p>'
            f'<small>Reported severity · {safe(d["severity"])}</small><div class="bar"><i style="width:{value}%"></i></div>'
            f'<small>Dossier · {filled} of 16 fields</small><div class="bar"><i style="width:{filled*6.25}%"></i></div></div>')
    st.caption('Condition details are fictional in sample cases.' if s.example else 'Reported condition is an observation, pending expert review.')
    if wid:
        w=a.WORKS[wid]
        ui.artwork_frame(w['image_file'],w['alt'],w)
    else:
        ui.epistemic_block('limitation','Reading the record','A written description cannot establish authenticity or treatment needs.')


def sample(d,wid):
    loc=d['zone'].lower()
    issue=d['damage'] or 'reported change'
    concept=f'For the {loc} area, consider a removable digital overlay to study {issue.lower()}. '+prompts.REGISTRY[d['focus']]['guide']
    label=(f'{d["title"]} invites a closer look at how the surface carries an image. In this illustrative study, '
           f'the viewer is asked to consider {issue.lower()} and compare a marked digital copy with the unchanged reference. '
           'The suggested reading is provisional. No physical intervention or authenticated reconstruction is represented here.')
    return schemas.parse_studio(dict(summary=f'Offline study of {issue.lower()} · {d["title"]}. '+d['description'],
        documented_context=a.evidence(wid),speculative_reconstruction=concept,
        pigment_and_materials=dict(observations=(d['materials']+' · '+d['palette']+'. Colour names do not identify chemical composition.'),
            palette=[dict(name=x,hex=y) for x,y in a.PIGMENTS.items() if x in d['palette']]),
        intervention_steps=[dict(step='Preserve the untouched reference.',rationale='A separate working copy keeps the study reversible.'),
            dict(step='Trace only observed edges on a labelled layer.',rationale='This keeps gaps distinct from inferred detail.'),
            dict(step='Request review by a conservator.',rationale='The proposed reading needs independent assessment.')],
        alternative_interpretations=['Leave the gap visible and compare it with a neutral digital mask.'],
        uncertainties_and_limitations=['Sample conditions are illustrative. No physical examination was performed.'],
        references=[wid] if wid else [],wall_placard=label),[wid] if wid else [])


def submit(live,cfg):
    try:
        d=schemas.dossier_data(data())
        wid=s.link_id
        if not d['type']:
            raise ValueError('Complete the custom type in stage I.')
    except ValueError as e:
        st.error(str(e))
        return
    result=(a.request(cfg,prompts.studio_prompt(d,a.catalogue(wid)),wid,schemas.parse_studio,cap=prompts.DEPTHS[d['depth']])
            if live else dict(answer=sample(d,wid),mode=a.SAMPLE))
    if result:
        s.study=dict(result,artwork=d,record_id=wid)
        s.pop('scholar',None)
        st.rerun()


def report(r):
    d,b=r['artwork'],r['answer']
    st.button('← Edit dossier',on_click=s.update,args=({'study':None},))
    ui.html('<div class="eyebrow">'+safe(r['mode'])+'</div><h2>'+safe(d['title'])+'</h2>')
    if r.get('cached'):
        st.caption('Cached from this session')
    lens=st.radio('Scholar Lens',['All Layers','Documented Fact Only','Speculative Concepts Only'],horizontal=True,key='scholar')
    if lens=='All Layers':
        ui.html('<p>'+safe(b['summary'])+'</p>')
    if lens!='Speculative Concepts Only':
        if r['record_id']:
            ui.epistemic_block('documented','Museum record',a.evidence(r['record_id']))
        if b['documented_context']!=a.evidence(r['record_id']):
            ui.epistemic_block('technical','Context for verification',b['documented_context'] or a.evidence(r['record_id']))
        elif not r['record_id']:
            ui.epistemic_block('limitation','Unverified description',a.evidence(''))
    if lens!='Documented Fact Only':
        ui.epistemic_block('speculative','Reconstruction concept',b['speculative_reconstruction'] or 'No proposal supplied.')
        if b['alternative_interpretations']:
            ui.epistemic_block('speculative','Alternative readings',' '.join(b['alternative_interpretations']))
        if lens=='All Layers':
            m=b['pigment_and_materials']
            ui.section_eyebrow('I','Pigment & materials')
            ui.html('<p>'+safe(m['observations'] or 'No observations supplied.')+'</p>')
            if m['palette']:
                ui.swatch_strip([(x['name'],x['hex']) for x in m['palette']])
            ui.section_eyebrow('II','Reversible digital study')
            for i,v in enumerate(b['intervention_steps'],1):
                ui.html(f'<h3>{i}. {safe(v["step"])}</h3><p>{safe(v["rationale"])}</p>')
    ui.epistemic_block('limitation','Limits of this reading',' '.join(b['uncertainties_and_limitations']))
    a.reference(b)
    st.button('Continue in AI Conservation Assistant',type='primary',on_click=a.handoff,args=(d,r['record_id']))
    a.actions(r,'study')
    with st.expander('Printable Museum Wall-Placard View'):
        ui.html('<article class="placard"><div class="acc">'+safe(r['mode'])+'</div><h3>'+safe(d['title'])+'</h3><p>'+safe(b['wall_placard'])+'</p></article>')
        st.download_button('Download printable HTML',schemas.placard_html(r),'placard.html','text/html',on_click='ignore')


def studio():
    source=s.work if s.work in a.WORKS else ''
    if 'dossier' not in s or source and s.get('last_source')!=source:
        reset(source)
    s.last_source=source
    ui.html('<div class="eyebrow">Atelier &nbsp; / &nbsp; Room 02</div><h1>Restoration Studio</h1>')
    if s.study:
        report(s.study)
        return
    cfg=a.configured()
    if not cfg:
        a.offline()
    st.caption('Sample dossiers · Choose a fictional condition study to replace the current draft.')
    with st.container(horizontal=True,key='presets'):
        for label in a.SAMPLES:
            st.button(label,on_click=reset,args=('',label))
        st.button('Blank dossier',on_click=reset)
    left,right=st.columns([3,2],gap='large')
    with left:
        with st.container(key='stages'):
            s.setdefault('stage',STAGES[0])
            i=STAGES.index(st.radio('Dossier stage',STAGES,key='stage',horizontal=True))
            stage(i)
            with st.container(horizontal=True):
                st.button('Back',disabled=i==0,on_click=jump,args=(i-1,))
                if i<3:
                    st.button('Next →',type='primary',on_click=jump,args=(i+1,))
                elif cfg and st.button('Generate study',type='primary'):
                    submit(True,cfg)
            if i==3 and st.button(a.SAMPLE,type='secondary' if cfg else 'primary'):
                submit(False,cfg)
    with right:
        preview(data())
