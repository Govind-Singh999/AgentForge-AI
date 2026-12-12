import contextlib
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path
from durable import Engine, Job
from nexus_runtime import mcp_add, local_generate, workflow, evaluate_risk, risk_model

class RuntimeTests(unittest.TestCase):
    def test_mcp_actual_process(self): self.assertEqual(mcp_add(8,9)['result'],17)
    def test_mcp_negative(self): self.assertEqual(mcp_add(-8,9)['result'],1)
    def test_mcp_denied(self):
        with self.assertRaises(PermissionError): mcp_add(1,2,tool='shell')
    def test_mcp_input(self):
        with self.assertRaises(ValueError): mcp_add(True,2)
    def test_mcp_limit(self):
        with self.assertRaises(ValueError): mcp_add(10**10,2)
    def test_approval_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.db'
            first=workflow(path); self.assertEqual(first['state']['review']['state'],'waiting')
            final=workflow(path,True); self.assertEqual(final['state']['review']['state'],'ok'); self.assertTrue(final['state']['review']['value']['verified'])
            self.assertEqual(final['state']['calculate']['attempts'],1); self.assertEqual(final,workflow(path))
    def test_denial(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'deny.db';self.assertEqual(workflow(p,False)['state']['review']['state'],'denied')
    def test_retry_actual(self):
        with tempfile.TemporaryDirectory() as d:
            calls=[]
            def flaky(_):
                calls.append(1)
                if len(calls)==1: raise RuntimeError('first attempt')
                return 42
            e=Engine(Path(d)/'r.db',[Job('a','flaky','agent',retries=1,replay_safe=True)],{'flaky':flaky})
            try: self.assertEqual(e.run()['a']['attempts'],2); self.assertEqual(e.snapshot()['a']['value'],42)
            finally:e.close()
    def test_recover_uncertain(self):
        with tempfile.TemporaryDirectory() as d:
            e=Engine(Path(d)/'r.db',[Job('a','x','agent')],{'x':lambda _:1})
            try:
                e.db.execute("UPDATE task SET state='running',attempts=1 WHERE id='a'");e.recover();self.assertEqual(e.run()['a']['state'],'uncertain')
            finally:e.close()
    def test_risk_fit(self):
        predict=risk_model([('normal benign',0),('secret attack',1)]); self.assertEqual(predict('secret'),1);self.assertEqual(predict('normal'),0)
    def test_risk_missing_class(self):
        with self.assertRaises(ValueError):risk_model([('normal',0)])
    def test_heldout_report(self):
        r=evaluate_risk();self.assertEqual(r['heldout_cases'],6);self.assertEqual(r['correct'],sum(c['actual']==c['expected'] for c in r['cases']))
    @contextlib.contextmanager
    def endpoint(self, status=200, payload=None):
        requests=[]
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                requests.append((self.path,json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                self.send_response(status);self.end_headers();self.wfile.write(json.dumps(payload if payload is not None else {'done':True,'response':'fixture only','eval_count':2}).encode())
            def log_message(self,*args):pass
        server=http.server.HTTPServer(('127.0.0.1',0),Handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try:yield server.server_port,requests
        finally:server.shutdown();server.server_close();t.join()
    def test_model_transport_fixture(self):
        with self.endpoint() as (port,requests):
            r=local_generate('demo','synthetic prompt',port=port);self.assertEqual(r['response'],'fixture only');self.assertEqual(requests[0],('/api/generate',{'model':'demo','prompt':'synthetic prompt','stream':False}));self.assertGreaterEqual(r['latency_ms'],0)
    def test_model_http_error(self):
        with self.endpoint(503) as (port,_):
            with self.assertRaises(RuntimeError):local_generate('demo','test',port=port)
    def test_model_bad_response(self):
        with self.endpoint(payload={'done':False}) as (port,_):
            with self.assertRaises(ValueError):local_generate('demo','test',port=port)
    def test_model_redirect_denied(self):
        with self.endpoint(302) as (port,requests):
            with self.assertRaises(RuntimeError):local_generate('demo','test',port=port)
            self.assertEqual(len(requests),1)
    def test_model_oversize(self):
        with self.endpoint(payload={'done':True,'response':'x'*70000}) as (port,_):
            with self.assertRaises(ValueError):local_generate('demo','test',port=port)
    def test_model_prompt_limit(self):
        with self.assertRaises(ValueError):local_generate('demo','x'*17000)

if __name__=='__main__': unittest.main()
