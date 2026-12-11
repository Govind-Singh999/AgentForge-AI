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
        self.assertEqual(self.page.locator('[data-track=related]').count(),4)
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
            self.assertEqual(ET.fromstring(response.read()).find('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc').text,EXPECTED)
    def test_no_external_assets(self):
        self.assertEqual(self.page.locator('script[src],link[rel=stylesheet],iframe,form').count(),0)
        self.assertFalse(self.errors)


    def test_global_catalog(self):
        self.assertEqual(self.page.locator('#lab-results .lab-result').count(), 166)
        self.page.locator('#lab-query').fill('agent')
        n = self.page.locator('#lab-results .lab-result').count()
        self.assertGreater(n, 0); self.assertLess(n, 166)
        self.page.locator('#lab-category').select_option('agentic-ai')
        self.assertGreater(self.page.locator('#lab-results .lab-result').count(), 0)
        self.page.locator('#lab-reset').click()
        self.assertEqual(self.page.locator('#lab-results .lab-result').count(), 166)
        self.assertFalse(self.errors)
    def test_assistant_text_and_controls(self):
        self.page.locator('#lab-assistant-launch').click()
        self.assertTrue(self.page.locator('#assistant').is_visible())
        self.page.locator('#lab-message').fill('count repositories')
        self.page.locator('#lab-send').click()
        self.page.get_by_text('166 public repositories', exact=False).last.wait_for()
        self.assertIn('166 public repositories', self.page.locator('#lab-transcript').inner_text())
        self.assertFalse(self.page.locator('#lab-public-consent').is_checked())
        self.page.locator('details.lab-advanced summary').click()
        self.page.locator('#lab-access-mode').select_option('local')
        self.page.locator('#lab-message').fill('search agent')
        self.page.locator('#lab-message').press('Enter')
        self.page.locator('#lab-transcript a').first.wait_for()
        self.assertGreater(self.page.locator('#lab-transcript a').count(),0)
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
    def mock_voice_page(self):
        # Browser mocks exercise the real page; no microphone or remote speech service.
        page = self.browser.new_page()
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(self.url) else r.abort())
        page.add_init_script("""window.recStarts=0;
        window.SpeechRecognition=class {start(){window.recStarts++;window.fakeRecognition=this;this.onstart?.()} stop(){this.onend?.()} abort(){this.onend?.()}};
        Object.defineProperty(window,'speechSynthesis',{value:{getVoices:()=>[{name:'Mock native voice',lang:'en-US',voiceURI:'mock',localService:true}],cancel:()=>{},speak:u=>{window.fakeUtterance=u}}});
        window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}};""")
        page.goto(self.url)
        page.locator('#lab-assistant-launch').click()
        page.wait_for_function("document.querySelector('#assistant').dataset.state === 'speaking'")
        page.evaluate('window.fakeUtterance.onend()')
        page.wait_for_function("document.querySelector('#assistant').dataset.state === 'listening'")
        page.locator('details.lab-advanced summary').click()
        page.locator('#lab-access-mode').select_option('local')
        return page

    def test_assistant_voice_lifecycle_mock(self):
        page = self.mock_voice_page()
        try:
            page.evaluate("""{const result=[{transcript:'search agent'}];result.isFinal=true;window.fakeRecognition.onresult({resultIndex:0,results:[result]})}""")
            page.locator('#lab-transcript').get_by_text('Found',exact=False).wait_for()
            page.locator('#lab-stop').click()
            self.assertEqual(page.locator('#assistant').get_attribute('data-state'),'idle')
            page.locator('#lab-close').click()
            self.assertFalse(page.locator('#assistant').is_visible())
        finally: page.close()

    def test_continuous_voice_waits_for_reply_mock(self):
        page = self.mock_voice_page()
        try:
            self.assertEqual(page.evaluate('window.recStarts'),1)
            page.evaluate("""{const result=[{transcript:'search agent'}];result.isFinal=true;window.fakeRecognition.onresult({resultIndex:0,results:[result]})}""")
            page.wait_for_function("document.querySelector('#assistant').dataset.state === 'speaking'")
            page.wait_for_timeout(650)
            self.assertEqual(page.evaluate('window.recStarts'),1)
            page.evaluate('window.fakeUtterance.onend()')
            page.wait_for_function('window.recStarts === 2')
            page.locator('#lab-stop').click()
            page.wait_for_timeout(550)
            self.assertEqual(page.evaluate('window.recStarts'),2)
            self.assertEqual(page.locator('#assistant').get_attribute('data-state'),'idle')
        finally: page.close()

if __name__ == '__main__': unittest.main(verbosity=2)
