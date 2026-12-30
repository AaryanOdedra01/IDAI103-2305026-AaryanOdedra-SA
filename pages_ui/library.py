"""The Conservation Quarterly."""
import json
import streamlit as st
from core import ui, image_tools
from core.schemas import safe

DATA=json.loads((ui.ASSETS.parent/'core/data/library.json').read_text(encoding='utf8'))
MUSEUMS='Academic & Museum Resources'
ORGS='Preservation Organisations'
GLOSS='Conservation Glossary'


def link(resource):
    return (f'<a href="{safe(resource["url"])}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="Visit {safe(resource["name"])} in a new tab">{safe(resource["name"])} ↗</a>')


def library():
    ui.html('<div class="eyebrow">Research / Room 07 &nbsp; · &nbsp; The Conservation Quarterly</div><h1>Research Library</h1>')
    query=st.text_input('Search readings, institutions and terms').casefold().strip()
    topics=['All']+[v['topic'] for v in DATA['articles']]+[MUSEUMS,ORGS,GLOSS]
    topic=st.pills('Reading shelf',topics,default='All',required=True)
    found=False

    def matches(v,shelf):
        return topic in ('All',shelf) and query in json.dumps(v,ensure_ascii=False).casefold()

    for article in DATA['articles']:
        if not matches(article,article['topic']):
            continue
        found=True
        if article['topic']=='Ethics':
            with st.container(key='quarterly'):
                left,right=st.columns([1.6,1])
                with left:
                    ui.html('<div class="acc">Lead essay / Issue I</div><h2>'+safe(article['title'])+'</h2><p>'+safe(article['dek'])+'</p>')
                with right:
                    w=ui.WORKS[1]
                    ui.html('<figure class="studyplate"><img alt="'+safe(w['alt'])+'" src="'+image_tools.data_uri(image_tools.load_artwork(w))+
                            '"><figcaption>'+safe(w['artist']+' · '+w['title'])+' · The Met, CC0</figcaption></figure>')
        else:
            ui.section_eyebrow('§',article['topic'])
            st.subheader(article['title'])
            st.write(article['dek'])
        with st.expander('Read · '+article['title'],expanded=bool(query)):
            ui.html('<article class="essay">'+''.join('<p>'+safe(p)+'</p>' for p in article['paragraphs'])+'</article>')
            ui.html('Further reading &nbsp; '+ ' · '.join(link(r) for r in DATA['resources'] if r['name'] in article['sources']))
    for shelf in [MUSEUMS,ORGS]:
        entries=[v for v in DATA['resources'] if v['topic']==shelf and matches(v,shelf)]
        if entries:
            found=True
            ui.section_eyebrow('§',shelf)
            ui.html('<div class="resourcegrid">'+''.join('<article>'+link(v)+'<p>'+safe(v['description'])+'</p></article>' for v in entries)+'</div>')
    terms=[v for v in DATA['glossary'] if matches(v,GLOSS)]
    if terms:
        found=True
        ui.section_eyebrow('§',GLOSS)
        initial=st.pills('Initial',['All']+sorted({v['term'][0] for v in terms}),default='All',required=True)
        for v in terms:
            if initial=='All' or v['term'].startswith(initial):
                ui.html('<article class="definition"><h3>'+safe(v['term'])+'</h3><p>'+safe(v['definition'])+'</p><p>In practice · '+safe(v['relevance'])+'</p></article>')
    if not found:
        st.info('No results on this shelf. Select All or try another keyword.')
