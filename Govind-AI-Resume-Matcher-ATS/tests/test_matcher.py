import json
import tempfile
import unittest
from pathlib import Path
from matcher import inspect, requirements, ReviewStore, benchmark


def report(lines, required=('java',), preferred=()):
    return inspect({'required':list(required),'preferred':list(preferred)}, {'id':'SYN-001','technical_evidence':lines})


class Tests(unittest.TestCase):
    def test_boundary(self): self.assertEqual(report(['JavaScript'])['skills'][0]['state'],'not_found')
    def test_alias(self): self.assertEqual(report(['Amazon Web Services'],('aws',))['skills'][0]['state'],'mention')
    def test_negation(self): self.assertEqual(report(['No AWS experience'],('aws',))['skills'][0]['state'],'negation_context')
    def test_mixed(self): self.assertEqual(report(['Java project','No Java experience'])['skills'][0]['state'],'mixed_context')
    def test_punctuation(self): self.assertEqual(report(['C#'],('c++',))['skills'][0]['state'],'not_found')
    def test_provenance(self): self.assertEqual(report(['Other','Java project'])['skills'][0]['evidence'][0]['line'],2)
    def test_preferred(self): self.assertEqual(report([],preferred=('react',))['skills'][1]['group'],'preferred')
    def test_human_review(self): self.assertEqual(report(['Java'])['status'],'human_review_required')
    def test_duplicate(self):
        with self.assertRaises(ValueError): requirements({'required':['java'],'preferred':['java']})
    def test_unknown(self):
        with self.assertRaises(ValueError): requirements({'required':['unknown']})
    def test_empty(self):
        with self.assertRaises(ValueError): requirements({'required':[]})
    def test_id(self):
        with self.assertRaises(ValueError): inspect({'required':['java']},{'id':'real name','technical_evidence':[]})
    def test_evidence_limit(self):
        with self.assertRaises(ValueError): report(['x'*501])
    def test_persistent_review(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'review.db'; s=ReviewStore(path)
            ident=s.add({'required':['java']},{'id':'SYN-001','technical_evidence':['Java']})
            self.assertFalse(s.get(ident)['reviewed']); s.close(); s=ReviewStore(path)
            try:
                s.mark_reviewed(ident,'operator'); self.assertTrue(s.get(ident)['reviewed'])
                with self.assertRaises(ValueError): s.mark_reviewed(ident,'operator')
                with self.assertRaises(ValueError): s.mark_reviewed(999,'operator')
            finally: s.close()
    def test_benchmark(self):
        r=benchmark(json.loads(Path('examples/benchmark.json').read_text()))
        self.assertEqual((r['cases'],r['labels'],r['correct']),(6,11,11))
    def test_empty_benchmark(self):
        with self.assertRaises(ValueError): benchmark([])
    def test_contrasting_clauses(self):
        skills = report(['Java experience but no AWS experience.'], ('java','aws'))['skills']
        self.assertEqual([s['state'] for s in skills], ['mention','negation_context'])
    def test_same_line_mixed(self):
        s = report(['AWS project; no AWS certification.'], ('aws',))['skills'][0]
        self.assertEqual(s['state'], 'mixed_context')
        self.assertEqual([e['line'] for e in s['evidence']], [1,1])
