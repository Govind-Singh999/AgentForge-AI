"""Single-coordinator durable DAG runner for trusted, registered local tools."""
import json
import sqlite3
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Job:
    id: str
    tool: str
    agent: str
    deps: tuple[str, ...] = ()
    approval: bool = False
    retries: int = 0
    replay_safe: bool = False


class Engine:
    def __init__(self, path, jobs, tools, workers=4):
        self.jobs = {j.id: j for j in jobs}
        self.tools = dict(tools)
        if len(self.jobs) != len(jobs) or not jobs or not 1 <= workers <= 16:
            raise ValueError('Invalid workflow or worker count')
        self.workers = workers
        for j in jobs:
            if (not j.id or not j.agent or j.tool not in tools or
                any(d not in self.jobs for d in j.deps) or
                not 0 <= j.retries <= 3 or (j.retries and not j.replay_safe)):
                raise ValueError('Invalid job: ' + j.id)
        pending = set(self.jobs)
        while pending:
            ready = {i for i in pending if not pending.intersection(self.jobs[i].deps)}
            if not ready:
                raise ValueError('Cycle')
            pending -= ready
        plan = json.dumps([asdict(self.jobs[i]) for i in sorted(self.jobs)], sort_keys=True)
        self.db = sqlite3.connect(path, timeout=5, isolation_level=None)
        try:
            self.db.execute('PRAGMA journal_mode=WAL')
            self.db.execute('CREATE TABLE IF NOT EXISTS plan (id INTEGER PRIMARY KEY CHECK(id=1), spec TEXT)')
            self.db.execute('CREATE TABLE IF NOT EXISTS task (id TEXT PRIMARY KEY, state TEXT, attempts INTEGER, value TEXT, decision TEXT)')
            self.db.execute('CREATE TABLE IF NOT EXISTS audit (seq INTEGER PRIMARY KEY, task TEXT, event TEXT, detail TEXT)')
            with self.tx():
                old = self.db.execute('SELECT spec FROM plan WHERE id=1').fetchone()
                if old and old[0] != plan:
                    raise ValueError('Workflow differs from stored plan')
                if not old:
                    self.db.execute('INSERT INTO plan VALUES (1,?)', (plan,))
                    self.db.executemany("INSERT INTO task VALUES (?,'pending',0,NULL,NULL)", [(i,) for i in self.jobs])
        except BaseException:
            self.db.close()
            raise

    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def close(self):
        self.db.close()

    def event(self, i, event, detail=''):
        self.db.execute('INSERT INTO audit(task,event,detail) VALUES (?,?,?)', (i,event,detail))

    def snapshot(self):
        return {i: {'state':s,'attempts':a,'value':json.loads(v) if v is not None else None,'decision':d}
                for i,s,a,v,d in self.db.execute('SELECT * FROM task')}

    def decide(self, i, allow, actor):
        if not actor or not isinstance(allow,bool) or i not in self.jobs or not self.jobs[i].approval:
            raise ValueError('Invalid approval')
        with self.tx():
            row = self.snapshot()[i]
            if row['state'] != 'waiting' or row['decision'] is not None:
                raise ValueError('Task is not awaiting approval')
            self.db.execute('UPDATE task SET state=?,decision=? WHERE id=?', ('pending' if allow else 'denied','allow' if allow else 'deny',i))
            self.event(i,'approved' if allow else 'denied',actor)

    def recover(self):
        """Call only after confirming the previous coordinator and tools stopped."""
        with self.tx():
            for i,r in self.snapshot().items():
                if r['state'] == 'running':
                    j = self.jobs[i]
                    state = 'pending' if j.replay_safe and r['attempts'] <= j.retries else 'uncertain'
                    self.db.execute('UPDATE task SET state=? WHERE id=?',(state,i))
                    self.event(i,'recovered',state)

    def run(self):
        """Run ready jobs in bounded parallel waves. Stop at approval or terminal states."""
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            while True:
                batch = []
                with self.tx():
                    state = self.snapshot()
                    for i,j in self.jobs.items():
                        r = state[i]
                        if r['state'] not in ('pending','waiting'):
                            continue
                        deps = [state[d]['state'] for d in j.deps]
                        if any(s in ('failed','denied','blocked','uncertain') for s in deps):
                            self.db.execute("UPDATE task SET state='blocked' WHERE id=?",(i,))
                            self.event(i,'blocked')
                            continue
                        if any(s != 'ok' for s in deps):
                            continue
                        if j.approval and r['decision'] != 'allow':
                            if r['state'] != 'waiting':
                                self.db.execute("UPDATE task SET state='waiting' WHERE id=?",(i,))
                                self.event(i,'waiting')
                            continue
                        if len(batch) < self.workers and r['state'] == 'pending':
                            self.db.execute("UPDATE task SET state='running',attempts=attempts+1 WHERE id=?",(i,))
                            self.event(i,'started')
                            batch.append((i,j,{d:state[d]['value'] for d in j.deps},r['attempts']+1))
                    changed = self.snapshot() != state
                if not batch:
                    if changed:
                        continue
                    return self.snapshot()
                futures = [(i,j,a,pool.submit(self.tools[j.tool],ctx)) for i,j,ctx,a in batch]
                for i,j,a,future in futures:
                    try:
                        value = json.dumps(future.result(),allow_nan=False)
                        status, detail = 'ok',''
                    except Exception as exc:
                        value = None
                        status = ('pending' if j.replay_safe and a <= j.retries else
                                  'failed' if j.replay_safe else 'uncertain')
                        detail = type(exc).__name__
                    with self.tx():
                        self.db.execute('UPDATE task SET state=?,value=? WHERE id=?',(status,value,i))
                        self.event(i,status,detail)
