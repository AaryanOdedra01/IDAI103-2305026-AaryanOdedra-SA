from pathlib import Path
import json
import xml.etree.ElementTree as ET
from PIL import Image
from core import ui


def test_plates():
    root=Path(__file__).resolve().parents[1]
    works=json.loads((root/'core/data/archive.json').read_text(encoding='utf8'))
    assert len(works)==len({w['accession'] for w in works})==9
    for w in works:
        assert w['source_url'].startswith('https://www.metmuseum.org/art/collection/search/')
        path=root/'assets/artworks'/w['image_file']
        assert path.stat().st_size<=350000
        with Image.open(path) as img:
            img.verify()
    for svg in (root/'assets/brand').glob('*.svg'):
        ET.parse(svg)


def test_missing_plate(tmp_path):
    assert ui.plate(str(tmp_path/'none.webp'),0,False)==ui.fallback_plate()
