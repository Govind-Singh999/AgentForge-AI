"""Local business pipeline and follow-up tracking; no external actions."""
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

STAGES = ('new', 'qualified', 'proposal', 'negotiation', 'won', 'lost')
NEXT = {s: (STAGES[i+1], 'lost') for i, s in enumerate(STAGES[:4])}


def clean(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ValueError('Expected bounded nonempty text')
    return ' '.join(value.split())


def utc(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError('Explicit UTC offset required')
    return dt.astimezone(timezone.utc).isoformat(timespec='seconds')


class CRM:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, name TEXT NOT NULL, identity TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS opportunities(id INTEGER PRIMARY KEY, lead INTEGER NOT NULL REFERENCES leads(id), title TEXT NOT NULL, identity TEXT NOT NULL, cents INTEGER NOT NULL, stage TEXT NOT NULL DEFAULT 'new', UNIQUE(lead,identity));
        CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, opportunity INTEGER NOT NULL REFERENCES opportunities(id), previous TEXT NOT NULL, target TEXT NOT NULL, decision TEXT NOT NULL DEFAULT 'pending', reviewer TEXT);
        CREATE UNIQUE INDEX IF NOT EXISTS pending_review ON reviews(opportunity) WHERE decision='pending';
        CREATE TABLE IF NOT EXISTS followups(id INTEGER PRIMARY KEY, opportunity INTEGER NOT NULL REFERENCES opportunities(id), due TEXT NOT NULL, task TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, UNIQUE(opportunity,due,task));
        ''')

    def close(self): self.db.close()

    def lead(self, name):
        name = clean(name); key = name.casefold()
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO leads(name,identity) VALUES(?,?)', (name,key))
            return self.db.execute('SELECT id FROM leads WHERE identity=?',(key,)).fetchone()[0]

    def opportunity(self, lead, title, cents):
        title = clean(title); key = title.casefold()
        if type(cents) is not int or not 0 <= cents <= 10**12:
            raise ValueError('Expected nonnegative integer USD cents')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO opportunities(lead,title,identity,cents) VALUES(?,?,?,?)',(lead,title,key,cents))
            row = self.db.execute('SELECT id,cents FROM opportunities WHERE lead=? AND identity=?',(lead,key)).fetchone()
            if row['cents'] != cents: raise ValueError('Conflicting duplicate opportunity')
            return row['id']

    def propose(self, ident, target):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            row = self.db.execute('SELECT stage FROM opportunities WHERE id=?',(ident,)).fetchone()
            if row is None or target not in NEXT.get(row['stage'],()):
                raise ValueError('Invalid stage transition')
            try:
                cur = self.db.execute('INSERT INTO reviews(opportunity,previous,target) VALUES(?,?,?)',(ident,row['stage'],target))
            except sqlite3.IntegrityError:
                raise ValueError('Pending review already exists') from None
            return cur.lastrowid

    def decide(self, review, reviewer, allow):
        reviewer = clean(reviewer)
        if type(allow) is not bool: raise ValueError('Explicit decision required')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            row = self.db.execute('SELECT * FROM reviews WHERE id=? AND decision=?',(review,'pending')).fetchone()
            if row is None: raise ValueError('No pending review')
            if allow:
                cur = self.db.execute('UPDATE opportunities SET stage=? WHERE id=? AND stage=?',(row['target'],row['opportunity'],row['previous']))
                if cur.rowcount != 1: raise ValueError('Stale review')
            self.db.execute('UPDATE reviews SET decision=?,reviewer=? WHERE id=?',('approved' if allow else 'denied',reviewer,review))

    def followup(self, opportunity, due, task):
        due,task = utc(due),clean(task)
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO followups(opportunity,due,task) VALUES(?,?,?)',(opportunity,due,task))
            return self.db.execute('SELECT id FROM followups WHERE opportunity=? AND due=? AND task=?',(opportunity,due,task)).fetchone()[0]

    def due(self, now):
        return [dict(r) for r in self.db.execute('SELECT id,opportunity,due,task FROM followups WHERE done=0 AND due<=? ORDER BY due,id',(utc(now),))]

    def complete(self, ident):
        with self.db:
            cur = self.db.execute('UPDATE followups SET done=1 WHERE id=? AND done=0',(ident,))
            return cur.rowcount == 1

    def pipeline(self):
        result = {s:{'count':0,'usd_cents':0} for s in STAGES}
        for r in self.db.execute('SELECT stage,COUNT(*) AS n,SUM(cents) AS total FROM opportunities GROUP BY stage'):
            result[r['stage']] = {'count':r['n'],'usd_cents':r['total']}
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--db',default='crm.db')
    sub = p.add_subparsers(dest='command',required=True)
    for name,fields in [('lead',[('name',str)]),('opportunity',[('lead',int),('title',str),('cents',int)]),('propose',[('opportunity',int),('target',str)]),('approve',[('review',int),('reviewer',str)]),('deny',[('review',int),('reviewer',str)]),('followup',[('opportunity',int),('due',str),('task',str)]),('due',[('now',str)]),('complete',[('id',int)]),('pipeline',[])]:
        s = sub.add_parser(name)
        for field,kind in fields: s.add_argument(field,type=kind)
    a = vars(p.parse_args()); db = CRM(a.pop('db')); command = a.pop('command')
    try:
        if command in ('approve','deny'): result = db.decide(**a,allow=command=='approve')
        elif command == 'propose': result = db.propose(a['opportunity'],a['target'])
        elif command == 'complete': result = db.complete(a['id'])
        else: result = getattr(db,command)(**a)
        print(json.dumps({'result':result},indent=2))
    finally: db.close()


if __name__ == '__main__': main()
