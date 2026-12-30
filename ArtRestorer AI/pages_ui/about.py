"""The project statement and shared reading preferences."""
import streamlit as st
from core import ui


def about():
    ui.html("""<div class="eyebrow">Lab & Info / Room 09</div><h1>About the Project</h1>
    <div class="caseband"><h2>What belongs in the gap?</h2>
    <p>A missing patch of blue might be bare paper, a deliberate reserve or a lost detail.
    ArtRestorer AI lets students examine those possibilities alongside the evidence that could settle them.</p></div>""")
    ui.section_eyebrow('I','The curatorial problem')
    st.write('A convincing digital fill can make an uncertain history look settled. A catalogue credit helps establish acquisition, but it cannot tell us which pigment made a blue mark. A colour sampled from a photograph describes the reproduction. Identifying the material requires other evidence.')
    st.write('The research library applies the Venice Charter’s caution about conjecture to the screen. Students, teachers and museum visitors can compare two readings, preserve an untouched reference and ask which interpretation a community would wish to display.')
    st.button('Read the ethics essay',on_click=ui.go,args=('library',))
    ui.section_eyebrow('II','How ArtRestorer AI works')
    left,right=st.columns([1,1.12],gap='large')
    with left:
        ui.html('<div class="flow">'+ui.brand('architecture').replace('\n','')+'</div>')
    with right:
        ui.epistemic_block('documented','Start with a record','Follow the accession to its museum. Check authorship, medium and date before relying on a claim.')
        ui.epistemic_block('speculative','Keep alternatives visible','Digital layers are removable. A prediction can reflect training bias or erase local traditions. Seek guidance from custodians.')
        ui.epistemic_block('limitation','Understand the boundary','The model receives text only. Schema checks can flag unknown IDs, but cannot establish truth. No physical treatment or authentication is offered.')
    ui.section_eyebrow('III','Technical limits')
    st.write('The local OpenAI-compatible route depends on a running model. Gemini native REST is unavailable in this edition. The hosted exhibition can operate offline. Uploads are decoded in server memory. Simulated wear never measures actual damage.')
    st.write('Save JSON backups before closing or rebooting. Session memory is temporary. Imported evaluations are self-reported and cannot certify authorship or results.')
    ui.section_eyebrow('IV','Accessibility preferences')
    ui.preferences('about')
    ui.html("""<article class="colophon"><div class="acc">Developer & academic colophon</div>
    <h2>Aaryan Odedra</h2><p>IBCP Year 1 · CRS: Artificial Intelligence<br>
    Course: Generative AI · Summative Assessment (60 Marks)</p></article>""")
