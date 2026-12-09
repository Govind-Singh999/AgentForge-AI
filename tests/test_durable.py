import tempfile
import unittest
from pathlib import Path
from threading import Barrier
from durable import Engine, Job


class DurableTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'state.db'
        self.engines = []

    def tearDown(self):
        for e in self.engines:
            e.close()
        self.tmp.cleanup()

    def engine(self, jobs, tools, workers=4):
        e = Engine(self.path,jobs,tools,workers)
        self.engines.append(e)
        return e

    def test_resume_and_approval(self):
        calls = []
        jobs = [Job('a','x','research'),Job('b','y','review',('a',),approval=True)]
        tools = {'x':lambda _:calls.append(1) or 7,'y':lambda c:c['a']+1}
        e = self.engine(jobs,tools)
        self.assertEqual(e.run()['b']['state'],'waiting')
        e = self.engine(jobs,tools)
        e.decide('b',True,'operator')
        self.assertEqual(e.run()['b']['value'],8)
        self.assertEqual(calls,[1])
        with self.assertRaises(ValueError): e.decide('b',True,'operator')

    def test_denial_blocks_chain(self):
        jobs = [Job('a','x','a',approval=True),Job('b','x','b',('a',)),Job('c','x','c',('b',))]
        e = self.engine(jobs,{'x':lambda _:self.fail('blocked tool called')})
        e.run(); e.decide('a',False,'operator')
        self.assertEqual(e.run()['c']['state'],'blocked')

    def test_retry(self):
        calls=[]
        def flaky(_):
            calls.append(1)
            if len(calls)==1: raise RuntimeError('secret')
            return 9
        e=self.engine([Job('a','x','a',retries=1,replay_safe=True)],{'x':flaky})
        self.assertEqual(e.run()['a']['attempts'],2)
        self.assertEqual(e.snapshot()['a']['value'],9)
        self.assertNotIn('secret',str(e.db.execute('SELECT * FROM audit').fetchall()))

    def test_parallel(self):
        gate=Barrier(2,timeout=3)
        def tool(_): gate.wait(); return 1
        e=self.engine([Job('a','x','a'),Job('b','x','b')],{'x':tool},2)
        self.assertEqual([r['state'] for r in e.run().values()],['ok','ok'])

    def test_recover(self):
        jobs=[Job('a','x','a',retries=1,replay_safe=True),Job('b','x','b'),Job('c','x','c',('b',))]
        e=self.engine(jobs,{'x':lambda _:1})
        e.db.execute("UPDATE task SET state='running',attempts=1 WHERE id IN ('a','b')")
        e=self.engine(jobs,{'x':lambda _:1}); e.recover(); r=e.run()
        self.assertEqual((r['a']['state'],r['a']['attempts'],r['b']['state'],r['c']['state']),('ok',2,'uncertain','blocked'))

    def test_non_replay_failure(self):
        def bad(_): raise RuntimeError()
        e=self.engine([Job('a','x','a')],{'x':bad})
        self.assertEqual(e.run()['a']['state'],'uncertain')

    def test_invalid_workflows(self):
        for jobs in ([Job('a','x','a',('a',))],[Job('a','x','a',retries=1)],[Job('a','bad','a')]):
            with self.assertRaises(ValueError): self.engine(jobs,{'x':lambda _:0})

    def test_plan_mismatch(self):
        self.engine([Job('a','x','a')],{'x':lambda _:0})
        with self.assertRaises(ValueError): self.engine([Job('b','x','b')],{'x':lambda _:0})

    def test_approval_before_ready_rejected(self):
        e=self.engine([Job('a','x','a',approval=True)],{'x':lambda _:0})
        with self.assertRaises(ValueError): e.decide('a',True,'operator')
