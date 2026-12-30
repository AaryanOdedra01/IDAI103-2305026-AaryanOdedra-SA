"""The Grand Gallery."""
import streamlit as st
from core import ui
from core.prompts import LENSES,TEMPLATES
from core.schemas import safe

WORKS=ui.WORKS
COLORS=[('Charcoal','#192017'),('Sage','#919F96'),('Ochre','#7E6D37'),('Slate','#6A888B'),('Pine','#4F6758')]
PERIODS={'Ancient & Classical':[5], 'Medieval & Manuscript':[6], 'Renaissance':[4],
         'East Asian Ink':[7], 'Baroque & Chiaroscuro':[1], 'South Asian Miniature & Fresco':[2,8],
         'Romanticism':[0], 'Impressionism & Modern':[3]}


def frame(w,**options):
    ui.artwork_frame(w['image_file'],w['alt'],w,**options)


def gallery():
    with st.container(key='intro'):
        a,b=st.columns([.88,1.12],gap='large',vertical_alignment='center')
        with a:
            ui.html('<div class="opening"><div class="eyebrow">Digital Conservation Archive</div>'
                    '<h1>Reading what<br>time has <em>obscured</em></h1>'+ui.brand('rule')+
                    '<p>Look closely at what survives. Explore the space between the museum record and a possible reconstruction.</p></div>')
            with st.container(horizontal=True,vertical_alignment='center'):
                st.button('Open Restoration Studio',type='primary',on_click=ui.go,args=('studio',WORKS[0]['id']))
                st.button('Explore Archive',type='tertiary',on_click=ui.go,args=('archive',))
        with b:
            state=st.session_state.get('condition','Restored view')
            frame(WORKS[0],size='hero',aged=state=='Damaged view')
            with st.container(key='switch',horizontal=True,vertical_alignment='center'):
                ui.html('<div class="eyebrow">Illustrative simulation</div>')
                st.radio('Plate condition',['Restored view','Damaged view'],horizontal=True,key='condition',label_visibility='collapsed')
            st.caption('The restored view shows the museum image. Only the fading and cracks are simulated.')
    stats=[(len(WORKS),'Archived works'),(len({w['movement'] for w in WORKS}),'Movements'),
           (len(LENSES),'Conservation lenses'),(len(TEMPLATES),'Validation prompts')]
    ui.html('<div class="index">'+''.join(f'<div><strong>{n:02}</strong>{title}</div>' for n,title in stats)+'</div>')
    ui.section_eyebrow('I','The collection wall','Three studies in light')
    with st.container(key='wall'):
        for col,index in zip(st.columns([1,.84,1.2],gap='medium'),[1,6,4]):
            with col:
                w=WORKS[index]
                frame(w)
                st.button('View archive record  →',key=w['id'],type='tertiary',on_click=ui.go,args=('archive',w['id']))
    ui.html("""<section class="manifest"><div class="eyebrow">II &nbsp; / &nbsp; Digital conservation manifesto</div>
<h2>What belongs to the work?</h2><div class="principles"><article><h3>Documented fact</h3><p>A date, a material, a collection record. Start with evidence another reader can find.</p></article>
<article><h3>Speculative reconstruction</h3><p>A missing passage may admit several readings. Keep each proposal visible as a hypothesis.</p></article>
<article><h3>Conservator oversight</h3><p>A screen cannot establish condition. Physical decisions belong to qualified conservators and the communities concerned.</p></article></div></section>""".replace('\n',''))
    ui.section_eyebrow('III','Periods & movements','Select a collection')
    with st.container(horizontal=True,key='ribbon'):
        for period in PERIODS:
            st.button(period,on_click=ui.go,args=('archive','',period))
    ui.section_eyebrow('IV','Artwork spotlight','Material studies')
    w=WORKS[3]
    left,right=st.columns([1.2,1],gap='large',vertical_alignment='center')
    with left:
        frame(w,size='spot')
    with right:
        ui.html('<div class="eyebrow">Saint-Rémy &nbsp; / &nbsp; 1889</div><h2>Following the wind</h2>'
                f'<p>{safe(w["historical_context"])}</p><p>{safe(w["techniques"])} The Met records its acquisition as “{safe(w["credit"])}”.</p>')
        ui.epistemic_block('limitation','Reading the painted surface',
             'A pale ridge may be a highlight or light catching raised paint. A photograph alone cannot distinguish those effects.')
        st.caption('Sampled image colours · Select a swatch for its HEX value. Pigment identities remain unverified.')
        ui.swatch_strip(COLORS)
        st.button('Inspect in Comparison Room',type='primary',on_click=ui.go,args=('comparison',w['id']))
