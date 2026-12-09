import copy
import json
import unittest
from pathlib import Path
from sourcing import build, group, fingerprint, approve, term, load


class Tests(unittest.TestCase):
    def setUp(self):
        self.request = load('examples/request.json')
        self.tax = load('examples/taxonomy.json')
        self.plan = build(self.request, self.tax)

    def test_four_strategies(self): self.assertEqual(set(self.plan['queries']), {'broad','domain','peer','combined'})
    def test_skill_groups(self):
        q = self.plan['queries']['broad']
        self.assertIn('("Java" OR "Core Java" OR "J2EE" OR "Jakarta EE") AND ("AWS" OR "Amazon Web Services")', q)
    def test_domain(self):
        self.assertIn('"loan origination"', self.plan['queries']['domain'])
        self.assertNotIn('Fictional Cedar Bank', self.plan['queries']['domain'])
    def test_peer(self): self.assertIn('"Fictional Cedar Bank"', self.plan['queries']['peer'])
    def test_combined(self):
        q = self.plan['queries']['combined']
        self.assertIn('"KYC"',q); self.assertIn('"Fictional Cedar Bank"',q)
    def test_location(self): self.assertIn('("Charlotte NC" OR "Charlotte North Carolina")',self.plan['queries']['broad'])
    def test_no_location(self):
        self.request['location'] = []; self.assertNotIn('Charlotte',build(self.request,self.tax)['queries']['broad'])
    def test_dedup(self): self.assertEqual(group(['AWS','aws',' AWS ']), '("AWS")')
    def test_injection(self):
        for s in ['Java" OR "x','x\\y','a\nb','', 'x'*101]:
            with self.assertRaises(ValueError): term(s)
    def test_unknown_domain(self):
        self.request['domain']='unknown'
        with self.assertRaises(ValueError): build(self.request,self.tax)
    def test_unknown_skill(self):
        self.request['skills']=['unknown']
        with self.assertRaises(ValueError): build(self.request,self.tax)
    def test_duplicate_skill(self):
        self.request['skills']=['Java','Java']
        with self.assertRaises(ValueError): build(self.request,self.tax)
    def test_review_required(self): self.assertEqual(self.plan['status'],'human_review_required')
    def test_approval(self):
        r=approve(self.plan,fingerprint(self.plan),'reviewer1')
        self.assertEqual(r['status'],'approved_for_manual_use_only')
    def test_changed_plan(self):
        h=fingerprint(self.plan); altered=copy.deepcopy(self.plan); altered['queries']['broad']='changed'
        with self.assertRaises(ValueError): approve(altered,h,'reviewer1')
    def test_invalid_reviewer(self):
        with self.assertRaises(ValueError): approve(self.plan,fingerprint(self.plan),'')
    def test_stability(self): self.assertEqual(fingerprint(self.plan),fingerprint(build(self.request,self.tax)))
