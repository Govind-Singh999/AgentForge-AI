import json
import os
import shutil
import threading
import urllib.request
import unittest
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent / 'docs'
EXPECTED = 'https://govind-singh999.github.io/AgentForge-AI/'

class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Handler(SimpleHTTPRequestHandler):
            def log_message(self, *args): pass
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(ROOT)))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}/'
        cls.pw = sync_playwright().start()
        executable = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')
        options = {'executable_path': executable} if executable else {}
        cls.browser = cls.pw.chromium.launch(**options)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); cls.server.shutdown(); cls.server.server_close(); cls.thread.join()
    def setUp(self):
        self.page = self.browser.new_page(viewport={'width':1440,'height':900})
        self.errors=[]
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(self.url) else r.abort())
        self.page.goto(self.url)
    def tearDown(self): self.page.close()
    def test_tracks(self):
        self.assertEqual(self.page.locator('[data-track=core]').count(),15)
        self.assertEqual(self.page.locator('[data-track=related]').count(),5)
        self.assertEqual(self.page.locator('[data-track=related] h3 a').count(),4)
        self.assertEqual(self.page.locator('[data-track=related] .tag').filter(has_text='Planned open-source adaptation').count(),1)
        hrefs=self.page.locator('article h3 a').evaluate_all('(xs)=>xs.map(x=>x.href)')
        self.assertEqual(len(set(hrefs)),19)
        self.assertTrue(all(h.startswith('https://github.com/Govind-Singh999/') for h in hrefs))
    def test_metadata(self):
        self.assertEqual(self.page.locator('h1').count(),1)
        self.assertIn('Govind Singh Kushwah', self.page.title())
        self.assertTrue(self.page.locator('meta[name=description]').get_attribute('content'))
        self.assertEqual(self.page.locator('link[rel=canonical]').get_attribute('href'),EXPECTED)
        self.assertEqual(self.page.locator('meta[property="og:url"]').get_attribute('content'),EXPECTED)
    def test_structured_data(self):
        data=json.loads(self.page.locator('script[type="application/ld+json"]').text_content())
        self.assertEqual(data['@type'],'ProfilePage'); self.assertEqual(data['url'],EXPECTED)
        self.assertEqual(data['mainEntity']['name'],'Govind Singh Kushwah')
    def test_navigation_targets(self):
        for link in self.page.locator('a[href^="#"]').all():
            self.assertEqual(self.page.locator(link.get_attribute('href')).count(),1)
        self.page.locator('nav a[href="#business"]').click()
        self.assertTrue(self.page.url.endswith('#business'))
    def test_responsive(self):
        for width in (320,375,768,1024,1440):
            self.page.set_viewport_size({'width':width,'height':900})
            self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width)
        self.assertFalse(self.errors)
    def test_keyboard_skip(self):
        self.page.keyboard.press('Tab'); self.assertEqual(self.page.evaluate('document.activeElement.textContent'),'Skip to content')
        self.page.keyboard.press('Enter'); self.assertTrue(self.page.url.endswith('#main'))
    def test_sitemap(self):
        with urllib.request.urlopen(self.url+'sitemap.xml', timeout=5) as response:
            self.assertEqual(response.status,200)
            locations = [loc.text for loc in ET.fromstring(response.read()).findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
            self.assertEqual(locations[0], EXPECTED)
            self.assertEqual(len(locations), len(set(locations)))
            for path in ('services/', 'services/pilot.html', 'services/demos.html'):
                self.assertIn(EXPECTED + path, locations)
                with urllib.request.urlopen(self.url + path, timeout=5) as page:
                    self.assertEqual(page.status, 200, path)
                    self.assertIn('text/html', page.headers.get('Content-Type', ''))
    def test_service_demo_sensitive_ticket_variants(self):
        self.page.goto(self.url + 'services/demos.html')
        cases = (
            ('Please reset credentials', 'HOLD'),
            ('Leaked tokens and secrets', 'HOLD'),
            ('Customer refunds pending', 'HOLD'),
            ('Account deletion request', 'HOLD'),
            ('VPN access error', 'DRAFT'),
        )
        for ticket, expected in cases:
            self.page.locator('#ticket').fill(ticket)
            self.page.locator('#route').click()
            result = json.loads(self.page.locator('#route-out').text_content())
            self.assertEqual(result['action'], expected, ticket)
        self.assertFalse(self.errors)

    def test_no_external_assets(self):
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],iframe,form').count(),0)
        self.assertFalse(self.errors)


    def test_global_catalog_and_theme(self):
        # Preserve the 166-repository baseline and separately check the 65 new entries.
        results = self.page.locator('#lab-results .lab-result')
        total = 166 + 15 + 50
        self.assertEqual(results.count(), total)
        hrefs = results.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
        names = results.locator('a').evaluate_all('(xs)=>xs.map(x=>x.textContent.trim().toLowerCase())')
        self.assertEqual(len(set(hrefs)), total)
        self.assertEqual(len(set(names)), total)
        self.assertEqual(sum(h.startswith('https://github.com/Govind-Singh999/') for h in hrefs), 166)
        self.assertEqual(sum(h.startswith('nexus/?module=') for h in hrefs), 15)
        self.assertEqual(sum(h.startswith('workforce/roles/') for h in hrefs), 50)
        self.page.locator('#lab-query').fill('agent')
        n = results.count()
        self.assertGreater(n, 0); self.assertLess(n, total)
        self.page.locator('#lab-category').select_option('agentic-ai')
        self.assertGreater(results.count(), 0)
        self.page.locator('#lab-reset').click()
        for category, expected, prefix in (
            ('nexus-products', 15, 'nexus/?module='),
            ('workforce-roles', 50, 'workforce/roles/'),
        ):
            self.page.locator('#lab-category').select_option(category)
            self.assertEqual(results.count(), expected)
            links = results.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
            self.assertTrue(all(h.startswith(prefix) for h in links))
            if category == 'workforce-roles':
                for link in links:
                    self.assertRegex(link, r'^workforce/roles/[a-z0-9-]+/$')
                    with urllib.request.urlopen(self.url + link, timeout=5) as response:
                        self.assertEqual(response.status, 200, link)
            self.page.locator('#lab-reset').click()
            self.assertEqual(results.count(), total)
        self.page.locator('[data-lab-theme-toggle]').click()
        self.assertEqual(self.page.locator('html').get_attribute('data-lab-theme'),'dark')
        self.page.locator('[data-lab-theme-toggle]').click()
        self.assertEqual(self.page.locator('html').get_attribute('data-lab-theme'),'light')
        self.assertFalse(self.errors)
    def test_assistant_text_and_controls(self):
        self.page.locator('#lab-assistant-launch').click()
        self.assertTrue(self.page.locator('#assistant').is_visible())
        self.page.locator('#lab-message').fill('count repositories')
        self.page.locator('#lab-send').click()
        self.page.locator('#lab-transcript').get_by_text('166 public repositories', exact=False).wait_for()
        self.assertIn('166 public repositories', self.page.locator('#lab-transcript').inner_text())
        self.page.locator('#lab-message').fill('search agent')
        self.page.locator('#lab-message').press('Enter')
        self.page.locator('#lab-transcript a').first.wait_for()
        self.assertGreater(self.page.locator('#lab-transcript a').count(),0)
        self.page.locator('.lab-advanced summary').click()
        self.page.locator('#lab-language').select_option('hi-IN')
        self.page.locator('#lab-message').fill('खोजो एजेंट')
        self.page.locator('#lab-send').click()
        self.page.locator('#lab-transcript').get_by_text('प्रोजेक्ट मिले', exact=False).wait_for()
        self.assertIn('प्रोजेक्ट मिले',self.page.locator('#lab-transcript').inner_text())
        self.page.locator('#lab-stop').click()
        self.assertEqual(self.page.locator('#assistant').get_attribute('data-state'),'idle')
        self.page.locator('#lab-close').click()
        self.assertFalse(self.page.locator('#assistant').is_visible())
        self.assertFalse(self.errors)
    def test_tour_portrait_and_recordings(self):
        self.page.set_viewport_size({'width':390,'height':844})
        self.page.evaluate("""() => {
          window.recordings = []
          window.Audio = class extends Audio {
            constructor() { super(); recordings.push(this) }
          }
        }""")
        self.page.locator('#start-tour').click()
        self.page.locator('#guide-size canvas').wait_for()
        self.page.wait_for_selector('#lab-tour[data-speaking]')
        self.page.wait_for_function('recordings[0]?.currentTime > .2')
        self.page.locator('#guide-size').click()
        self.assertEqual(self.page.locator('#guide-size').get_attribute('aria-pressed'),'true')
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        self.page.locator('#tour-play').click()
        self.assertTrue(self.page.evaluate('recordings[0].paused'))
        self.assertIsNone(self.page.locator('#lab-tour').get_attribute('data-speaking'))
        self.page.locator('#tour-play').click()
        self.page.locator('#tour-next').click()
        self.page.wait_for_function('recordings.at(-1).currentTime > .1')
        self.assertTrue(self.page.evaluate('recordings.slice(0,-1).every(c=>c.paused)'))
        self.page.locator('#tour-close').click()
        self.assertTrue(self.page.evaluate('recordings.every(c=>c.paused)'))
        self.assertFalse(self.errors)

    def test_tour_speech_timing(self):
        self.page.goto(self.url)
        result=self.page.evaluate("""async () => {
          const {recordedMotion,nativeMotion}=await import('./assets/guide/speech.js')
          const {tracks}=await import('./assets/guide/cues.js')
          const {tours}=await import('./assets/tour-copy.js')
          const player={currentTime:0,readyState:4,paused:false,ended:false}
          const recorded=recordedMotion('R12M6A6R12',player)
          const silent=recorded.read()[4]===0
          player.currentTime=.35
          const sealed=recorded.read()[1]>.95
          player.currentTime=.48
          const open=recorded.read()[0]>12
          player.paused=true
          const paused=recorded.read()[4]===0
          const native=nativeMotion({text:'बोलो आप',rate:1},0)
          native.boundary(5,500)
          return [tours.en.lines.every((line,i)=>tracks[i][0]===line),
            silent,sealed,open,paused,native.read(520)[0]>12]
        }""")
        self.assertEqual(result,[True]*6)
        self.assertFalse(self.errors)

    def test_network_premium_layout(self):
        paths=['index.html']+[str(p.relative_to(ROOT)) for p in sorted((ROOT/'network').glob('*/index.html'))]+['blog/index.html']
        for path in paths:
            self.page.goto(self.url + path)
            self.assertEqual(self.page.locator('.lab-float .lab-wa').get_attribute('href'),'https://wa.me/918602947815')
            self.assertGreaterEqual(self.page.locator('.lab-footer-links a').count(),20)
            for width in (320,375,768,1024,1440):
                self.page.set_viewport_size({'width':width,'height':900})
                self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(path,width))
        self.assertFalse(self.errors)
    def test_assistant_voice_lifecycle_mock(self):
        # Exercise speech lifecycle with a deterministic browser mock; no actual microphone or speech service.
        page=self.browser.new_page()
        page.add_init_script("""window.SpeechRecognition=class {start(){window.fakeRecognition=this;this.onstart?.()} stop(){this.onend?.()} abort(){this.onend?.()}};Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[],cancel:()=>{},speak:()=>{throw Error('No installed voice')}}});""")
        try:
            page.goto(self.url)
            page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(self.url) else r.abort())
            page.locator('#lab-assistant-launch').click()
            page.wait_for_function("document.querySelector('#assistant').dataset.state === 'listening'")
            self.assertEqual(page.locator('#assistant').get_attribute('data-state'),'listening')
            page.evaluate("window.fakeRecognition.onresult({resultIndex:0,results:[Object.assign([{transcript:'search agent'}],{isFinal:true})]})")
            page.locator('#lab-transcript').get_by_text('Found', exact=False).wait_for()
            self.assertIn('Found',page.locator('#lab-transcript').inner_text())
            page.locator('#lab-stop').click()
            self.assertEqual(page.locator('#assistant').get_attribute('data-state'),'idle')
            page.locator('#lab-close').click()
            self.assertFalse(page.locator('#assistant').is_visible())
        finally: page.close()


    def test_continuous_voice_waits_for_reply_mock(self):
        page=self.browser.new_page()
        page.add_init_script("""window.recStarts=0;window.SpeechRecognition=class {start(){window.recStarts++;window.fakeRecognition=this;this.onstart?.()} stop(){this.onend?.()} abort(){this.onend?.()}};Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[{name:'Mock native English',lang:'en-US',voiceURI:'mock-en',localService:true,default:true}],cancel:()=>{},speak:u=>{window.fakeUtterance=u}}});window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}};""")
        try:
            page.goto(self.url)
            page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(self.url) else r.abort())
            page.locator('#lab-assistant-launch').click()
            page.locator('.lab-advanced summary').click()
            page.locator('#lab-continuous').check()
            page.locator('#lab-speak').check()
            self.assertEqual(page.locator('#assistant').get_attribute('data-state'),'speaking')
            self.assertEqual(page.evaluate('window.recStarts'),0)
            page.evaluate('window.fakeUtterance.onend()')
            page.wait_for_function('window.recStarts === 1')
            page.evaluate("window.fakeRecognition.onresult({resultIndex:0,results:[Object.assign([{transcript:'search agent'}],{isFinal:true})]})")
            page.wait_for_function("document.querySelector('#assistant').dataset.state === 'speaking'")
            self.assertIn('Found',page.locator('#lab-transcript').inner_text())
            self.assertEqual(page.locator('#assistant').get_attribute('data-state'),'speaking')
            page.wait_for_timeout(650)
            self.assertEqual(page.evaluate('window.recStarts'),1)
            page.evaluate('window.fakeUtterance.onend()')
            page.wait_for_function('window.recStarts === 2')
            page.locator('#lab-stop').click()
            page.wait_for_timeout(550)
            self.assertEqual(page.evaluate('window.recStarts'),2)
            self.assertEqual(page.locator('#assistant').get_attribute('data-state'),'idle')
        finally: page.close()

    def test_product_suite_browser(self):
        """Exercise published product pages using local Chromium; block external traffic."""
        page = self.browser.new_page(viewport={'width': 375, 'height': 900}, accept_downloads=True)
        errors = []
        external = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        def route(r):
            if r.request.url.startswith(self.url):
                r.continue_()
            else:
                external.append(r.request.url)
                r.abort()
        page.route('**/*', route)
        try:
            page.goto(self.url + 'products/')
            self.assertEqual(page.locator('.product-card').count(), 7)
            for slug, expected in (
                ('agenteval', 'new_tool_policy_violations'),
                ('agentforge', 'approval_required'),
                ('talentai', 'not_evidenced'),
                ('govprocure', 'added_lines'),
                ('trustai', '[REDACTED:api_key]'),
                ('knowledgeai', 'evidence_found'),
                ('finops', '4.625000'),
            ):
                page.goto(self.url + 'products/' + slug + '/')
                self.assertIn(expected, page.locator('#result').inner_text(), slug)
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), slug)
                self.assertTrue(page.locator('#input').evaluate('(e)=>e.readOnly'))
                base = page.locator('#result').inner_text()
                page.locator('#input').evaluate("(e)=>e.value='{tampered}'")
                page.locator('#run').click()
                self.assertEqual(page.locator('#result').inner_text(), base)
                page.locator('#scenario').select_option('alternate')
                self.assertNotEqual(page.locator('#result').inner_text(), base)
                if slug == 'talentai':
                    self.assertEqual(page.locator('#status').inner_text(), 'Input rejected')
                    self.assertTrue(page.locator('#save').is_disabled())
                else:
                    self.assertEqual(page.locator('#status').inner_text(), 'Calculated locally')
                page.locator('#reset').click()
                self.assertEqual(page.locator('#result').inner_text(), base)
                self.assertTrue(page.locator('#save').is_enabled())
                with page.expect_download() as info:
                    page.locator('#save').click()
                self.assertEqual(info.value.suggested_filename, slug + '-synthetic-report.json')
                self.assertEqual(page.locator('a[download], a[href*="/archive/refs/"]').count(), 0)
                self.assertEqual(page.locator('a[href="../#partnerships"]').count(), 2)
                self.assertEqual(page.locator('nav a[href="../#partnerships"]').count(), 1)
                self.assertEqual(page.locator('a.button[href="../#partnerships"]').count(), 1)
            self.assertFalse(errors)
            self.assertFalse(external)
        finally:
            page.close()

    def test_nexus_public_playground(self):
        """Every NEXUS starter module computes a report without external calls."""
        self.assertTrue(self.page.locator('#nexus-showcase').is_visible())
        for target in ('products','lab','services'):
            self.assertEqual(self.page.locator('#nexus-showcase a[href="nexus/#'+target+'"]').count(),1)
        page=self.browser.new_page(viewport={'width':375,'height':900},accept_downloads=True)
        errors=[]; external=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        def route(r):
            if r.request.url.startswith(self.url): r.continue_()
            else: external.append(r.request.url); r.abort()
        page.route('**/*',route)
        try:
            page.goto(self.url+'nexus/')
            self.assertEqual(page.locator('#cards .product').count(),15)
            self.assertEqual(page.locator('#services article').count(),10)
            self.assertEqual(page.locator('#module option').count(),15)
            self.assertEqual(page.locator('#pilot-offers article').count(),3)
            self.assertEqual(page.locator('.hero a[href="#enterprise"]').count(),1)
            self.assertEqual(page.locator('#enterprise a[href="https://www.linkedin.com/in/govind-singh-kushwah-502038165/"]').count(),1)
            self.assertIn('Do not send credentials',page.locator('#enterprise').inner_text())
            self.assertEqual(page.locator('#enterprise form, #enterprise a[download], #enterprise a[href*="/archive/"]').count(),0)
            self.assertIn("connect-src 'none'",page.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute('content'))
            # Exercise the actual catalogue links, not a separately authored list.
            links = self.page.locator('#lab-results .lab-result a[href^="nexus/?module="]').evaluate_all(
                '(xs)=>xs.map(x=>({href:x.getAttribute("href"),name:x.textContent}))')
            self.assertEqual(len(links),15)
            from urllib.parse import urlsplit, parse_qs
            advertised = set()
            for item in links:
                parts = urlsplit(item['href'])
                value = parse_qs(parts.query)['module'][0]
                self.assertEqual(parts.path,'nexus/')
                self.assertEqual(parts.fragment,'lab')
                page.goto(self.url + item['href'])
                self.assertEqual(page.locator('#module').input_value(),value)
                self.assertEqual(page.locator('#module option:checked').inner_text(),item['name'])
                advertised.add(value)
            self.assertEqual(advertised,set(page.locator('#module option').evaluate_all('(xs)=>xs.map(x=>x.value)')))
            page.goto(self.url+'nexus/?module=not-a-module#lab')
            self.assertEqual(page.locator('#module').input_value(),'eval')
            for value in page.locator('#module option').evaluate_all('(xs)=>xs.map(x=>x.value)'):
                page.locator('#module').select_option(value)
                page.locator('#run').click()
                report=json.loads(page.locator('#output').inner_text())
                self.assertIn('result',report,value)
                self.assertEqual(report['scope'],'local deterministic result')
                self.assertTrue(page.locator('#export').is_enabled())
            with page.expect_download() as info: page.locator('#export').click()
            self.assertTrue(info.value.suggested_filename.endswith('-result.json'))
            page.locator('#input').fill('not JSON')
            self.assertTrue(page.locator('#export').is_disabled())
            self.assertIn('Input changed',page.locator('#output').inner_text())
            page.locator('#run').click()
            self.assertTrue(page.locator('#output').inner_text().startswith('Error:'))
            self.assertTrue(page.locator('#export').is_disabled())
            self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            self.assertFalse(errors)
            self.assertFalse(external)
        finally: page.close()

    def test_research_center_divisions(self):
        """Check the actual linked research pages, metadata and mobile layout."""
        hub = 'network/research-center/'
        slugs = ["publications","technical-advances","open-source","experimental-systems","benchmarks","collaboration","research-workforce","frontier-roadmap"]
        self.page.goto(self.url + hub)
        for slug in slugs:
            self.assertEqual(self.page.locator('#research-divisions a[href="' + slug + '/"]').count(), 1)
        for slug in slugs:
            url = self.url + hub + slug + '/'
            response = self.page.goto(url)
            self.assertEqual(response.status, 200, slug)
            self.assertEqual(self.page.locator('h1').count(), 1)
            self.assertEqual(self.page.locator('link[rel=canonical]').get_attribute('href'), EXPECTED + hub + slug + '/')
            data = json.loads(self.page.locator('script[type="application/ld+json"]').text_content())
            self.assertEqual(data['url'], EXPECTED + hub + slug + '/')
            self.page.set_viewport_size({'width':320,'height':800})
            self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'), slug)
        self.assertFalse(self.errors)

    def test_global_ai_research_mission(self):
        path = 'network/research-center/global-ai-missions/'
        self.assertEqual(self.page.locator('nav a[href="' + path + '"]').count(), 1)
        response = self.page.goto(self.url + path)
        self.assertEqual(response.status, 200)
        self.assertEqual(self.page.locator('h1').count(), 1)
        self.assertEqual(self.page.locator('a[rel="noopener noreferrer"]').count(), 16)
        self.assertEqual(self.page.locator('link[rel=canonical]').get_attribute('href'), EXPECTED + path)
        self.page.set_viewport_size({'width':320,'height':800})
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        self.assertFalse(self.errors)

    def test_priority_research_order(self):
        self.assertEqual(self.page.locator('main > section').first.get_attribute('id'), 'strategic-research-priority')
        path = 'network/research-center/automated-ai-researcher/'
        self.assertEqual(self.page.locator('nav a[href="' + path + '"]').count(), 1)
        self.page.goto(self.url + 'network/research-center/')
        self.assertEqual(self.page.locator('main > section').first.get_attribute('id'), 'strategic-research-priority')
        response = self.page.goto(self.url + path)
        self.assertEqual(response.status, 200)
        self.assertEqual(self.page.locator('h1').count(), 1)
        self.assertEqual(self.page.locator('link[rel=canonical]').get_attribute('href'), EXPECTED + path)
        self.assertFalse(self.errors)


    def test_gawe_ecosystem_filters_and_pinned_sources(self):
        self.page.goto(self.url + 'ecosystem/')
        rows = self.page.locator('#register tr')
        self.assertEqual(rows.count(), 54)
        visible = self.page.locator('#register tr:visible')
        for mode, expected in (('all',54),('permissive',42),('review',12),('fork',13)):
            self.page.locator('#license-filter').select_option(mode)
            self.assertEqual(visible.count(), expected, mode)
            self.assertEqual(self.page.locator('#count').inner_text(), str(expected)+' research candidates')
        self.page.locator('#license-filter').select_option('review')
        self.page.locator('#query').fill('paperclip')
        self.assertEqual(visible.count(),1)
        self.page.locator('#query').fill('no-such-gawe-candidate')
        self.assertEqual(visible.count(),0)
        self.page.locator('#query').fill('')
        self.page.locator('#license-filter').select_option('all')
        self.assertEqual(visible.count(),54)
        for name in ('audit-c02.json','audit-c03.json','audit-c04.json'):
            self.assertEqual(self.page.locator('a[href="'+name+'"]').count(),1)
        def read_json(name):
            with urllib.request.urlopen(self.url+'ecosystem/'+name, timeout=5) as res:
                return json.load(res)
        audit=read_json('audit-c02.json')
        lineage=read_json('audit-c03.json')
        self.assertEqual(len(audit['rows']),54)
        self.assertEqual(len(lineage['forks']),13)
        self.assertEqual(len(audit['templates']),16)
        self.assertEqual(sum(t['roleSlots'] for t in audit['templates']),444)
        for template in audit['templates']:
            base='https://github.com/paperclipai/companies/'
            self.assertEqual(self.page.locator('a[href="'+base+'tree/'+audit['companyPin']+'/'+template['slug']+'"]').count(),2)
            self.assertEqual(self.page.locator('a[href="'+base+'blob/'+audit['companyPin']+'/'+template['slug']+'/LICENSE"]').count(),1)
        self.assertEqual(read_json('audit-c04.json')['checkpoint'],'GAWE-C04')
        self.page.set_viewport_size({'width':320,'height':800})
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        self.assertFalse(self.errors)


    def test_gawe_provenance_gate(self):
        self.page.goto(self.url + 'ecosystem/')
        self.assertEqual(self.page.locator('a[href="audit-c07.json"]').count(),1)
        result = self.page.evaluate("""async () => {
            const {validateProvenance} = await import('./provenance-check.mjs');
            const data = await (await fetch('./audit-c07.json')).json();
            const audit = await (await fetch('./audit-c02.json')).json();
            const valid = validateProvenance(data,audit);
            const clone = () => JSON.parse(JSON.stringify(data));
            const a = clone(); a.rows[1].sourceEvidence.kind='generation-pin';
            const b = clone(); b.rows[0].importClearance=true;
            const c = clone(); c.rows.pop();
            const d = clone(); d.rows[0].manifestBlob='0'.repeat(40);
            return {valid, negative:[a,b,c,d].map(x=>validateProvenance(x,audit).length > 0),
                counts:data.validation.counts, total:data.rows.length};
        }""")
        self.assertEqual(result['valid'],[])
        self.assertEqual(result['negative'],[True]*4)
        self.assertEqual(result['counts'],{'generation-pin':2,'observed-snapshot':12,'unresolved':2})
        self.assertEqual(result['total'],16)
        self.assertFalse(self.errors)

if __name__ == '__main__': unittest.main(verbosity=2)
