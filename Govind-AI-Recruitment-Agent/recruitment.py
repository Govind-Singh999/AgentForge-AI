"""Offline recruitment evidence assistant; synthetic examples, human review only."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

ALIASES = {
    'python': ('python',), 'java': ('java',), 'javascript': ('javascript', 'js'),
    'react': ('react', 'react.js', 'reactjs'), 'sql': ('sql',),
    'aws': ('aws', 'amazon web services'), 'gcp': ('gcp', 'google cloud platform'),
    'azure': ('azure', 'microsoft azure'), 'spring boot': ('spring boot',),
    'pyspark': ('pyspark',), 'snowflake': ('snowflake',), 'docker': ('docker',),
    'kubernetes': ('kubernetes', 'k8s'), 'c++': ('c++',), 'c#': ('c#',),
}


CLAUSE = re.compile(r'[;!?\n]|(?<=\.)\s+|\b(?:but|however|yet|whereas)\b', re.I)
NEGATION = re.compile(r'\b(?:no|without|lack(?:s|ing)?|never used|not familiar with)\b', re.I)

def normalize(text):
    if not isinstance(text, str):
        raise ValueError('Expected text')
    return unicodedata.normalize('NFKC', text).casefold()


def evidence(text, skill):
    text = normalize(text)
    return any(re.search(r'(?<![\w+#])'+re.escape(a)+r'(?![\w+#])', clause)
               for clause in CLAUSE.split(text) if not NEGATION.search(clause)
               for a in ALIASES[skill])


def job_plan(job):
    groups = {}
    for field in ('required', 'preferred'):
        values = job.get(field, [])
        if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
            raise ValueError('Skill lists required')
        keys = [normalize(v).strip() for v in values]
        if len(keys) != len(set(keys)) or any(k not in ALIASES for k in keys):
            raise ValueError('Unknown or duplicate skill')
        groups[field] = keys
    if not groups['required'] or set(groups['required']) & set(groups['preferred']):
        raise ValueError('Require distinct mandatory skills')
    return groups


def boolean_query(plan):
    return ' AND '.join('('+' OR '.join('"'+a+'"' for a in ALIASES[s])+')'
                        for s in plan['required'])


def review_candidate(plan, candidate):
    ident = candidate['id']
    if not isinstance(ident, str) or not re.fullmatch(r'SYN-[0-9]{3,8}', ident):
        raise ValueError('Synthetic candidate ID required')
    # Only explicitly supplied, job-relevant technical evidence is read.
    text = candidate['technical_evidence']
    required = {s: evidence(text, s) for s in plan['required']}
    preferred = {s: evidence(text, s) for s in plan['preferred']}
    return {'id': ident, 'required_mentions': required, 'preferred_mentions': preferred,
            'missing_required_mentions': [s for s, found in required.items() if not found],
            'status': 'human_review_required'}


def run(job, candidates):
    plan = job_plan(job)
    if not isinstance(candidates, list):
        raise ValueError('Candidate list required')
    results = [review_candidate(plan, c) for c in candidates]
    if len({r['id'] for r in results}) != len(results):
        raise ValueError('Duplicate candidate ID')
    return {'workflow': ['job-plan', 'boolean-sourcing', 'evidence-review', 'human-review'],
            'search_query': boolean_query(plan), 'results': results,
            'decision': 'no_automated_hiring_decision', 'external_actions': 0}


def benchmark(dataset):
    cases = dataset['cases']
    if not cases:
        raise ValueError('Empty benchmark')
    matches = total = 0
    for c in cases:
        result = run(c['job'], [c['candidate']])['results'][0]['required_mentions']
        if set(result) != set(c['expected']) or any(type(v) is not bool for v in c['expected'].values()):
            raise ValueError('Invalid expected labels')
        matches += sum(result[k] == v for k, v in c['expected'].items())
        total += len(result)
    return {'cases': len(cases), 'skill_labels': total, 'matched_labels': matches,
            'label_accuracy': matches/total}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['demo', 'benchmark'])
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    dataset = json.loads(args.input.read_text(encoding='utf-8'))
    result = run(dataset['job'], dataset['candidates']) if args.mode == 'demo' else benchmark(dataset)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
