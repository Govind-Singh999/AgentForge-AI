import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch
from job_search import board_token, collect, dedupe, fetch_json, normalize, plain, safe_link, search


class Tests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(Path('examples/jobs.json').read_text())
        self.rows = normalize('synthetic', self.payload)

    def test_normalize(self):
        self.assertEqual(len(self.rows), 4)
        self.assertEqual(self.rows[0]['url'], 'https://example.com/jobs/1')

    def test_dedupe(self):
        rows, conflicts = dedupe(self.rows)
        self.assertEqual(len(rows), 3); self.assertEqual(conflicts, [])

    def test_conflict(self):
        rows, conflicts = dedupe([self.rows[0], dict(self.rows[0], title='Different')])
        self.assertEqual(rows[0]['title'], 'Java Developer'); self.assertEqual(len(conflicts), 1)

    def test_distinct_board(self):
        self.assertEqual(len(dedupe([self.rows[0], dict(self.rows[0], board='other')])[0]), 2)

    def test_exact_location_and_skills(self):
        rows = search(dedupe(self.rows)[0], 'Salt Lake City, UT', ['Java', 'AWS'])
        self.assertEqual([r['id'] for r in rows], [1])

    def test_java_boundary(self):
        self.assertEqual([r['id'] for r in search(dedupe(self.rows)[0], skills=['Java'])], [1, 3])

    def test_location_boundary(self):
        self.assertEqual(search(self.rows, 'UTX'), [])

    def test_title(self):
        self.assertEqual([r['id'] for r in search(self.rows, title='JavaScript')], [2])

    def test_html(self):
        self.assertEqual(plain('&lt;p&gt;AWS&lt;/p&gt;<script>hidden</script>'), 'AWS')

    def test_invalid_token(self):
        with self.assertRaises(ValueError): board_token('../private')

    def test_link(self):
        for url in ('javascript:alert(1)', 'http://example.com', 'https://u:p@example.com'):
            with self.assertRaises(ValueError): safe_link(url)

    def test_denied(self):
        with patch('job_search.fetch_json') as f:
            with self.assertRaises(PermissionError): collect('test')
            f.assert_not_called()

    def test_endpoint_contract(self):
        with patch('job_search.fetch_json', return_value=self.payload) as f:
            self.assertEqual(len(collect('test', True)), 4)
            f.assert_called_once_with('https://boards-api.greenhouse.io/v1/boards/test/jobs?content=true')

    def test_http(self):
        body = json.dumps(self.payload).encode()
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/redirect':
                    self.send_response(302); self.send_header('Location', '/jobs'); self.end_headers(); return
                self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(body)
            def log_message(self, *args): pass
        with HTTPServer(('127.0.0.1', 0), Handler) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True); t.start()
            try:
                base = f'http://127.0.0.1:{server.server_port}'
                self.assertEqual(fetch_json(base+'/jobs'), self.payload)
                with self.assertRaises(ValueError): fetch_json(base+'/redirect')
            finally:
                server.shutdown(); t.join()
