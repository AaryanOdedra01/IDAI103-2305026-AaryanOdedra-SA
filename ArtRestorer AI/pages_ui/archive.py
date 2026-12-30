"""Browse the collection and carry an accession into the Atelier."""
import streamlit as st
from core import ui, image_tools as im
from core.schemas import safe
from .gallery import PERIODS, frame
from .atelier import WORKS, handoff, identify

s=st.session_state
FILTERS={'Movement':'movement','Period':'period','Geographic Region':'region','Medium':'medium'}


def favourite(wid):
    saved=s.setdefault('journal_favourites',[])
    if wid in saved:
        saved.remove(wid)
    else:
        saved.append(wid)


def inspect(wid):
    s.last_source=None
    ui.go('studio',wid)


def open_button(w):
    st.button('Inspect plate · '+w['id'],key='open'+w['id'],on_click=ui.go,args=('archive',w['id'],s.period))


def crop(img,key):
    region=st.selectbox('Detail region',list(im.REGIONS),key=key)
    ui.html('<figure class="studyplate"><img alt="'+safe(region)+' enlarged detail" src="'+
            im.data_uri(im.crop_detail_region(img,region))+'"><figcaption>'+safe(region)+' · enlarged detail</figcaption></figure>')


def detail(w):
    wid=w['id']
    st.button('← Collection index',on_click=ui.go,args=('archive','',s.period))
    left,right=st.columns([1.16,1],gap='large')
    img=im.load_artwork(w)
    with left:
        frame(w)
        if img.info.get('placeholder'):
            st.caption('Study plate only · original unavailable')
        if st.toggle('Enlargement & detail inspection'):
            crop(img,'archiveZoom')
        st.subheader('Colours in the reproduction')
        ui.swatch_strip([(p['tone']+' '+str(i+1),p['hex']) for i,p in enumerate(im.extract_palette(img))])
        st.write(w['pigment_notes'])
    with right:
        ui.html('<div class="acc">'+safe(w['movement'])+' / '+safe(w['region'])+'</div>')
        st.subheader(w['artist'])
        st.write(w['biography'])
        for title,field in [('Historical context','historical_context'),('Movement profile','movement_profile'),
                            ('Materials & techniques','techniques'),('Cultural significance','cultural_significance')]:
            ui.html('<h3>'+title+'</h3><p>'+safe(w[field])+'</p>')
        ui.epistemic_block('documented','Collection & acquisition',' · '.join(w[k] for k in
            ['repository','accession_code','credit','dimensions','license']),w['verification_note'])
        st.link_button('View institutional record ↗',w['source_url'])
    with st.container(horizontal=True):
        st.button('Remove from Favourites' if wid in s.get('journal_favourites',[]) else 'Save to Favourites',
                  on_click=favourite,args=(wid,))
        st.button('Inspect in Comparison Room',on_click=ui.go,args=('comparison',wid),type='primary')
        st.button('Open in Restoration Studio',on_click=inspect,args=(wid,))
        st.button('Consult Assistant',on_click=handoff,args=(identify(wid),wid))
    ui.section_eyebrow('II','Related artworks')
    for col,rid in zip(st.columns(2),w['related_ids']):
        with col:
            frame(WORKS[rid],aspect='5/3')
            open_button(WORKS[rid])


def clear():
    s.arch_filters={}
    for k in [*FILTERS,'query']:
        s.pop('idx_'+k,None)
    ui.go('archive')


def archive():
    ui.html('<div class="eyebrow">Archive / Room 04</div><h1>Interactive Art Archive</h1>')
    if s.work in WORKS:
        detail(WORKS[s.work])
        return
    filters=s.setdefault('arch_filters',{})
    if s.get('period_seen')!=s.period:
        filters.clear()
        s.period_seen=s.period
    items=ui.WORKS
    if s.period in PERIODS:
        st.caption('Grand Gallery selection · '+s.period)
        items=[items[i] for i in PERIODS[s.period]]
    s.setdefault('idx_query',filters.get('query',''))
    filters['query']=st.text_input('Search the collection',key='idx_query',placeholder='Artist, title, place, movement or accession')
    q=filters['query'].casefold().strip()
    items=[w for w in items if q in ' '.join(str(x) for x in w.values()).casefold()]
    for col,(label,k) in zip(st.columns(4),FILTERS.items()):
        values=['All']+sorted({w[k] for w in ui.WORKS})
        s.setdefault('idx_'+label,filters.get(label,st.query_params.get(k,'All')) if filters.get(label,st.query_params.get(k)) in values else 'All')
        choice=filters[label]=col.selectbox(label,values,key='idx_'+label)
        if choice!='All':
            items=[w for w in items if w[k]==choice]
    st.button('Clear filters',on_click=clear)
    mode=st.radio('Collection view',['Gallery Plates','Timeline','World Regions'],horizontal=True)
    ui.section_eyebrow('I',mode,f'{len(items)} of {len(WORKS)} works')
    if not items:
        st.info('No matching works. Try clearing a filter.')
    elif mode=='Timeline':
        for w in sorted(items,key=lambda x:x['sort_year']):
            with st.container(key='spine'+w['id']):
                ui.html('<div class="acc">'+safe(w['period'])+' · '+safe(w['movement'])+'</div>')
                l,r=st.columns([1,2])
                with l:
                    ui.html('<div class="studyplate"><img alt="'+safe(w['alt'])+'" src="'+im.data_uri(im.load_artwork(w))+'"></div>')
                with r:
                    st.subheader(w['title'])
                    st.write(w['artist']+' · '+w['date'])
                    with st.expander('Period notes'):
                        st.write(w['historical_context'])
                    open_button(w)
    elif mode=='World Regions':
        for region in sorted({w['region'] for w in items}):
            ui.html('<h2 class="geography">'+safe(region)+'</h2>')
            for w in items:
                if w['region']==region:
                    st.button(w['origin']+'  /  '+w['title']+'  →',on_click=ui.go,args=('archive',w['id'],s.period))
    else:
        for i in range(0,len(items),2):
            for col,w in zip(st.columns([1.12,1] if i%4==0 else [1,1.12],gap='large'),items[i:i+2]):
                with col:
                    frame(w)
                    open_button(w)
