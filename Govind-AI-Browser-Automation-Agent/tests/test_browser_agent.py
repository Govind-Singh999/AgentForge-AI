import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
from browser_agent import origin, run, LIMIT


class Tests(unittest.TestCase):
    def test_origin(self):
        self.assertEqual(origin('https://example.com/a'), ('https','example.com',443))
    def test_unsafe_urls(self):
        for url in ['file:///tmp/a','http://example.com','https://u:p@example.com','https://example.com?a=b','https://example.com/#x','https://example.com\\@evil.com']:
            with self.subTest(url=url), self.assertRaises(ValueError): origin(url)
    def test_wrong_origin(self):
        with self.assertRaises(ValueError): run('https://evil.example/a','https://example.com')
    def test_wrong_port(self):
        with self.assertRaises(ValueError): run('https://example.com:444/a','https://example.com')
    def test_denial(self):
        with patch('browser_agent.fetch') as f:
            self.assertEqual(run('https://example.com/a','https://example.com'),{'status':'denied'})
            f.assert_not_called()
    def test_strict_approval(self):
        with patch('browser_agent.fetch') as f:
            self.assertEqual(run('https://example.com/a','https://example.com',lambda _:1),{'status':'denied'})
            f.assert_not_called()


class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.hits=[]
        hits=self.hits
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                hits.append(self.path)
                if self.path=='/redirect':
                    self.send_response(302); self.send_header('Location','/target'); self.end_headers(); return
                body = (b'x'*(LIMIT+1) if self.path=='/large' else
                        b'<html><title>Demo</title><body><h1>Local fixture</h1><script>document.body.innerText="script ran";fetch("/script")</script><img src="/image"><iframe src="/frame"></iframe></body></html>')
                body = body.replace(b'src="/', f'src="http://127.0.0.1:{self.server.server_port}/'.encode())
                self.send_response(200); self.send_header('Content-Type','text/plain' if self.path=='/plain' else 'text/html'); self.end_headers(); self.wfile.write(body)
            def log_message(self,*args): pass
        self.server=HTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
        self.base=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
    def test_real_browser(self):
        r=run(self.base+'/demo',self.base,lambda _:True)
        self.assertEqual(r['title'],'Demo'); self.assertIn('Local fixture',r['text']); self.assertNotIn('script ran',r['text'])
        self.assertEqual(self.hits,['/demo']); self.assertEqual(len(r['decoded_html_sha256']),64)
    def test_redirect(self):
        with self.assertRaises(ValueError): run(self.base+'/redirect',self.base,lambda _:True)
        self.assertEqual(self.hits,['/redirect'])
    def test_size(self):
        with self.assertRaises(ValueError): run(self.base+'/large',self.base,lambda _:True)
    def test_content_type(self):
        with self.assertRaises(ValueError): run(self.base+'/plain',self.base,lambda _:True)
