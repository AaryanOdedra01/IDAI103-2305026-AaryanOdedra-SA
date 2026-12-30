from io import BytesIO
import json
from PIL import Image
import pytest
from core import image_tools as im, ui


def test_pixels():
    img=Image.new('RGB',(100,80),'red')
    img.paste('blue',(75,0,100,80))
    colors=im.extract_palette(img)
    assert colors==[dict(hex='#FF0000',tone='Warm',share=.75),dict(hex='#0000FF',tone='Cool',share=.25)]
    assert im.crop_detail_region(img,'Upper Right').getpixel((37,0))==(0,0,255)
    assert im.crop_detail_region(img,(0,0)).size==(38,30)
    assert im.data_uri(img,'PNG').startswith('data:image/png;base64,')


def test_reversible():
    img=Image.new('RGB',(300,250),'#905620')
    a,b=[tuple(x.tobytes() for x in im.build_restoration_stages(img)) for _ in range(2)]
    assert a==b and len(set(a))==4 and a[-1]==img.tobytes()


def test_missing_and_upload():
    w=dict(id='AR-000',image_file='none.webp')
    plate=im.load_artwork(w)
    assert plate.info['placeholder'] and plate.tobytes()==im.load_artwork(w).tobytes()
    f=BytesIO()
    plate.save(f,'PNG')
    assert im.upload_image(f.getvalue()).size==plate.size
    with pytest.raises(OSError):
        im.upload_image(b'not a photograph')


def test_institutions():
    ids={w['id'] for w in ui.WORKS}
    mandatory='id accession_code title artist artist_dates date period movement region medium dimensions repository license source_url verification_note biography historical_context techniques cultural_significance pigment_notes damage_annotations related_ids image_file'
    for w in ui.WORKS:
        assert all(w[k] for k in mandatory.split())
        assert set(w['related_ids'])<=ids-{w['id']}
        assert 'CC0' in w['license'] and w['source_url'].startswith('https://www.metmuseum.org/')
        assert [tuple(n['position']) for n in w['damage_annotations']]==im.PINS
    data=json.loads((ui.ASSETS.parent/'core/data/library.json').read_text(encoding='utf8'))
    assert len({v['term'] for v in data['glossary'] if v['definition'] and v['relevance']})>=16
    assert len(data['articles'])>=3
    resources={r['name'] for r in data['resources'] if r['url'].startswith('https://')}
    assert len(resources)>=8 and all(set(v['sources'])<=resources for v in data['articles'])
