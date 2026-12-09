import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
from agentforge import chat_draft


class EndpointTests(unittest.TestCase):
    def test_redirect_never_reaches_second_origin(self):
        seen = []
        class Sink(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(bool(self.headers.get('Authorization')))
                self.send_response(200); self.end_headers()
                self.wfile.write(b'{"choices":[{"message":{"content":"fixture"}}]}')
            def log_message(self, *args): pass
        class Source(BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(302)
                self.send_header('Location', f'http://127.0.0.1:{sink.server_port}/other')
                self.end_headers()
            def log_message(self, *args): pass
        with HTTPServer(('127.0.0.1', 0), Sink) as sink, HTTPServer(('127.0.0.1', 0), Source) as source:
            servers = [sink, source]
            threads = [threading.Thread(target=s.serve_forever, daemon=True) for s in servers]
            for t in threads: t.start()
            try:
                with patch.dict(os.environ, {'AI_CHAT_URL':f'http://127.0.0.1:{source.server_port}/chat', 'AI_MODEL':'fixture', 'AI_API_KEY':'synthetic-test-only'}):
                    with self.assertRaisesRegex(ValueError, 'redirect refused'): chat_draft({})
                self.assertEqual(seen, [])
            finally:
                for s in servers: s.shutdown()
                for t in threads: t.join()

    def test_config_rejects_userinfo(self):
        with patch.dict(os.environ, {'AI_CHAT_URL':'https://user@example.invalid/chat', 'AI_MODEL':'fixture'}):
            with self.assertRaises(ValueError): chat_draft({})

    def test_direct_loopback(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length']))
                self.send_response(200); self.end_headers()
                self.wfile.write(b'{"choices":[{"message":{"content":"fixture"}}]}')
            def log_message(self,*args): pass
        with HTTPServer(('127.0.0.1', 0), Handler) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True); t.start()
            try:
                with patch.dict(os.environ, {'AI_CHAT_URL':f'http://127.0.0.1:{server.server_port}/chat', 'AI_MODEL':'fixture', 'AI_API_KEY':''}):
                    self.assertEqual(chat_draft({}), 'fixture')
            finally:
                server.shutdown(); t.join()
