"""Synthetic resume evidence review and local ATS review tracking."""
import argparse
import json
import re
import sqlite3
from pathlib import Path

SKILLS = {'java': ['java'], 'javascript': ['javascript', 'js'],
          'python': ['python'], 'aws': ['aws', 'amazon web services'],
          'react': ['react', 'react.js'], 'sql': ['sql'],
          'spring boot': ['spring boot'], 'c++': ['c++'], 'c#': ['c#'],
          'kubernetes': ['kubernetes', 'k8s']}
NEGATION = re.compile(r'\b(?:no|without|lack(?:s|ing)?|never used|not familiar with)\b', re.I)

CLAUSE = re.compile(r'[;!?\n]|(?<=\.)\s+|\b(?:but|however|yet|whereas)\b', re.I)

def requirements(job):
    result = {}
    for group in ('required', 'preferred'):
        skills = job.get(group, [])
        if not isinstance(skills, list):
            raise ValueError('Expected skill list')
        for skill in skills:
            if not isinstance(skill, str) or skill not in SKILLS or skill in result:
                raise ValueError('Unsupported or duplicate skill')
            result[skill] = group
    if 'required' not in result.values():
        raise ValueError('At least one required skill needed')
    return result


def inspect(job, candidate):
    ident = candidate['id']
    if not isinstance(ident, str) or not re.fullmatch(r'SYN-\d{3,8}', ident):
        raise ValueError('Synthetic ID required')
    lines = candidate['technical_evidence']
    if not isinstance(lines, list) or len(lines) > 100 or any(not isinstance(x, str) or len(x) > 500 for x in lines):
        raise ValueError('Expected bounded evidence lines')
    results = []
    for skill, group in requirements(job).items():
        pattern = re.compile(r'(?<![\w+#])(?:'+'|'.join(re.escape(x) for x in sorted(SKILLS[skill], key=len, reverse=True))+r')(?![\w+#])', re.I)
        hits = []
        for number, line in enumerate(lines, 1):
            flags = {bool(NEGATION.search(clause)) for clause in CLAUSE.split(line) if pattern.search(clause)}
            for flag in sorted(flags):
                hits.append({'line': number, 'excerpt': line, 'negation_indicator': flag})
        positive = any(not h['negation_indicator'] for h in hits)
        negative = any(h['negation_indicator'] for h in hits)
        state = ('mixed_context' if positive and negative else 'negation_context' if negative else 'mention' if positive else 'not_found')
        results.append({'skill': skill, 'group': group, 'state': state, 'evidence': hits})
    return {'id': ident, 'skills': results, 'status': 'human_review_required'}


class ReviewStore:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY, candidate TEXT NOT NULL, report TEXT NOT NULL, reviewed INTEGER NOT NULL DEFAULT 0, reviewer TEXT)')

    def close(self):
        self.db.close()

    def add(self, job, candidate):
        report = inspect(job, candidate)
        with self.db:
            cur = self.db.execute('INSERT INTO reviews(candidate,report) VALUES (?,?)', (report['id'], json.dumps(report, sort_keys=True)))
            return cur.lastrowid

    def mark_reviewed(self, ident, reviewer):
        if not isinstance(reviewer, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', reviewer):
            raise ValueError('Reviewer label required')
        with self.db:
            cur = self.db.execute('UPDATE reviews SET reviewed=1,reviewer=? WHERE id=? AND reviewed=0', (reviewer, ident))
            if cur.rowcount != 1:
                raise ValueError('Unknown or already reviewed record')

    def get(self, ident):
        row = self.db.execute('SELECT report,reviewed,reviewer FROM reviews WHERE id=?',(ident,)).fetchone()
        if row is None:
            raise ValueError('Unknown record')
        return {'report': json.loads(row[0]), 'reviewed': bool(row[1]), 'reviewer': row[2]}


def benchmark(cases):
    if not cases:
        raise ValueError('Empty benchmark')
    correct = total = 0
    for case in cases:
        actual = {x['skill']: x['state'] for x in inspect(case['job'], case['candidate'])['skills']}
        expected = case['expected']
        if set(actual) != set(expected):
            raise ValueError('Label mismatch')
        correct += sum(actual[k] == expected[k] for k in actual)
        total += len(actual)
    return {'cases':len(cases), 'labels':total, 'correct':correct, 'agreement':correct/total}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    for name in ('inspect','benchmark','add'):
        cmd = sub.add_parser(name); cmd.add_argument('input', type=Path)
        if name == 'add': cmd.add_argument('database')
    for name in ('get','review'):
        cmd = sub.add_parser(name); cmd.add_argument('database'); cmd.add_argument('id', type=int)
        if name == 'review': cmd.add_argument('reviewer')
    a = p.parse_args()
    if hasattr(a, 'input'):
        data = json.loads(a.input.read_text(encoding='utf-8'))
    if a.command == 'inspect': result = inspect(data['job'],data['candidate'])
    elif a.command == 'benchmark': result = benchmark(data)
    else:
        store = ReviewStore(a.database)
        try:
            if a.command == 'add': result = {'record':store.add(data['job'],data['candidate'])}
            else:
                if a.command == 'review': store.mark_reviewed(a.id,a.reviewer)
                result = store.get(a.id)
        finally: store.close()
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
