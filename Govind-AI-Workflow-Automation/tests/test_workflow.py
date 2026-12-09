import copy
import json
import tempfile
import threading
import unittest
from pathlib import Path
from workflow import Runner, validate


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.path = Path(self.tmp.name)/'state.db'
        self.r = Runner(self.path)
        self.s = json.loads(Path('examples/intake.json').read_text())

    def tearDown(self): self.r.close(); self.tmp.cleanup()

    def test_approval(self):
        self.r.submit(self.s); self.assertIsNone(self.r.tick(10))
        self.r.decide(self.s['key'], 'operator', True)
        self.assertEqual(self.r.tick(10)['tries'], 1)

    def test_denial(self):
        self.r.submit(self.s); self.r.decide(self.s['key'], 'operator', False)
        self.assertIsNone(self.r.tick(10)); self.assertEqual(self.r.get(self.s['key'])['state'], 'denied')

    def test_no_reapproval(self):
        self.r.submit(self.s); self.r.decide(self.s['key'], 'operator', True)
        with self.assertRaises(ValueError): self.r.decide(self.s['key'], 'other', False)

    def test_duplicate(self):
        self.assertTrue(self.r.submit(self.s)); self.assertFalse(self.r.submit(self.s))

    def test_conflict(self):
        self.r.submit(self.s); s = copy.deepcopy(self.s); s['data']['title'] = 'changed'
        with self.assertRaises(ValueError): self.r.submit(s)

    def test_scheduling(self):
        self.s.update(due=20, approval=False); self.r.submit(self.s)
        self.assertIsNone(self.r.tick(19)); self.assertIsNotNone(self.r.tick(20))

    def test_retry_delay(self):
        self.s['approval'] = False; self.r.submit(self.s)
        first = self.r.tick(10); self.assertEqual(first['state'], 'queued'); self.assertIsNone(first['result'])
        self.assertIsNone(self.r.tick(10)); self.assertEqual(self.r.tick(11)['result']['title'], 'JAVA DEVELOPER')
        self.assertIsNone(self.r.tick(12))

    def test_exhausted(self):
        self.s.update(approval=False, attempts=1); self.r.submit(self.s)
        self.assertEqual(self.r.tick(10)['state'], 'failed'); self.assertIsNone(self.r.tick(20))

    def test_reopen(self):
        self.s['approval'] = False; self.r.submit(self.s); self.r.tick(10)
        self.r.close(); self.r = Runner(self.path)
        self.assertEqual(self.r.tick(11)['state'], 'completed')

    def test_unknown_action(self):
        self.s['steps'][0]['action'] = 'shell'
        with self.assertRaises(ValueError): validate(self.s)

    def test_validation(self):
        self.s['attempts'] = True
        with self.assertRaises(ValueError): validate(self.s)

    def test_required(self):
        self.s.update(approval=False, attempts=1); self.s['data']['location'] = ''
        self.r.submit(self.s); self.assertEqual(self.r.tick(10)['error'], 'Missing required text')

    def test_concurrent_workers(self):
        self.s.update(approval=False); self.s['steps'].pop(); self.r.submit(self.s)
        results = []; errors = []
        def worker():
            try:
                r = Runner(self.path)
                try: results.append(r.tick(10))
                finally: r.close()
            except Exception as e: errors.append(e)
        threads = [threading.Thread(target=worker) for _ in range(2)]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertFalse(errors); self.assertEqual(sum(x is not None for x in results), 1)
        self.assertEqual(self.r.get(self.s['key'])['tries'], 1)

    def test_rollback(self):
        with self.assertRaises(RuntimeError):
            with self.r.transaction():
                self.r.db.execute("INSERT INTO jobs(key,spec,state,due) VALUES('crash','{}','queued',0)")
                raise RuntimeError('simulated failure')
        with self.assertRaises(ValueError): self.r.get('crash')
