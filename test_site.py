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
        self.page.route('**/*', lambda r: r.abort())
        self.page.set_content((ROOT / 'index.html').read_text(encoding='utf-8'))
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

if __name__ == '__main__': unittest.main(verbosity=2)
