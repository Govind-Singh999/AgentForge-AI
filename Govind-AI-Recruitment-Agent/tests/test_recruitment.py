import json
import unittest
from pathlib import Path
from recruitment import evidence, job_plan, run, benchmark

class Tests(unittest.TestCase):
    def test_java_not_javascript(self):
        self.assertFalse(evidence('JavaScript','java'))
    def test_alias(self):
        self.assertTrue(evidence('Amazon Web Services','aws'))
    def test_punctuation(self):
        self.assertTrue(evidence('C++','c++'))
        self.assertFalse(evidence('C#','c++'))
    def test_normalization(self):
        self.assertTrue(evidence('Ｐｙｔｈｏｎ','python'))
    def test_duplicate_skill(self):
        with self.assertRaises(ValueError): job_plan({'required':['java','Java']})
    def test_overlap(self):
        with self.assertRaises(ValueError): job_plan({'required':['java'],'preferred':['java']})
    def test_unknown_skill(self):
        with self.assertRaises(ValueError): job_plan({'required':['unknown']})
    def test_no_required(self):
        with self.assertRaises(ValueError): job_plan({'required':[]})
    def test_no_personal_id(self):
        with self.assertRaises(ValueError): run({'required':['java']},[{'id':'Jane Doe','technical_evidence':'Java'}])
    def test_duplicate_candidate(self):
        c={'id':'SYN-001','technical_evidence':'Java'}
        with self.assertRaises(ValueError): run({'required':['java']},[c,c])
    def test_review_gate(self):
        r=run({'required':['aws']},[{'id':'SYN-001','technical_evidence':'AWS','name':'ignored'}])
        self.assertEqual(r['results'][0]['status'],'human_review_required')
        self.assertNotIn('name',str(r)); self.assertEqual(r['external_actions'],0)
    def test_order_preserved(self):
        r=run({'required':['java']},[{'id':'SYN-002','technical_evidence':''},{'id':'SYN-001','technical_evidence':'Java'}])
        self.assertEqual([x['id'] for x in r['results']],['SYN-002','SYN-001'])
    def test_boolean(self):
        self.assertEqual(run({'required':['java','aws']},[])['search_query'],'("java") AND ("aws" OR "amazon web services")')
    def test_benchmark(self):
        r=benchmark(json.loads(Path('examples/benchmark.json').read_text()))
        self.assertEqual((r['cases'],r['skill_labels'],r['matched_labels']),(6,11,11))
    def test_empty_benchmark(self):
        with self.assertRaises(ValueError): benchmark({'cases':[]})
    def test_negated_skill(self):
        self.assertFalse(evidence('No AWS experience','aws'))
    def test_contrasting_clauses(self):
        text = 'Java experience but no AWS experience.'
        self.assertTrue(evidence(text,'java'))
        self.assertFalse(evidence(text,'aws'))
