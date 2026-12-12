import tempfile
import threading
import unittest
from pathlib import Path
from nexus_api import serve
from nexus_memory import Scope
from nexus_plan_api import PlanAPI, ReviewAccess
from nexus_sdk import Client

NODES = [{'id':'a','op':'constant','value':6},{'id':'b','op':'constant','value':7},{'id':'c','op':'multiply','deps':['a','b']},{'id':'d','op':'mcp_add','deps':['c','a']}]

class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name)
        a=ReviewAccess(self.p/'access.db')
        self.tokens={name:a.issue(Scope(tenant,owner),role) for name,tenant,owner,role in [('writer','alpha','alice','writer'),('reader','alpha','alice','reader'),('reviewer','alpha','bob','reviewer'),('self','alpha','alice','reviewer'),('other','alpha','carol','reviewer'),('foreign','beta','bob','reviewer')]}
        a.close(); self.start_server()
    def start_server(self):
        ready=threading.Event()
        def run():
            api=PlanAPI(self.p/'access.db',self.p/'memory.db',self.p/'audit.db',self.p/'plans',b'k'*32);self.server=serve(api);ready.set()
            try:self.server.serve_forever(poll_interval=.02)
            finally:self.server.server_close();api.close()
        self.thread=threading.Thread(target=run);self.thread.start();self.assertTrue(ready.wait(5))
    def stop_server(self):self.server.shutdown();self.thread.join(5)
    def tearDown(self):self.stop_server();self.tmp.cleanup()
    def client(self,name):return Client(self.server.server_port,self.tokens[name])
    def start(self,**kw):return self.client('writer').call('plan/start',**({'id':'demo','reviewer':'bob','nodes':NODES}|kw))
    def status(self,name='writer'):return self.client(name).call('plan/status',id='demo',owner='alice')
    def decide(self,name='reviewer',allow=True):return self.client(name).call('plan/decide',id='demo',owner='alice',allow=allow)
    def test_dag_and_approval(self):
        r=self.start();self.assertEqual(r['states']['release'],'waiting');self.assertIsNone(r['result']);self.assertEqual(self.status('reviewer')['nodes'],NODES);self.assertEqual(self.decide()['result'],48)
    def test_self_approval_denied(self):
        self.start()
        for name in ('writer','self','reader'):
            with self.assertRaisesRegex(RuntimeError,'403'):self.decide(name)
        self.assertIsNone(self.status()['result'])
    def test_wrong_reviewer(self):
        self.start()
        with self.assertRaisesRegex(RuntimeError,'403'):self.decide('other')
    def test_cross_tenant(self):
        self.start()
        with self.assertRaisesRegex(RuntimeError,'404'):self.status('foreign')
    def test_reader_no_start(self):
        with self.assertRaisesRegex(RuntimeError,'403'):self.client('reader').call('plan/start',id='demo',reviewer='bob',nodes=NODES)
    def test_reviewer_no_general_access(self):
        with self.assertRaisesRegex(RuntimeError,'403'):self.client('reviewer').call('memory/search',question='audit')
    def test_self_assignment(self):
        with self.assertRaisesRegex(RuntimeError,'403'):self.start(reviewer='alice')
    def test_restart(self):
        self.start();self.stop_server();self.start_server();self.assertEqual(self.decide()['result'],48)
    def test_deny(self):
        self.start();r=self.decide(allow=False);self.assertEqual(r['states']['release'],'denied');self.assertIsNone(r['result'])
    def test_idempotence_and_change(self):
        self.start();self.decide();self.assertEqual(self.start()['result'],48)
        with self.assertRaisesRegex(RuntimeError,'400'):self.start(nodes=NODES[:1])
    def test_bad_plan(self):
        for nodes in ([{'id':'x','op':'shell','value':1}],[{'id':'x','op':'add','deps':['x','x']}],NODES*3):
            with self.assertRaisesRegex(RuntimeError,'400'):self.start(nodes=nodes)
    def test_overflow(self):
        r=self.start(nodes=[{'id':'a','op':'constant','value':10**9},{'id':'b','op':'multiply','deps':['a','a']}]);self.assertEqual(r['states']['b'],'failed');self.assertEqual(r['states']['release'],'blocked');self.assertIsNone(r['result'])
    def test_legacy_route_disabled(self):
        with self.assertRaisesRegex(RuntimeError,'404'):self.client('writer').call('workflow/start',id='demo',a=1,b=2)
    def test_revoke_reviewer(self):
        self.start();a=ReviewAccess(self.p/'access.db');a.revoke(self.tokens['reviewer']);a.close()
        with self.assertRaisesRegex(RuntimeError,'403'):self.decide()
