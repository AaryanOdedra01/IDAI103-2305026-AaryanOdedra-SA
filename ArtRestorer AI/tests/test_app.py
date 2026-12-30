from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'


def test_navigation():
    with patch('core.llm_client.post') as request:
        a=AppTest.from_file(str(APP),default_timeout=20).run()
        assert not a.exception
        a.radio(key='condition').set_value('Damaged view').run()
        assert any('Simulated damage' in m.value for m in a.markdown)
        for wing,room in [('Atelier','assistant'),('Archive','comparison'),('Research','library'),('Lab & Info','about')]:
            a.radio(key='wing').set_value(wing).run()
            assert not a.exception
            a.radio(key='rooms-'+wing).set_value(room).run()
            assert a.session_state['route']==room
        a.radio(key='wing').set_value('Grand Gallery').run()
        a.button(key='AR-002').click().run()
        assert a.session_state['work']=='AR-002' and a.session_state['route']=='archive'
        assert not a.exception
        request.assert_not_called()
