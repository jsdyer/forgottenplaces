import json,re,sys,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from refresh_heritage import clean
from heritage_pages import BASE,build_heritage

class HeritageTests(unittest.TestCase):
    def test_spreadsheet_text_is_safe_and_excel_breaks_are_normalized(self):
        self.assertEqual(clean('<p>First_x000D_ second<br>third</p>'),'First second third')
        self.assertEqual(clean('Email hello@example.com'),'Email [contact omitted]')
    def test_source_data_and_community_sitemap(self):
        snapshot=json.loads((ROOT/'web/heritage-data/local-history.json').read_text())
        self.assertGreaterEqual(sum(r['kind']=='Military memorial' for r in snapshot['records']),5000)
        self.assertGreaterEqual(sum(r['kind']=='Historical plaque' for r in snapshot['records']),400)
        self.assertNotIn('photo_credit_email',json.dumps(snapshot))
        with tempfile.TemporaryDirectory() as temp:
            stage=Path(temp);(stage/'local-history').mkdir()
            build_heritage(ROOT,stage)
            sitemap=(stage/'sitemap.xml').read_text()
            self.assertIn('/communities/halifax-nova-scotia-',sitemap)
            page=(stage/'local-history/index.html').read_text()
            self.assertIn('Halifax Memorial',page)
            self.assertIn('field_memorial_number=12004-008',page)
            self.assertRegex(page,r'history-[0-9a-f]{12}\.mjs')
            self.assertRegex(page,r'local-history-[0-9a-f]{12}\.json')
            self.assertEqual(len(list((stage/'heritage-data').glob('local-history-*.json'))),1)
            chilliwack=(stage/'local-history/communities/chilliwack-british-columbia-3759ec/index.html').read_text()
            self.assertIn('Military memorials in Chilliwack, British Columbia', chilliwack)
            records=[r for r in snapshot['records'] if r.get('city')=='Chilliwack' and r.get('province')=='British Columbia']
            for record in records:
                self.assertIn(f'href="#{record["id"]}"',chilliwack)
                self.assertIn(f'<article id="{record["id"]}">',chilliwack)
            self.assertIn('5537+Vedder+Road%2C+Chilliwack%2C+British+Columbia%2C+Canada',chilliwack)
            expected=[loc.text.removeprefix(BASE+'local-history/communities/').strip('/')
                      for loc in ET.parse(stage/'sitemap.xml').findall('.//{*}loc')
                      if '/communities/' in loc.text]
            listed=[]
            for province,group in re.findall(r'<details data-province="([^"]+)">(.*?)</details>',page,re.S):
                routes=re.findall(r'href="\./communities/([^/]+)/"',group)
                listed.extend(routes)
                for i,route in enumerate(routes):
                    content=(stage/'local-history/communities'/route/'index.html').read_text()
                    self.assertIn(f'Community history · {province}',content)
                    self.assertIn(f'href="../../#community-{route}"',content)
                    self.assertIn(f'id="community-{route}"',group)
                    neighbours=routes[max(0,i-1):i]+routes[i+1:i+2]
                    self.assertEqual(re.findall(r'href="\.\./([^/]+)/"',content),neighbours)
            self.assertGreater(len(listed),30)
            self.assertCountEqual(listed,expected)
