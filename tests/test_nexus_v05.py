import tempfile
import unittest
import wave
import struct
from pathlib import Path
from nexus_finops import reconcile
from nexus_voicebench import analyze_wav
from nexus_access import Access, ScopedMemory
from nexus_memory import Scope

R={'m':{'input_tokens':'2','cached_input_tokens':'0.5','output_tokens':'6'}}
def event(i='a',task='t',status='succeeded',**changes):
    return dict(attempt_id=i,task_id=task,model='m',status=status,input_tokens=1000000,cached_input_tokens=200000,output_tokens=500000,**{}) | changes

class FinOpsTests(unittest.TestCase):
    def test_retry_cost(self):
        r=reconcile([event(status='failed'),event('b')],R,'10');self.assertEqual(r['total_cost_usd'],'9.400000');self.assertEqual(r['cost_per_successful_task_usd'],'9.400000');self.assertEqual(r['successful_tasks'],1)
    def test_unknown_not_zero(self):
        r=reconcile([event(output_tokens=None)],R,'10');self.assertIsNone(r['total_cost_usd']);self.assertIsNone(r['cost_per_successful_task_usd']);self.assertEqual(r['budget_status'],'unknown')
    def test_known_over_budget(self):
        self.assertEqual(reconcile([event(),event('b',output_tokens=None)],R,'1')['budget_status'],'over_budget')
    def test_duplicate(self):
        with self.assertRaises(ValueError):reconcile([event(),event()],R,'10')
    def test_no_success(self):
        self.assertIsNone(reconcile([event(status='failed')],R,'10')['cost_per_successful_task_usd'])
    def test_bad_cached(self):
        with self.assertRaises(ValueError):reconcile([event(cached_input_tokens=1000001)],R,'10')
    def test_unknown_cached_invalid_other(self):
        with self.assertRaises(ValueError):reconcile([event(cached_input_tokens=None,output_tokens=True)],R,'10')
    def test_no_rounding_before_division(self):
        r=reconcile([event(input_tokens=1,cached_input_tokens=0,output_tokens=0),event('b','u',input_tokens=0,cached_input_tokens=0,output_tokens=0)],R,'10');self.assertEqual(r['cost_per_successful_task_usd'],'0.000001')

class VoiceTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'audio.wav'
    def tearDown(self):self.tmp.cleanup()
    def create(self,samples,channels=1,width=2):
        with wave.open(str(self.path),'wb') as w:
            w.setnchannels(channels);w.setsampwidth(width);w.setframerate(8000);w.writeframes(struct.pack('<'+'h'*len(samples),*samples))
    def test_silence(self):
        self.create([0]*8000);r=analyze_wav(self.path);self.assertEqual(r['duration_seconds'],1);self.assertIsNone(r['rms_dbfs']);self.assertEqual(r['near_zero_sample_fraction'],1)
    def test_clipping(self):
        self.create([-32768,32767,0,0]);self.assertEqual(analyze_wav(self.path)['clipped_sample_fraction'],.5)
    def test_known_rms(self):
        self.create([16384,-16384]*100);self.assertAlmostEqual(analyze_wav(self.path)['rms_dbfs'],-6.021,places=3)
    def test_stereo(self):
        self.create([1000,-1000]*8000,2);r=analyze_wav(self.path);self.assertEqual(r['channels'],2);self.assertEqual(r['duration_seconds'],1)
    def test_bad_width(self):
        self.create([100]*10,width=1)
        with self.assertRaises(ValueError):analyze_wav(self.path)
    def test_truncated(self):
        self.create([100]*100);self.path.write_bytes(self.path.read_bytes()[:-2]);
        with self.assertRaises(ValueError):analyze_wav(self.path)

class AccessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name);self.now=10;self.a=Access(p/'access.db',lambda:self.now);self.m=ScopedMemory(self.a,p/'memory.db');self.w=self.a.issue(Scope('a','u'),'writer');self.r=self.a.issue(Scope('a','u'),'reader');self.other=self.a.issue(Scope('b','u'),'writer');self.m.put(self.w,'policy','Audit logs retention is ninety days.',consent=True)
    def tearDown(self):self.a.close();self.tmp.cleanup()
    def test_role(self):
        self.assertTrue(self.m.search(self.r,'audit logs retention')['evidence'])
        with self.assertRaises(PermissionError):self.m.forget(self.r,'policy')
        with self.assertRaises(PermissionError):self.m.put(self.r,'x','test',consent=True)
    def test_tenant(self):
        self.assertEqual(self.m.search(self.other,'audit logs retention')['evidence'],[]);self.assertFalse(self.m.forget(self.other,'policy'))
    def test_revoke(self):
        self.assertTrue(self.a.revoke(self.w))
        with self.assertRaises(PermissionError):self.m.search(self.w,'audit logs')
    def test_expiry(self):
        self.now+=900
        with self.assertRaises(PermissionError):self.m.search(self.r,'audit logs')
    def test_no_plaintext(self):
        self.assertNotIn(self.w,str(self.a.db.execute('SELECT * FROM capabilities').fetchall()))
    def test_invalid(self):
        with self.assertRaises(PermissionError):self.m.search('x','audit logs')
    def test_scoped_citation(self):
        c=self.m.search(self.r,'audit logs retention')['evidence'][0];self.assertTrue(self.m.verify(self.r,c));self.assertFalse(self.m.verify(self.other,c))
