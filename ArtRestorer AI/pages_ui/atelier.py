"""Shared session and catalogue boundaries for the Atelier."""
from copy import deepcopy
from uuid import uuid4
import json
import streamlit as st
from core import ui,config,llm_client
from core.schemas import safe,report_markdown
from core.prompts import REGISTRY

s=st.session_state
WORKS={w['id']:w for w in ui.WORKS}
SAMPLE='PREVIEW SAMPLE BRIEF (OFFLINE — NO LIVE AI)'
PIGMENTS={'Ultramarine':'#354785','Lead White':'#EAE4D4','Burnt Sienna':'#92472F',
          'Ochre':'#B78538','Verdigris':'#507F73','Carmine':'#87283D'}
SEVERITY=['Negligible','Minor','Moderate','Marked','Severe']
DAMAGE=['Flaking','Craquelure','Water staining','Yellowing varnish','Missing fragments',
        'Fading','Abrasion','Structural tear','Insect/mold','Inscription wear']
ZONES=['Unspecified','Upper left','Upper right','Centre','Lower left','Lower right','Border','Overall']
SAMPLES={'Renaissance panel':('AR-005','Flaking','Lower right','Ochre','A break interrupts the edge of the grain field.'),
         'Mughal folio':('AR-003','Fading','Border','Carmine','A section of the decorated margin has lost contrast.'),
         'Baroque canvas':('AR-002','Yellowing varnish','Overall','Ultramarine','A warm veil changes the apparent colour of the window light.'),
         'Japanese scroll':('AR-008','Abrasion','Centre','Lead White','An abraded patch crosses a pale wash.')}


def catalogue(wid):
    w=WORKS.get(wid)
    if not w:
        return None
    return {k:w[k] for k in ('id','artist','title','date','medium','institution','accession','credit')}


def identify(wid):
    w=WORKS[wid]
    return dict(title=w['title'],type={'AR-003':'Manuscript','AR-006':'Sculpture','AR-007':'Tilework',
        'AR-008':'Scroll'}.get(wid,'Painting'),artist=w['artist'],origin=w['origin'],period=w['date'],
        movement=w['movement'],materials=w['medium'],texture=w['techniques'],description=w['alt'],
        palette=w['pigment_notes'],damage=[],zone='Unspecified',location_notes='',severity='Negligible',
        missing='',focus='Digital restoration suggestions',depth='Curatorial Brief')


def configured():
    cfg=config.load()
    try:
        cfg.validate()
        return cfg if cfg.api_key else None
    except ValueError:
        return None


def offline():
    ui.html('<div class="offline">Offline study · No live AI. The local edition reads private settings from the environment or Streamlit Secrets. See the deployment notes in README.md and deploy.md.</div>')


def reference(answer):
    for wid in answer['references']:
        w=WORKS[wid]
        ui.html(f'<a href="{safe(w["source_url"])}" target="_blank" rel="noopener noreferrer">{safe(wid)} · The Met · {safe(w["title"])} ↗</a>')
    if not answer['references']:
        st.caption('No matching catalogue citation. Verify claims independently.')
    if answer['dropped_source_ids']:
        st.caption('Unverified references removed · '+str(len(answer['dropped_source_ids'])))


def save(bucket,record):
    s.setdefault(bucket,[]).append(deepcopy(record))
    st.toast('Saved in this session’s Conservation Journal.')


def actions(record,key,thread=False):
    chat='turns' in record or 'question' in record
    label='Save full conversation' if thread else ('Save consultation' if chat else 'Save to Conservation Journal')
    bucket='journal_conversations' if chat else 'journal_analyses'
    with st.container(horizontal=True):
        st.button(label,key=key+'save',on_click=save,args=(bucket,record))
        st.download_button('Download Markdown',report_markdown(record),f'{key}.md','text/markdown',key=key+'md',on_click='ignore')
        st.download_button('Download JSON',json.dumps(record,ensure_ascii=False,indent=2),f'{key}.json','application/json',key=key+'json',on_click='ignore')


def new_thread(context=None,wid='',lens=None):
    tid=uuid4().hex[:8]
    s.setdefault('threads',{})[tid]=dict(artwork=deepcopy(context or {}),record_id=wid,turns=[],
        lens=lens or next(iter(REGISTRY)),draft='')
    select_thread(tid)


def select_thread(tid):
    s.thread_id=tid
    t=s.threads[tid]
    s.active_artwork=deepcopy(t['artwork'])
    s.picker=tid
    s.query=t['draft']


def handoff(context,wid=''):
    new_thread(context,wid,context.get('focus'))
    ui.go('assistant')


def request(cfg,prompt,wid,parser,history=(),fresh=False,cap=1400):
    slot=st.empty()
    try:
        allowed=[wid] if wid in WORKS else []
        with slot.container():
            ui.loading_plate('Reading the dossier…')
        result=llm_client.generate(cfg,prompt,history=history,structured=True,allowed=allowed,fresh=fresh,max_tokens=cap)
        answer=parser(result['answer'],allowed)
        return dict(answer=answer,cached=result['cached'],mode='Local model · '+cfg.model,usage=result['usage'])
    except llm_client.ClientError as e:
        ui.error_banner(e.status,e.detail,e.hint)
    except ValueError:
        ui.error_banner('Incomplete study','Check the input length or structured reply.','No automatic retry was made.')
    finally:
        slot.empty()


def evidence(wid):
    w=WORKS.get(wid)
    return (f"{w['artist']} · {w['date']} · {w['medium']}. {w['institution']}, accession {w['accession']}."
            if w else 'No linked museum record. The supplied description is unverified.')


def cautions(a):
    if a['alternative_interpretations']:
        ui.epistemic_block('speculative','Other readings',' '.join(a['alternative_interpretations']))
    ui.epistemic_block('limitation','Uncertainties & limitations',' '.join(a['uncertainties_and_limitations']))
    reference(a)
