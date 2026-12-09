import sqlite3
import tempfile
import unittest
from pathlib import Path
from crm import CRM, utc


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.path = Path(self.tmp.name)/'state.db'
        self.c = CRM(self.path); self.l = self.c.lead('Fictional Cedar LLC')
        self.o = self.c.opportunity(self.l,'Synthetic project',1000000)

    def tearDown(self): self.c.close(); self.tmp.cleanup()
    def test_lead_dedup(self): self.assertEqual(self.c.lead(' fictional  CEDAR llc '),self.l)
    def test_opp_dedup(self): self.assertEqual(self.c.opportunity(self.l,'synthetic PROJECT',1000000),self.o)
    def test_conflict(self):
        with self.assertRaises(ValueError): self.c.opportunity(self.l,'Synthetic project',10)
    def test_cents(self):
        for amount in (-1,True,1.5):
            with self.assertRaises(ValueError): self.c.opportunity(self.l,'x',amount)
    def test_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError): self.c.opportunity(999,'x',10)
    def test_pending(self):
        self.c.propose(self.o,'qualified'); self.assertEqual(self.c.pipeline()['new']['count'],1)
    def test_approve(self):
        self.c.decide(self.c.propose(self.o,'qualified'),'operator',True)
        self.assertEqual(self.c.pipeline()['qualified'],{'count':1,'usd_cents':1000000})
    def test_deny(self):
        self.c.decide(self.c.propose(self.o,'qualified'),'operator',False)
        self.assertEqual(self.c.pipeline()['new']['count'],1)
    def test_duplicate_pending(self):
        self.c.propose(self.o,'qualified')
        with self.assertRaises(ValueError): self.c.propose(self.o,'lost')
    def test_invalid_transition(self):
        with self.assertRaises(ValueError): self.c.propose(self.o,'won')
    def test_repeat_decision(self):
        r=self.c.propose(self.o,'lost'); self.c.decide(r,'operator',True)
        with self.assertRaises(ValueError): self.c.decide(r,'operator',False)
        with self.assertRaises(ValueError): self.c.propose(self.o,'qualified')
    def test_followup(self):
        d='2027-01-01T10:00:00-05:00'; f=self.c.followup(self.o,d,'Review proposal')
        self.assertEqual(self.c.due('2027-01-01T14:59:59+00:00'),[])
        self.assertEqual(self.c.due('2027-01-01T15:00:00+00:00')[0]['id'],f)
        self.assertTrue(self.c.complete(f)); self.assertFalse(self.c.complete(f))
        self.assertEqual(self.c.due('2027-01-02T00:00:00+00:00'),[])
    def test_followup_dedup(self):
        self.assertEqual(self.c.followup(self.o,'2027-01-01T10:00:00-05:00','Review'),self.c.followup(self.o,'2027-01-01T15:00:00+00:00','Review'))
    def test_naive_date(self):
        with self.assertRaises(ValueError): utc('2027-01-01T10:00:00')
    def test_reopen(self):
        r=self.c.propose(self.o,'qualified'); self.c.close(); self.c=CRM(self.path)
        self.c.decide(r,'operator',True); self.assertEqual(self.c.pipeline()['qualified']['count'],1)
    def test_pipeline(self):
        self.c.opportunity(self.l,'Another project',500)
        self.assertEqual(self.c.pipeline()['new'],{'count':2,'usd_cents':1000500})
