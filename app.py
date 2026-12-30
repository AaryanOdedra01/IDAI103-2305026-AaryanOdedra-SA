"""ArtRestorer AI · Aaryan Odedra · IBCP Year 1 · Generative AI summative."""
import streamlit as st
from core import ui
from pages_ui.gallery import gallery
from pages_ui.studio import studio
from pages_ui.assistant import assistant
from pages_ui.archive import archive
from pages_ui.comparison import comparison
from pages_ui.journal import journal
from pages_ui.library import library
from pages_ui.validation_lab import validation_lab
from pages_ui.about import about

st.set_page_config(page_title="ArtRestorer AI · The Conservation Folio",layout="wide",page_icon="✒")
ui.mount()
room=ui.render_masthead()
if room=='gallery':
    gallery()
elif room=='studio':
    studio()
elif room=='assistant':
    assistant()
elif room=='archive':
    archive()
elif room=='comparison':
    comparison()
elif room=='journal':
    journal()
elif room=='library':
    library()
elif room=='lab':
    validation_lab()
else:
    about()
ui.footer()
