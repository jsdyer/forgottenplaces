"""Check the built app at its actual Pages subpath using deterministic data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, os, re, shutil, tempfile, threading
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
SLUG='forgottenplaces'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    # Check every generated depth, including the community records.
    for page in (ROOT/'dist').rglob('index.html'):
        html=page.read_text()
        src=html.split('rel="icon" type="image/svg+xml" href="')[1].split('"')[0]
        assert (page.parent/src).resolve()==ROOT/'dist/ruin.svg',page
        assert f'<img src="{src}"' in html,page
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT/'dist',Path(temporary)/SLUG)
        assets=Path(temporary)/'assets';assets.mkdir();(assets/'tool-metrics.js').write_text('')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=temporary))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
                page=browser.new_page(viewport={'width':1280,'height':900})
                errors=[];failed=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.on('console',lambda message:errors.append(message.text) if message.type=='error' else None)
                page.on('response',lambda response:failed.append(response.url) if response.status>=400 and response.url.startswith('http://127.0.0.1:') else None)
                pass
                response=page.goto(f'http://127.0.0.1:{server.server_port}/{SLUG}/')
                assert response.ok
                expect(page.locator('h1')).to_be_visible()
                expect(page.locator('#records article').first).to_be_visible()
                expect(page.locator('#map-note')).to_contain_text('1 of 101 matches have Parks Canada pins')
                expect(page.locator('#film button')).to_have_count(2)
                page.locator('#choices button').nth(1).click()
                expect(page.locator('#answer')).to_contain_text('Correct')
                page.locator('#answer a').first.click()
                expect(page.locator('#detail-title')).to_have_text('Test heritage mill 0')
                page.locator('#detail-related summary').click()
                page.locator('#detail-related details button').first.click()
                expect(page).not_to_have_url(re.compile('place=4169'))
                page.get_by_role('button', name='Previous place').click()
                expect(page).to_have_url(re.compile('place=4169'))
                page.keyboard.press('Escape')
                expect(page).not_to_have_url(re.compile('place=4169'))
                page.locator('#advance').click()
                page.locator('#reveal').click()
                expect(page.locator('#score')).to_contain_text('Album complete · 1 of 1 guesses correct')
                page.locator('#again').click()
                page.locator('#film button').last.click()
                page.reload()
                expect(page.locator('#question')).to_contain_text('gold rush town')
                expect(page.locator('#records article').first).to_be_visible()
                national = page.locator('#map').get_attribute('viewBox')
                page.locator('#map .province').filter(has=page.locator('title', has_text='Nova Scotia')).focus()
                page.keyboard.press('Enter')
                expect(page.locator('#province')).to_have_value('NS')
                province = page.locator('#map').get_attribute('viewBox')
                assert float(province.split()[2]) < float(national.split()[2])
                page.get_by_role('button', name='Zoom in', exact=True).click()
                zoomed = page.locator('#map').get_attribute('viewBox')
                assert float(zoomed.split()[2]) < float(province.split()[2])
                page.locator('#map').focus()
                page.keyboard.press('ArrowRight')
                assert page.locator('#map').get_attribute('viewBox') != zoomed
                page.get_by_role('button', name='Reset zoom').click()
                expect(page.locator('#map')).to_have_attribute('viewBox', province)
                page.get_by_role('button', name='Show Halifax Citadel on atlas map').click()
                expect(page.locator('#map-selection')).to_have_text('Halifax Citadel')
                expect(page.locator('#map .site-pin.selected')).to_have_count(1)
                expect(page.get_by_role('link', name='Detailed map ↗')).to_have_attribute('href', re.compile(r'^https://www\.openstreetmap\.org/\?mlat='))
                expect(page).to_have_url(re.compile(r'[?&]mapPlace=999#atlas-map$'))
                page.reload(wait_until='domcontentloaded')
                expect(page.locator('#map-selection')).to_have_text('Halifax Citadel')
                page.get_by_role('button', name='Read record').click()
                expect(page.locator('#detail-title')).to_have_text('Halifax Citadel')
                page.keyboard.press('Escape')
                page.get_by_role('button', name='All Canada').click()
                page.locator('#query').fill('No matching fixture')
                expect(page.locator('#records article')).to_have_count(0)
                page.locator('#query').fill('Test heritage')
                expect(page.locator('#records article').first).to_be_visible()
                expect(page.locator('#map-note')).to_contain_text('0 of 100 matches have Parks Canada pins')
                expect(page.locator('#records .record-map')).to_have_count(0)
                for width,height in [(1280,900),(390,844),(320,700)]:
                    page.set_viewport_size({'width':width,'height':height})
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'horizontal overflow at {width}px: ' + str(page.evaluate("[...document.querySelectorAll('body *')].filter(el => el.getBoundingClientRect().right > innerWidth + 1).map(el => [el.tagName,el.id,el.className,Math.round(el.getBoundingClientRect().width)]).slice(0,20)"))
                page.goto(f'http://127.0.0.1:{server.server_port}/{SLUG}/local-history/communities/chilliwack-british-columbia-3759ec/')
                page.locator('#names summary').click()
                page.locator('#names a[href="#memorial-59006-003"]').click()
                expect(page.locator('article:target h3')).to_have_text('All Sappers Memorials')
                page.reload()
                page.locator('article:target summary').click()
                assert '5537+Vedder' in page.locator('article:target a[href*="openstreetmap"]').get_attribute('href')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.get_by_role('link',name='Search records in this community').click()
                expect(page.locator('#community-name')).to_have_text('Chilliwack, British Columbia')
                expect(page.locator('#history-results a[href*="openstreetmap"]').first).to_be_visible()
                page.locator('#history-results a[href$="#memorial-59006-003"]').click()
                expect(page.locator('article:target h3')).to_have_text('All Sappers Memorials')
                page.locator('.community-nav a').first.click()
                expect(page.locator('#communities li:target a')).to_have_text('Chilliwack')
                expect(page.locator('#communities li:target')).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.locator('#communities li:target a').click()
                page.locator('.community-nav a').last.click()
                expect(page.locator('p.eyebrow')).to_contain_text('British Columbia')
                expect(page.locator('h1')).not_to_contain_text('Chilliwack')
                static=browser.new_page(java_script_enabled=False,viewport={'width':320,'height':700})
                static.goto(f'http://127.0.0.1:{server.server_port}/{SLUG}/local-history/')
                static.locator('#communities > summary').click()
                bc=static.locator('details[data-province="British Columbia"]')
                bc.locator('summary').click()
                bc.get_by_role('link',name='Chilliwack',exact=True).click()
                expect(static.locator('h1')).to_contain_text('Chilliwack, British Columbia')
                static.locator('.community-nav a').first.click()
                expect(static.locator('#communities li:target')).to_be_visible()
                static.close()
                assert not errors,errors
                assert not failed,failed
                browser.close()
            print(SLUG+': subpath, interaction, JavaScript errors and mobile overflow checks passed')
        finally:server.shutdown();server.server_close()
if __name__=='__main__':main()
