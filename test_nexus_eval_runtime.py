import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from nexus_eval_runtime import benchmark, choose

CASES=[{'id':'one','prompt':'synthetic arithmetic','expected':'42'},{'id':'two','prompt':'synthetic color','expected':'blue'}]
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if data['model']=='offline' or (data['model']=='partial' and 'color' in data['prompt']):
            self.send_error(503); return
        answer=('42' if 'arithmetic' in data['prompt'] else 'blue') if data['model']!='bad' else 'wrong'
        body={'done':True,'response':answer,'prompt_eval_count':5,'eval_count':1}
        if data['model']=='unknown': body.pop('eval_count')
        raw=json.dumps(body).encode(); self.send_response(200); self.end_headers(); self.wfile.write(raw)
    def log_message(self,*args): pass
class EvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=ThreadingHTTPServer(('127.0.0.1',0),Handler);cls.t=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.t.start()
    @classmethod
    def tearDownClass(cls): cls.s.shutdown();cls.s.server_close();cls.t.join()
    def run_models(self,models):return benchmark(models,CASES,port=self.s.server_port)
    def test_actual_transport_and_metrics(self):
        r=self.run_models(['good','bad']); self.assertEqual(r['models'][0]['mean_f1'],1);self.assertEqual(r['models'][0]['total_tokens'],12);self.assertEqual(r['models'][1]['mean_f1'],0);self.assertEqual(choose(r)['model'],'good')
    def test_failed_excluded(self):
        r=self.run_models(['offline']);self.assertEqual(r['models'][0]['completed'],0);self.assertIsNone(r['models'][0]['mean_f1']);self.assertEqual(choose(r)['status'],'no_eligible_model')
    def test_partial_excluded(self):
        r=self.run_models(['partial']);self.assertEqual(r['models'][0]['completed'],1);self.assertIsNone(r['models'][0]['mean_f1']);self.assertIsNone(choose(r)['model'])
    def test_missing_tokens_not_zero(self):self.assertIsNone(self.run_models(['unknown'])['models'][0]['total_tokens'])
    def test_invalid_cases(self):
        with self.assertRaises(ValueError):benchmark(['good'],[CASES[0],CASES[0]],port=self.s.server_port)
    def test_duplicate_models(self):
        with self.assertRaises(ValueError):self.run_models(['good','good'])
    def test_latency_gate(self):
        r=self.run_models(['good']);self.assertIsNone(choose(r,max_latency_ms=0.000001)['model'])
    def test_no_model_output_or_prompt_in_report(self):
        r=json.dumps(self.run_models(['good']));self.assertNotIn('synthetic arithmetic',r);self.assertNotIn('"42"',r)
if __name__=='__main__':unittest.main()
