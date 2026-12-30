"""Shared gallery furniture and routing."""
import base64
import json
from pathlib import Path
from io import BytesIO
import random
import re
import streamlit as st
from PIL import Image, ImageDraw, ImageEnhance
from .schemas import safe
from .config import load
from . import llm_client

ASSETS=Path(__file__).resolve().parents[1]/'assets'
WORKS=json.loads(Path(__file__).with_name('data').joinpath('archive.json').read_text(encoding='utf8'))
WINGS={'Grand Gallery':['gallery'],'Atelier':['studio','assistant'],'Archive':['archive','comparison'],
       'Research':['journal','library'],'Lab & Info':['lab','about']}
ROOMS=dict(zip(sum(WINGS.values(),[]),['Grand Gallery','Restoration Studio','AI Conservation Assistant',
    'Interactive Art Archive','Restoration Comparison','Conservation Journal','Research Library',
    'AI Validation Laboratory','About the Project']))
s=st.session_state


def html(value):
    st.markdown(value,unsafe_allow_html=True)


def brand(name):
    return (ASSETS/'brand'/(name+'.svg')).read_text(encoding='utf8').strip()


def uri(data,fmt='svg+xml'):
    return 'data:image/'+fmt+';base64,'+base64.b64encode(data).decode()


PREFERENCES={'large-text':'Text size · Default 16px / Larger 18px',
             'reduce-motion':'Reduce motion · Auto / Always on',
             'high-contrast':'High contrast borders · Standard / Enhanced'}


def preference_classes(state):
    return ' '.join(k for k in PREFERENCES if state.get(k))


def set_pref(key,widget):
    s[key]=s[widget]


def preferences(prefix):
    for key,label in PREFERENCES.items():
        widget=prefix+'-'+key
        s[widget]=s.get(key,False)
        st.toggle(label,key=widget,on_change=set_pref,args=(key,widget))


def mount():
    mode=preference_classes(s)
    css=(ASSETS/'style.css').read_text(encoding='utf8').replace('GRAIN',uri(brand('grain').encode()))
    html(f'<style>{css}</style><span class="prefs {mode}"></span>')


def go(room,work='',period=''):
    s.route=room
    s.work=work
    s.period=period
    s.wing=next(w for w,v in WINGS.items() if room in v)
    s['rooms-'+s.wing]=room
    st.query_params.from_dict({k:v for k,v in dict(room=room,work=work,period=period).items() if v})


def change_wing():
    go(WINGS[s.wing][0])


def change_room():
    go(s['rooms-'+s.wing],s.get('work',''),s.get('period',''))


def render_masthead(active_wing=None,active_room=None):
    room=st.query_params.get('room',active_room or WINGS.get(active_wing,['gallery'])[0])
    if room not in ROOMS:
        room='gallery'
    wing=next(w for w,v in WINGS.items() if room in v)
    key='rooms-'+wing
    s.work=st.query_params.get('work','')
    s.period=st.query_params.get('period','')
    s.route=room
    s.wing=wing
    s[key]=room
    with st.container(key='mast'):
        l,r=st.columns([1,2.25],vertical_alignment='center')
        with l:
            html('<div class="wordmark">'+brand('logo')+'<div>ArtRestorer <i>AI</i></div></div>')
        r.radio('Museum wings',list(WINGS),key='wing',horizontal=True,label_visibility='collapsed',on_change=change_wing)
    if len(WINGS[wing])>1:
        with st.container(key='subnav'):
            st.radio('Choose a room',WINGS[wing],key=key,format_func=ROOMS.get,horizontal=True,
                     label_visibility='collapsed',on_change=change_room)
    return room


def fallback_plate():
    return uri(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 440" role="img"><title>Plate awaiting photography</title><rect width="600" height="440" fill="#e4dac4"/><path d="M190 320V190a110 110 0 01220 0v130zM200 310V190a100 100 0 01200 0v120z" fill="none" stroke="#76581b"/><path d="M0 302Q230 143 350 295T600 251V440H0Z" fill="#76581b" opacity=".14"/><text x="300" y="220" text-anchor="middle" font-family="Georgia" font-size="21" fill="#5e1922">Plate awaiting photography</text></svg>')


@st.cache_data(show_spinner=False)
def plate(path,mtime,aged):
    try:
        with Image.open(path) as source:
            img=source.convert('RGB')
        if not aged:
            return uri(Path(path).read_bytes(),'webp')
        img=ImageEnhance.Color(img).enhance(.43)
        img=Image.blend(img,Image.new('RGB',img.size,'#987039'),.32)
        rng=random.Random(16)
        draw=ImageDraw.Draw(img,'RGBA')
        for _ in range(240):
            x,y=rng.randrange(img.width),rng.randrange(img.height)
            for _ in range(12):
                a,b=x+rng.randint(-5,6),y+rng.randint(1,10)
                draw.line((x,y,a,b),(36,18,8,90))
                x,y=a,b
        buf=BytesIO()
        img.save(buf,'WEBP',quality=84)
        return uri(buf.getvalue(),'webp')
    except (OSError,ValueError):
        return fallback_plate()


def artwork_frame(img_src,alt,plaque_dict,size='standard',aspect='auto',aged=False):
    w=plaque_dict
    path=ASSETS/'artworks'/Path(img_src).name
    img=plate(str(path),path.stat().st_mtime_ns,aged) if path.is_file() else fallback_plate()
    tag=''
    if img.startswith('data:image/svg'):
        alt='Catalogue image unavailable. Archival placeholder.'
    elif aged:
        tag='<span class="tag">Simulated damage</span>'
    aspect=aspect if re.fullmatch(r'\d+/\d+',aspect) else 'auto'
    corners=brand('corner')*2 if size in ('hero','spot') else ''
    href=w['source_url']
    label=safe(w['artist'])+(' ('+safe(w['dates'])+')' if w['dates'] else '')
    html(f'<figure class="plate {safe(size)}"><div class="mat">{corners}<div class="window" style="aspect-ratio:{aspect}">'
         f'<img alt="{safe(alt)}" src="{img}">{tag}</div></div>'
         f'<figcaption><span class="acc">{safe(w["id"])} &nbsp; / &nbsp; {safe(w["date"])}</span>'
         f'<h3>{safe(w["title"])}</h3><b>{label}</b> · {safe(w["medium"])} · {safe(w["origin"])}<br>'
         f'<a href="{safe(href)}" target="_blank" rel="noopener noreferrer">The Met · {safe(w["accession"])} ↗</a>'
         ' &nbsp; Public domain · CC0</figcaption></figure>')


def section_eyebrow(numeral,title,subtitle=''):
    html(f'<div class="section"><span class="eyebrow">{safe(numeral)}</span><h2>{safe(title)}</h2>'
         f'<span class="hair"></span><small>{safe(subtitle)}</small></div>')


def epistemic_block(kind,title,body_html,meta=''):
    icons={'documented':'M4 12l5 5L20 6','speculative':'M6 18l4-8 8-4-4 8z',
           'limitation':'M12 6v8m0 2v2','technical':'M12 10v8m0-12v2'}
    html(f'<aside class="note {kind}"><span class="eyebrow"><svg width="20" height="20" aria-hidden="true" '
         f'fill="none" stroke="currentColor" stroke-width="2"><g transform="scale(.8)"><circle cx="12" cy="12" r="11"/>'
         f'<path d="{icons[kind]}"/></g></svg> {kind}</span><h3>{safe(title)}</h3><p>{safe(body_html)}</p>{safe(meta)}</aside>')


def swatch_strip(colors):
    chips=''.join(f'<span style="background:{color}" title="{safe(name)} · {color}"></span>'
                  for name,color in colors if re.fullmatch(r'#[a-fA-F0-9]{6}',color))
    html('<div class="chips" aria-hidden="true">'+chips+'</div>')
    with st.container(horizontal=True,key='colors'):
        for name,color in colors:
            if re.fullmatch(r'#[a-fA-F0-9]{6}',color):
                with st.popover(name):
                    html(f'<div class="sample" style="background:{color}"></div>')
                    st.code(color,language=None)


def empty_state(title,guidance,cta_label,target_page):
    html('<div class="empty">'+brand('logo')+'<h2>'+safe(title)+'</h2><p>'+safe(guidance)+'</p></div>')
    st.button(cta_label,on_click=go,args=(target_page,))


def error_banner(code,summary,fix_hint):
    html(f'<aside role="alert" class="error"><b>{safe(code)}</b> {safe(summary)}<br>{safe(fix_hint)}</aside>')


def loading_plate(message):
    html('<div role="status" class="loading">'+brand('logo')+safe(message)+'</div>')


def footer():
    with st.container(key='foot'):
        st.divider()
        st.caption('ArtRestorer AI   /   Aaryan Odedra   ·   IBCP Year 1   ·   CRS Artificial Intelligence   ·   Generative AI   ·   Summative Assessment')
        with st.container():
            with st.expander('Reading preferences'):
                preferences('footer')
            with st.popover('API Connection Diagnostics'):
                cfg = load()
                err_msg = ''
                try:
                    cfg.validate()
                    valid = True
                except ValueError as exc:
                    valid = False
                    err_msg = str(exc)

                if valid:
                    provider_label = 'Gemini (Native REST)' if cfg.resolved_provider == 'gemini' else 'OpenAI-Compatible'
                    html(f'<p style="color:#1F1B18;margin:0 0 6px 0;"><b>Connected · {safe(provider_label)}</b><br>'
                         f'<code style="color:#5E1922;">{safe(cfg.model)}</code></p>')
                    st.caption('Each connection test sends one short manual request.')
                    if st.button('Test AI Connection'):
                        slot = st.empty()
                        try:
                            with slot.container():
                                loading_plate('Testing the connection…')
                            llm_client.test_connection(cfg)
                            st.success('Model replied successfully.')
                        except llm_client.ClientError as e:
                            error_banner(e.status, e.detail, e.hint)
                        finally:
                            slot.empty()
                else:
                    html('<p style="color:#1F1B18;margin:0 0 6px 0;"><b>Offline · API not configured</b></p>')
                    st.caption(err_msg or 'Add ARTRESTORER_API_URL, ARTRESTORER_MODEL, ARTRESTORER_API_KEY, and ARTRESTORER_PROVIDER in Streamlit Secrets.')

                st.caption(f"{s.get('live_calls', 0)} live calls · {s.get('cache_hits', 0)} cache hits · {s.get('total_tokens', 0)} reported tokens")
