"""Local Boolean sourcing planner with explicit query review; no network access."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def term(value):
    if not isinstance(value, str) or not re.fullmatch(r'[\w .+#&/-]{1,100}', value) or not value.strip():
        raise ValueError('Invalid search term')
    return ' '.join(value.split())


def group(values):
    if not isinstance(values, list) or not 1 <= len(values) <= 40:
        raise ValueError('Expected 1..40 terms')
    unique = {}
    for value in values:
        t = term(value)
        unique.setdefault(t.casefold(), t)
    return '(' + ' OR '.join('"' + t + '"' for t in unique.values()) + ')'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def build(request, taxonomy):
    if set(request) != {'titles', 'skills', 'domain', 'location'}:
        raise ValueError('Unexpected request fields')
    if not isinstance(request['skills'], list) or not 1 <= len(request['skills']) <= 15:
        raise ValueError('Expected 1..15 mandatory skill groups')
    domain = term(request['domain'])
    entry = taxonomy['domains'].get(domain)
    if entry is None:
        raise ValueError('Unknown domain')
    skills = []
    seen = set()
    for name in request['skills']:
        name = term(name)
        if name in seen or name not in taxonomy['skills']:
            raise ValueError('Unknown or repeated skill')
        seen.add(name)
        skills.append(group([name] + taxonomy['skills'][name]))
    base = [group(request['titles']), *skills]
    if request['location']:
        base.append(group(request['location']))
    elif request['location'] != []:
        raise ValueError('Location must be a list')
    keywords = group(entry['keywords'])
    peers = group(entry['peer_companies'])
    queries = {name: ' AND '.join(base + extra) for name, extra in (
        ('broad', []), ('domain', [keywords]), ('peer', [peers]), ('combined', [keywords, peers]))}
    if any(len(q) > 4000 for q in queries.values()):
        raise ValueError('Query exceeds 4000 characters')
    return {'domain': domain, 'queries': queries, 'taxonomy_version': term(taxonomy['version']),
            'peer_note': 'Operator-supplied peer list; competitor relationships not verified.',
            'status': 'human_review_required'}


def fingerprint(plan):
    return hashlib.sha256(canonical(plan).encode()).hexdigest()


def approve(plan, expected, reviewer):
    if not isinstance(reviewer, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', reviewer):
        raise ValueError('Reviewer label required')
    if fingerprint(plan) != expected:
        raise ValueError('Plan changed; review again')
    if plan.get('status') != 'human_review_required':
        raise ValueError('Unexpected plan status')
    return {'plan': plan, 'sha256': expected, 'reviewer': reviewer,
            'status': 'approved_for_manual_use_only'}


def load(path):
    with Path(path).open('rb') as f:
        data = f.read(100001)
    if len(data) > 100000:
        raise ValueError('Input too large')
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request'); parser.add_argument('taxonomy')
    parser.add_argument('--approve-hash'); parser.add_argument('--reviewer')
    args = parser.parse_args()
    plan = build(load(args.request), load(args.taxonomy))
    result = {'plan': plan, 'sha256': fingerprint(plan)}
    if args.approve_hash is not None:
        result = approve(plan, args.approve_hash, args.reviewer)
    elif args.reviewer is not None:
        parser.error('Reviewer requires approval hash')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
