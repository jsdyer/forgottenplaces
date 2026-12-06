import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from postcards import build_postcards, BASE


class Postcards(unittest.TestCase):
    def test_reviewed_album_and_missing_record(self):
        cards = json.loads((ROOT / 'scripts/postcards.json').read_text())
        records = [dict(id=c['id'], place='A & B', provinceLabel='Canada') for c in cards]
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            shutil.copytree(ROOT / 'web/photos', stage / 'photos')
            index = stage / 'index.html'
            index.write_text('<!-- POSTCARDS -->')
            self.assertEqual(build_postcards(ROOT, stage, []), [])
            index.write_text('<!-- POSTCARDS -->')
            routes = build_postcards(ROOT, stage, records)
            self.assertEqual(len(routes), len(cards) + 1)
            self.assertIn('card-data', index.read_text())
            album = (stage / 'postcards/index.html').read_text()
            for c in cards:
                path = 'postcards/' + c['slug'] + '/'
                self.assertIn(BASE + path, routes)
                story = (stage / path / 'index.html').read_text()
                self.assertIn('A &amp; B', story)
                self.assertIn('?place=' + c['id'], story)
                self.assertIn(c['licence_url'], story)
                self.assertIn(c['source'], album)
            self.assertIn('clock-1948.webp', (stage / 'postcards/halifax-clock/index.html').read_text())
