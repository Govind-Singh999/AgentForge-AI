"""Durable local workflow runner for synthetic business records."""
import argparse
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def validate(spec):
    if not isinstance(spec, dict) or set(spec) != {'key', 'due', 'approval', 'attempts', 'retry_delay', 'data', 'steps'}:
        raise ValueError('Invalid workflow fields')
    if not isinstance(spec['key'], str) or not 1 <= len(spec['key']) <= 100:
        raise ValueError('Invalid idempotency key')
    for field, lo, hi in [('due', 0, 4102444800), ('attempts', 1, 5), ('retry_delay', 1, 86400)]:
        if type(spec[field]) is not int or not lo <= spec[field] <= hi:
            raise ValueError('Invalid ' + field)
    if type(spec['approval']) is not bool or not isinstance(spec['data'], dict):
        raise ValueError('Invalid approval or data')
    steps = spec['steps']
    if not isinstance(steps, list) or not 1 <= len(steps) <= 20:
        raise ValueError('Invalid steps')
    for step in steps:
        if not isinstance(step, dict) or set(step) != {'action', 'field'} or step['action'] not in ('trim', 'uppercase', 'require', 'fail_once') or not isinstance(step['field'], str):
            raise ValueError('Unknown step')
    if len(canonical(spec)) > 32000:
        raise ValueError('Workflow too large')


class Runner:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute('CREATE TABLE IF NOT EXISTS jobs (key TEXT PRIMARY KEY, spec TEXT NOT NULL, state TEXT NOT NULL, due INTEGER NOT NULL, tries INTEGER NOT NULL DEFAULT 0, reviewer TEXT, result TEXT, error TEXT)')

    def close(self): self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def submit(self, spec):
        validate(spec)
        encoded = canonical(spec)
        with self.transaction():
            old = self.db.execute('SELECT spec FROM jobs WHERE key=?', (spec['key'],)).fetchone()
            if old:
                if old['spec'] != encoded: raise ValueError('Conflicting duplicate key')
                return False
            self.db.execute('INSERT INTO jobs(key,spec,state,due) VALUES(?,?,?,?)', (spec['key'], encoded, 'waiting_approval' if spec['approval'] else 'queued', spec['due']))
        return True

    def decide(self, key, reviewer, allow):
        if type(allow) is not bool or not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 100:
            raise ValueError('Reviewer label and decision required')
        with self.transaction():
            cur = self.db.execute('UPDATE jobs SET state=?,reviewer=? WHERE key=? AND state=?', ('queued' if allow else 'denied', reviewer, key, 'waiting_approval'))
            if cur.rowcount != 1: raise ValueError('No pending approval')

    def get(self, key):
        row = self.db.execute('SELECT * FROM jobs WHERE key=?', (key,)).fetchone()
        if row is None: raise ValueError('Unknown key')
        out = dict(row)
        for field in ('spec', 'result'):
            if out[field] is not None: out[field] = json.loads(out[field])
        return out

    def tick(self, now=None):
        now = int(time.time()) if now is None else now
        if type(now) is not int or not 0 <= now <= 4102444800: raise ValueError('Invalid clock')
        with self.transaction():
            row = self.db.execute("SELECT * FROM jobs WHERE state='queued' AND due<=? ORDER BY due,key LIMIT 1", (now,)).fetchone()
            if row is None: return None
            spec = json.loads(row['spec']); attempt = row['tries'] + 1
            data = dict(spec['data'])
            try:
                for step in spec['steps']:
                    action, field = step['action'], step['field']
                    if action == 'fail_once':
                        if attempt == 1: raise ValueError('Synthetic transient failure')
                    elif action == 'require':
                        if not isinstance(data.get(field), str) or not data[field].strip(): raise ValueError('Missing required text')
                    else:
                        if not isinstance(data.get(field), str): raise ValueError('Expected text field')
                        data[field] = data[field].strip() if action == 'trim' else data[field].upper()
            except ValueError as exc:
                state = 'queued' if attempt < spec['attempts'] else 'failed'
                self.db.execute('UPDATE jobs SET state=?,tries=?,due=?,error=? WHERE key=?', (state, attempt, now + spec['retry_delay'], str(exc), row['key']))
            else:
                self.db.execute("UPDATE jobs SET state='completed',tries=?,result=?,error=NULL WHERE key=?", (attempt, canonical(data), row['key']))
            return self.get(row['key'])


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--db', default='workflow.db')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('submit').add_argument('spec', type=Path)
    for name in ('approve', 'deny', 'get'):
        s = sub.add_parser(name); s.add_argument('key')
        if name != 'get': s.add_argument('reviewer')
    sub.add_parser('tick')
    watch = sub.add_parser('watch'); watch.add_argument('--interval', type=float, default=1.0)
    a = p.parse_args(); r = Runner(a.db)
    try:
        if a.command == 'submit': result = {'inserted': r.submit(json.loads(a.spec.read_text(encoding='utf-8')))}
        elif a.command in ('approve', 'deny'):
            r.decide(a.key, a.reviewer, a.command == 'approve'); result = r.get(a.key)
        elif a.command == 'get': result = r.get(a.key)
        elif a.command == 'tick': result = r.tick()
        else:
            if not 0.1 <= a.interval <= 3600: p.error('Interval must be 0.1..3600 seconds')
            while True:
                result = r.tick()
                if result: print(json.dumps(result), flush=True)
                time.sleep(a.interval)
        print(json.dumps(result, indent=2))
    except KeyboardInterrupt: pass
    finally: r.close()


if __name__ == '__main__': main()
