"""Self-contained comparison instruments, without network or uploaded-file persistence."""
import streamlit as st
from PIL import Image
from core import ui, image_tools as im
from core.schemas import safe
from . import atelier
from .archive import crop

STAGES=[
    ('Simulated Aged State','Amber tint, lower contrast, fine cracks and pale losses sit on a copy. The reference stays untouched.'),
    ('Surface Cleaning Concept','Hide the colour veil and grain. Cracks and losses remain visible so the change can be judged independently.'),
    ('Chromatic Reintegration','Hide the crack layer and blend original colour into each simulated gap. Reduce opacity to undo the fill.'),
    ('Interpretive Reconstruction','Remove the remaining masks. This is the original digital reference. No lost historical content has been recovered.')]
MODES=['Before / After Drag Slider','Side-by-Side Plates','Magnification Loupe','Restoration Stage Progression']
UPLOAD='Upload a reference'
s=st.session_state


def instrument(a,b,zoom):
    markup="""<!doctype html><html lang="en"><meta charset="utf-8"><style>
    body{margin:0;background:#1a1513;color:#fff9ea;display:grid;place-items:center;height:100vh}
    #art{position:relative;width:min(100vw,calc(100vh * RATIO));aspect-ratio:RATIO;overflow:hidden;touch-action:none;cursor:ew-resize}
    img{width:100%;height:100%;position:absolute;inset:0;pointer-events:none}
    #old{clip-path:inset(0 50% 0 0)}
    #line{position:absolute;left:50%;height:100%;width:2px;background:ivory;box-shadow:0 0 4px #111}
    #line:before{content:'↔';display:grid;place-items:center;position:absolute;top:50%;transform:translate(-50%,-50%);
    background:#b8934a;color:#1a1513;font:24px Georgia;width:44px;height:44px;border:2px solid ivory;border-radius:50%}
    #art:focus-visible{outline:3px solid ivory;outline-offset:-4px}
    #lens{position:absolute;width:min(35%,170px,35vh);aspect-ratio:1;border-radius:50%;border:3px double ivory;box-shadow:0 0 0 2px #76581b;
      background:url(BIMAGE) no-repeat;transform:translate(-50%,-50%);pointer-events:none}
    small{position:absolute;top:6px;left:6px;color:#fff9ea;background:#1a1513ed;font:11px monospace;max-width:40%;padding:6px}
    small+small{left:auto;right:6px}
    </style><div id="art" tabindex="0" role="slider" aria-label="CONTROL" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50">
    <img alt="Illustrative restoration reference" src="BIMAGE"><img alt="Simulated aged state" id="old" src="AIMAGE">
    <div id="line"></div><div id="lens"></div><small>TAG</small><small>ILLUSTRATIVE RESTORATION</small></div>
    <script>
    const art=document.querySelector('#art'), old=document.querySelector('#old'), line=document.querySelector('#line'),
    lens=document.querySelector('#lens'), zoom=ZOOM;
    let x=50,y=50;
    old.hidden=line.hidden=zoom; lens.hidden=!zoom;
    if(zoom)art.style.cursor='crosshair';
    function update(u,v){
      x=Math.min(100,Math.max(0,u));y=Math.min(100,Math.max(0,v));
      art.setAttribute('aria-valuenow',Math.round(x));
      if(zoom){
        lens.style.left=x+'%';lens.style.top=y+'%';
        lens.style.backgroundSize=art.clientWidth*3+'px '+art.clientHeight*3+'px';
        lens.style.backgroundPosition=(lens.clientWidth/2-art.clientWidth*x*.03)+'px '+(lens.clientHeight/2-art.clientHeight*y*.03)+'px';
      }else{old.style.clipPath='inset(0 '+(100-x)+'% 0 0)';line.style.left=x+'%'}
    }
    function move(e){const r=art.getBoundingClientRect();update(100*(e.clientX-r.left)/r.width,100*(e.clientY-r.top)/r.height)}
    art.onpointerdown=e=>{art.setPointerCapture(e.pointerId);move(e)};
    art.onpointermove=e=>{if(zoom||art.hasPointerCapture(e.pointerId))move(e)};
    art.onkeydown=e=>{const d={ArrowLeft:[-2,0],ArrowRight:[2,0],ArrowUp:[0,-2],ArrowDown:[0,2]}[e.key];
      if(d){e.preventDefault();update(x+d[0],y+d[1])}};
    new ResizeObserver(()=>update(x,y)).observe(art);update(x,y);
    </script></html>"""
    markup=(markup.replace('RATIO',str(b.width/b.height)).replace('CONTROL','Magnifier position' if zoom else 'Aged image percentage')
            .replace('ZOOM',str(zoom).lower()).replace('TAG','3× LOUPE' if zoom else 'SIMULATED AGED STATE')
            .replace('AIMAGE',im.data_uri(a)).replace('BIMAGE',im.data_uri(b)))
    st.iframe(markup,height=480)


def plate(image,caption):
    ui.html(f'<figure class="studyplate"><img alt="{safe(caption)}" src="{im.data_uri(image)}"><figcaption>{safe(caption)}</figcaption></figure>')


def colour(image,label):
    palette=im.extract_palette(image)
    st.subheader(label)
    ui.html('<div class="tones">'+''.join(f'<span style="background:{p["hex"]}"></span>' for p in palette)+'</div>')
    st.code('  '.join(p['hex'] for p in palette),language=None)
    st.caption('  ·  '.join(p['tone'] for p in palette))
    return sum(p['share'] for p in palette if p['tone']=='Warm')


def select():
    ui.go('comparison',s.compare_select if s.compare_select!=UPLOAD else '')


def comparison():
    ui.html('<div class="eyebrow">Archive / Room 05</div><h1>Restoration Comparison</h1>'
            '<div class="simtag">ILLUSTRATIVE SIMULATION — NOT AN AUTHENTICATED PHYSICAL RESTORATION</div>')
    if s.work in atelier.WORKS:
        s.compare_select=s.work
    source=st.selectbox('Reference plate',[*atelier.WORKS,UPLOAD],key='compare_select',on_change=select,
                        format_func=lambda v:atelier.WORKS[v]['title'] if v!=UPLOAD else v)
    if source==UPLOAD:
        st.caption('USER REFERENCE UPLOAD · Image processed in server memory only. No file is sent to a model.')
        file=st.file_uploader('PNG, JPEG or WebP · up to 10 MB',type=['png','jpg','jpeg','webp'])
        if file is None:
            return
        try:
            img=im.upload_image(file.getvalue())
        except (ValueError,OSError,Image.DecompressionBombError,SyntaxError):
            st.error('Choose a readable PNG, JPEG or WebP under 10 MB and 16 megapixels.')
            return
        wid=''
        context=dict(title='User reference',description='Local comparison of a supplied photograph. Image not shared.')
        notes=[dict(position=p,note=n) for p,n in zip(im.PINS,['Simulated edge wear. Check the reference.','Artificial surface loss. Compare local detail.','Illustrative fading. Preserve the untouched original.'])]
    else:
        wid=source
        w=atelier.WORKS[wid]
        img=im.load_artwork(w)
        context=atelier.identify(wid)
        notes=w['damage_annotations']
        st.caption(' · '.join(w[k] for k in ('artist','date','medium','repository','accession_code','license')))
        if img.info.get('placeholder'):
            st.warning('Image unavailable. These controls use a generated exhibition plate.')
    states=im.build_restoration_stages(img)
    a,b=states[0],states[-1]
    chosen=st.radio('Viewing mode',MODES,horizontal=True)
    if chosen==MODES[1]:
        for col,image,label in zip(st.columns(2),(a,b),('A  /  Simulated aged state','B  /  Illustrative restoration')):
            with col:
                plate(image,label+' · '+context['title'])
    elif chosen==MODES[3]:
        step=st.radio('Layer sequence',range(4),format_func=lambda i:f'{i+1}. '+STAGES[i][0],horizontal=True)
        plate(states[step],'ILLUSTRATIVE SIMULATION · '+STAGES[step][0])
        ui.epistemic_block('speculative',*STAGES[step])
    else:
        zoom=chosen==MODES[2]
        st.caption('Move over the image, touch or use the arrow keys.' if zoom else 'Drag the brass handle or focus the image and use ← and →.')
        instrument(a,b,zoom)
        if zoom:
            crop(a if st.toggle('Inspect the aged crop') else b,'detailZoom')
    ui.section_eyebrow('I','Condition map','Simulated losses on the reference')
    left,right=st.columns([1.25,1],gap='large')
    pins=''
    for i,n in enumerate(notes,1):
        x,y=n['position']
        pins+=f'<a class="pin" href="#loss{i}" aria-label="Read study note {i}" style="left:{x}%;top:{y}%">{i}</a>'
    with left:
        ui.html(f'<div class="pinmap"><img alt="Reference with simulated damage positions" src="{im.data_uri(b)}">{pins}</div>')
    with right:
        for i,n in enumerate(notes,1):
            ui.html(f'<p class="loss" id="loss{i}"><b>0{i}</b> &nbsp; {safe(n["note"])}</p>')
    ui.section_eyebrow('II','Colour comparison','Dominant image colours · copy the HEX values')
    left,right=st.columns(2)
    with left:
        before=colour(a,'A / Aged')
    with right:
        after=colour(b,'B / Reference')
    st.caption(f'Warm colour share changes from {before:.0%} to {after:.0%}. Approximate grouping by red–blue balance. These values cannot identify pigments.')
    context['location_notes']='Illustrative simulation only. '+ ' '.join(n['note'] for n in notes)
    st.button('Consult AI Assistant on This Restoration',type='primary',on_click=atelier.handoff,args=(context,wid))
