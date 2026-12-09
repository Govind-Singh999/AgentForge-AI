import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from urllib.parse import urlsplit, parse_qs
from rfp import review, deadline, verify, source_url, notices, collect, API

URL = 'https://example.com/synthetic-rfp'


class Tests(unittest.TestCase):
    def setUp(self):
        self.path = Path('examples/rfp.txt')
        self.report = review(self.path, URL)
        self.payload = json.loads(Path('examples/notices.json').read_text())

    def test_requirements(self): self.assertEqual([r['line'] for r in self.report['requirements']], [2, 3])
    def test_human_review(self): self.assertEqual(self.report['status'], 'human_review_required')
    def test_deadline_offset(self): self.assertEqual(deadline('2027-01-15T17:00:00-05:00')['utc'], '2027-01-15T22:00:00+00:00')
    def test_ambiguous(self): self.assertIsNone(deadline('2027-01-15T17:00:00')['utc'])
    def test_invalid_date(self): self.assertIsNone(deadline('2027-02-30T17:00:00-05:00')['utc'])
    def test_conflict(self): self.assertTrue(self.report['deadline_conflict'])
    def test_amendment(self): self.assertEqual(self.report['amendment_flags'][0]['line'], 5)
    def test_evidence(self): self.assertTrue(verify(self.path, self.report['requirements'][0]))
    def test_tamper(self): self.assertFalse(verify(self.path, dict(self.report['requirements'][0], excerpt='changed')))
    def test_changed_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'changed.txt'; p.write_bytes(self.path.read_bytes()+b' ')
            self.assertFalse(verify(p, self.report['requirements'][0]))
    def test_urls(self):
        for url in ['http://sam.gov/x', 'https://sam.gov.evil.com/x', 'https://u:p@sam.gov/x', 'https://sam.gov/x?key=secret']:
            with self.assertRaises(ValueError): source_url(url)
    def test_notices(self):
        r = notices(self.payload); self.assertEqual(len(r), 2); self.assertIsNone(r[1]['deadline']['utc'])
    def test_denied(self):
        with patch('rfp.urllib.request.build_opener') as op:
            with self.assertRaises(PermissionError): collect('2026-12-01', '2026-12-09')
            op.assert_not_called()
    def test_api_contract(self):
        with patch.dict(os.environ, {'SAM_API_KEY':'synthetic-key'}), patch('rfp.urllib.request.build_opener') as op:
            response = MagicMock(); response.status = 200; response.headers.get_content_type.return_value = 'application/json'
            response.read.return_value = json.dumps(self.payload).encode(); op.return_value.open.return_value.__enter__.return_value = response
            self.assertEqual(len(collect('2026-12-01', '2026-12-09', True)), 2)
            url = op.return_value.open.call_args.args[0]; self.assertEqual(url.split('?')[0], API)
            self.assertEqual(parse_qs(urlsplit(url).query)['postedFrom'], ['12/01/2026'])
    def test_secret_error(self):
        with patch.dict(os.environ, {'SAM_API_KEY':'synthetic-key'}), patch('rfp.urllib.request.build_opener') as op:
            op.return_value.open.side_effect = RuntimeError('synthetic-key')
            with self.assertRaisesRegex(RuntimeError, '^SAM retrieval failed; check access and response$'):
                collect('2026-12-01', '2026-12-09', True)
