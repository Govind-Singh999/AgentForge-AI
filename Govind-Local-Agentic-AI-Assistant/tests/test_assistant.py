import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from assistant import Assistant, Ollama, proposal, search


def reply(text='hello'):
    return json.dumps({'action': 'reply', 'text': text})


def request_search(text='policy'):
    return json.dumps({'action': 'search', 'text': text})


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root/'docs').mkdir()
        self.docs = self.root/'docs'
        (self.docs/'example.txt').write_text('Synthetic policy: logs retained for 90 days.\nOther line.', encoding='utf-8')
        self.engines = []

    def tearDown(self):
        for e in self.engines:
            e.close()
        self.tmp.cleanup()

    def engine(self, model):
        e = Assistant(self.root/'state.db', self.docs, model)
        self.engines.append(e)
        return e

    def test_reply(self):
        self.assertEqual(self.engine(lambda _: reply()).ask('hi')['reply'], 'hello')

    def test_denial(self):
        self.assertEqual(self.engine(lambda _: request_search()).ask('find policy')['status'], 'denied')

    def test_approval(self):
        r = self.engine(lambda _: request_search()).ask('find policy', lambda a: a['text']=='policy')
        self.assertEqual(r['evidence'][0]['line'], 1)
        self.assertIn('90 days', r['evidence'][0]['excerpt'])

    def test_strict_approval(self):
        r = self.engine(lambda _: request_search()).ask('find policy', lambda _: 1)
        self.assertEqual(r['status'], 'denied')

    def test_unknown_action(self):
        with self.assertRaises(ValueError): proposal('{"action":"shell","text":"anything"}')

    def test_extra_fields(self):
        with self.assertRaises(ValueError): proposal('{"action":"search","text":"policy","path":".."}')

    def test_malformed(self):
        with self.assertRaises(ValueError): proposal('not JSON')

    def test_persistence(self):
        self.engine(lambda _: reply('stored')).ask('earlier')
        seen = []
        self.engine(lambda m: seen.extend(m) or reply()).ask('next')
        self.assertIn({'role':'assistant','content':'stored'}, seen)

    def test_clear(self):
        e = self.engine(lambda _: reply()); e.ask('old'); e.clear()
        self.assertEqual(e.db.execute('SELECT count(*) FROM turns').fetchone()[0], 0)

    def test_no_evidence_in_memory(self):
        e = self.engine(lambda _: request_search()); e.ask('find', lambda _: True)
        self.assertNotIn('90 days', str(e.db.execute('SELECT * FROM turns').fetchall()))

    def test_symlink(self):
        p = self.root/'private.txt'; p.write_text('secret policy')
        try: (self.docs/'link.txt').symlink_to(p)
        except OSError: self.skipTest('Symlinks unavailable')
        self.assertEqual(len(search(self.docs,'policy')), 1)

    def test_non_text(self):
        (self.docs/'hidden.csv').write_text('policy')
        self.assertEqual(len(search(self.docs,'policy')), 1)

    def test_no_hits(self):
        self.assertEqual(search(self.docs,'spaceship'), [])

    def test_size_limit(self):
        (self.docs/'large.txt').write_text('policy '*20000)
        self.assertEqual(len(search(self.docs,'policy')), 1)

    def test_cloud_model_rejected(self):
        with self.assertRaises(ValueError): Ollama('model-cloud')

    def test_http_contract(self):
        seen = []
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append((self.path,json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                self.send_response(200); self.end_headers()
                self.wfile.write(json.dumps({'message':{'content':reply()}}).encode())
            def log_message(self,*args): pass
        with HTTPServer(('127.0.0.1',0),Handler) as server:
            t = threading.Thread(target=server.handle_request); t.start()
            try: self.assertEqual(Ollama('test-model',server.server_port)([]),reply())
            finally: t.join(2)
        self.assertEqual(seen[0][0],'/api/chat')
        self.assertEqual(seen[0][1]['format'],'json')
        self.assertFalse(seen[0][1]['stream'])
