import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
from research import capture, origin, parse, research, verify, LIMIT

HTML = b'<h1>Research fixture</h1><p>Audit retention is 90 days.</p><script>fake secret</script><p>Backup schedule is weekly.</p>'


class Tests(unittest.TestCase):
    def setUp(self):
        self.hits = []
        hits = self.hits
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                hits.append(self.path)
                if self.path == '/redirect':
                    self.send_response(302); self.send_header('Location', '/policy'); self.end_headers(); return
                if self.path == '/robots.txt':
                    body = b'User-agent: *\nDisallow: /blocked\n'; kind = 'text/plain'
                else:
                    body = b'x'*(LIMIT+1) if self.path == '/large' else HTML
                    kind = 'text/plain' if self.path == '/plain' else 'text/html'
                self.send_response(200); self.send_header('Content-Type', kind); self.end_headers(); self.wfile.write(body)
            def log_message(self, *args): pass
        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True); self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()

    def capture(self, path='/policy', approve=lambda _: True):
        return capture(self.base+path, self.base, approve, fixture=True)

    def test_public_https_only(self):
        with self.assertRaises(ValueError): origin(self.base)
        self.assertEqual(origin('https://example.com/p'), ('https', 'example.com', 443))

    def test_invalid_urls(self):
        for url in ['file:///x','https://a:b@example.com','https://example.com?q=x','https://example.com/#x','https://example.com:444/x']:
            with self.assertRaises(ValueError): origin(url)

    def test_deny(self):
        with self.assertRaises(PermissionError): self.capture(approve=lambda _: False)
        self.assertEqual(self.hits, [])

    def test_origin_mismatch(self):
        with self.assertRaises(ValueError): capture(self.base+'/policy','https://example.com',lambda _: True,True)
        self.assertEqual(self.hits, [])

    def test_robots(self):
        with self.assertRaises(PermissionError): self.capture('/blocked')
        self.assertEqual(self.hits, ['/robots.txt'])

    def test_redirect(self):
        with self.assertRaises(ValueError): self.capture('/redirect')
        self.assertEqual(self.hits, ['/robots.txt','/redirect'])

    def test_size(self):
        with self.assertRaises(ValueError): self.capture('/large')

    def test_type(self):
        with self.assertRaises(ValueError): self.capture('/plain')

    def test_extract_and_verify(self):
        snap, raw = self.capture()
        h = research([snap], 'audit retention', 1)['evidence'][0]
        self.assertEqual(h['paragraph'], 2)
        self.assertTrue(verify(snap, raw, h))
        self.assertEqual(self.hits, ['/robots.txt','/policy'])
        self.assertNotIn('fake secret', str(snap))

    def test_tamper(self):
        snap, raw = self.capture(); h = research([snap],'audit retention')['evidence'][0]
        for changed in [dict(h,excerpt='wrong'),dict(h,paragraph=0),dict(h,url='https://example.com')]:
            self.assertFalse(verify(snap,raw,changed))
        self.assertFalse(verify(snap,raw+b' ',h))

    def test_abstain(self):
        snap, _ = self.capture()
        self.assertEqual(research([snap],'volcano forecast')['status'],'insufficient_evidence')

    def test_multiple_sources(self):
        a, _ = self.capture(); b, _ = self.capture('/other')
        self.assertEqual(len(research([a,b],'backup schedule')['evidence']),2)

    def test_nonpublic_dns(self):
        from research import fetch
        with patch('research.socket.getaddrinfo',return_value=[(0,0,0,'',('127.0.0.1',443))]):
            with self.assertRaises(ValueError): fetch('https://example.com','text/html')

    def test_parser(self):
        self.assertEqual(parse(b'<p>Hello <b>world</b></p><style>hidden</style>'),['Hello world'])
