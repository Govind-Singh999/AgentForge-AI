import tempfile
import unittest
from pathlib import Path
from docx import Document
from pypdf import PdfWriter
from document_intelligence import extract, search, verify, LIMIT


from demo import fixtures, evaluate


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.pdf, self.docx = fixtures(self.root)
        self.docs = [extract(self.pdf), extract(self.docx)]

    def tearDown(self): self.tmp.cleanup()

    def test_pdf_pages(self):
        self.assertEqual([x['locator'] for x in self.docs[0]['units']], ['page:1', 'page:2'])
        self.assertIn('24 hours', self.docs[0]['units'][1]['text'])

    def test_docx_paragraph(self):
        self.assertEqual(self.docs[1]['units'][0]['locator'], 'paragraph:1')
        self.assertIn('weekly', self.docs[1]['units'][0]['text'])

    def test_table(self):
        self.assertEqual(self.docs[1]['units'][1]['locator'], 'table:1/row:1/cell:1')
        self.assertIn('quarterly', self.docs[1]['units'][1]['text'])

    def test_search(self):
        hit = search(self.docs, 'incident escalation', 1)['evidence'][0]
        self.assertEqual(hit['locator'], 'page:2')
        self.assertTrue(verify(self.pdf, hit))

    def test_abstain(self):
        self.assertEqual(search(self.docs, 'spacecraft launch')['status'], 'insufficient_evidence')

    def test_tampered(self):
        h = search(self.docs, 'audit retention', 1)['evidence'][0]
        self.assertFalse(verify(self.pdf, dict(h, excerpt='wrong')))
        self.assertFalse(verify(self.pdf, dict(h, excerpt_sha256='wrong')))
        self.assertFalse(verify(self.pdf, dict(h, line=0)))
        self.assertFalse(verify(self.docx, h))

    def test_changed_document(self):
        h = search(self.docs, 'backup schedule', 1)['evidence'][0]
        d = Document(); d.add_paragraph('Synthetic backup schedule: daily.'); d.save(self.docx)
        self.assertFalse(verify(self.docx, h))

    def test_encrypted(self):
        p = self.root / 'encrypted.pdf'; w = PdfWriter(); w.add_blank_page(100, 100); w.encrypt('fixture')
        with p.open('wb') as f: w.write(f)
        with self.assertRaises(ValueError): extract(p)

    def test_oversized(self):
        p = self.root / 'large.pdf'; p.write_bytes(b'x' * (LIMIT + 1))
        with self.assertRaises(ValueError): extract(p)

    def test_unsupported(self):
        p = self.root / 'x.txt'; p.write_text('test')
        with self.assertRaises(ValueError): extract(p)

    def test_input_validation(self):
        for q, k in [('', 1), ('audit', 0), ('audit', True)]:
            with self.assertRaises(ValueError): search(self.docs, q, k)

    def test_blank_pdf(self):
        p = self.root / 'blank.pdf'; w = PdfWriter(); w.add_blank_page(100, 100)
        with p.open('wb') as f: w.write(f)
        self.assertEqual(search([extract(p)], 'audit')['status'], 'insufficient_evidence')

    def test_benchmark(self):
        self.assertEqual(evaluate(self.root), {'answerable': 4, 'top1_location_matches': 4, 'verified_top1_citations': 4, 'unanswerable': 2, 'abstained': 2})
