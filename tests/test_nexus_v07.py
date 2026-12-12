import tempfile
import threading
import unittest
from pathlib import Path
from nexus_access import Access
from nexus_api import serve
from nexus_integrity import AuditChain
from nexus_memory import Scope
from nexus_sdk import Client
from nexus_workflow_api import WorkflowAPI


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'audit.db';self.chain=AuditChain(self.path,b'x'*32)
    def tearDown(self):self.chain.close();self.tmp.cleanup()
    def test_chain(self):
        self.chain.append({'event':'one'});tip=self.chain.append({'event':'two'});self.assertEqual(self.chain.verify(tip),tip)
    def test_tampering(self):
        self.chain.append({'event':'one'});self.chain.db.execute("UPDATE chain SET event='{}'");self.chain.db.commit()
        with self.assertRaises(ValueError):self.chain.verify()
    def test_tail_deletion_with_external_anchor(self):
        self.chain.append({'event':'one'});tip=self.chain.append({'event':'two'});self.chain.db.execute('DELETE FROM chain WHERE seq=2');self.chain.db.commit()
        with self.assertRaises(ValueError):self.chain.verify(tip)
    def test_wrong_key(self):
        self.chain.append({'event':'one'});other=AuditChain(self.path,b'y'*32)
        try:
            with self.assertRaises(ValueError):other.verify()
        finally:other.close()
    def test_gap(self):
        self.chain.append({'event':'one'});self.chain.append({'event':'two'});self.chain.db.execute('DELETE FROM chain WHERE seq=1');self.chain.db.commit()
        with self.assertRaises(ValueError):self.chain.append({'event':'three'})


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name);self.key=b'z'*32
        a=Access(self.p/'access.db');self.w=a.issue(Scope('alpha','alice'),'writer');self.r=a.issue(Scope('alpha','alice'),'reader');self.o=a.issue(Scope('beta','alice'),'writer');a.close();self.start_server()
    def start_server(self):
        ready=threading.Event()
        def worker():
            api=WorkflowAPI(self.p/'access.db',self.p/'memory.db',self.p/'audit.db',self.p/'workflows',self.key);self.server=serve(api);ready.set()
            try:self.server.serve_forever(poll_interval=.02)
            finally:self.server.server_close();api.close()
        self.thread=threading.Thread(target=worker);self.thread.start();self.assertTrue(ready.wait(5));self.c=Client(self.server.server_port,self.w)
    def stop_server(self):self.server.shutdown();self.thread.join(5)
    def tearDown(self):self.stop_server();self.tmp.cleanup()
    def start(self):return self.c.call('workflow/start',id='demo',a=20,b=22)
    def test_approval(self):
        r=self.start();self.assertEqual(r['states']['release'],'waiting');self.assertIsNone(r['result']);r=self.c.call('workflow/decide',id='demo',allow=True);self.assertEqual(r['result'],42)
    def test_restart(self):
        self.start();self.stop_server();self.start_server();self.assertEqual(self.c.call('workflow/decide',id='demo',allow=True)['result'],42)
    def test_deny(self):
        self.start();r=self.c.call('workflow/decide',id='demo',allow=False);self.assertEqual(r['states']['release'],'denied');self.assertIsNone(r['result'])
    def test_scope(self):
        self.start();other=Client(self.server.server_port,self.o)
        with self.assertRaisesRegex(RuntimeError,'404'):other.call('workflow/status',id='demo')
    def test_reader(self):
        self.start();reader=Client(self.server.server_port,self.r);self.assertIsNone(reader.call('workflow/status',id='demo')['result'])
        with self.assertRaisesRegex(RuntimeError,'403'):reader.call('workflow/decide',id='demo',allow=True)
    def test_changed_inputs(self):
        self.start()
        with self.assertRaisesRegex(RuntimeError,'400'):self.c.call('workflow/start',id='demo',a=1,b=2)
    def test_idempotent(self):
        self.start();self.c.call('workflow/decide',id='demo',allow=True);self.assertEqual(self.start()['result'],42)
    def test_denied_audit_no_token(self):
        self.start();reader=Client(self.server.server_port,self.r)
        with self.assertRaisesRegex(RuntimeError,'403'):reader.call('workflow/decide',id='demo',allow=True)
        a=AuditChain(self.p/'audit.db',self.key)
        try:
            self.assertEqual(a.verify()['seq'],2);events=str(a.db.execute('SELECT event FROM chain').fetchall());self.assertIn('denied',events);self.assertNotIn(self.r,events)
        finally:a.close()
    def test_existing_api(self):self.assertEqual(self.c.call('evaluation/score',cases=[{'id':'x','actual':'yes','expected':'yes'}])['mean_f1'],1)
