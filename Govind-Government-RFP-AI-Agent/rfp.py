"""Local-first, evidence-linked RFP review; no automated bid decisions."""
import argparse
import hashlib
import json
import os
import re
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit

API = 'https://api.sam.gov/opportunities/v2/search'
LIMIT = 2 * 1024 * 1024
DEADLINE = re.compile(r'\b(?:proposal due|response deadline|submission deadline|bid due)\s*:\s*(.+)', re.I)
MANDATORY = re.compile(r'\b(?:must|required|shall|mandatory)\b', re.I)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    with Path(path).open('rb') as f:
        raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError('File too large')
    return raw


def source_url(url):
    p = urlsplit(url)
    if (not url.isascii() or any(c.isspace() or ord(c) < 32 for c in url) or '\\' in url
            or p.scheme != 'https' or not p.hostname or p.username is not None
            or p.password is not None or p.query or p.fragment or p.port not in (None, 443)
            or not (p.hostname == 'example.com' or p.hostname.endswith('.gov'))):
        raise ValueError('Use a public government HTTPS source or synthetic example.com')
    return url


def deadline(value):
    if not isinstance(value, str):
        return {'raw': value, 'utc': None, 'state': 'human_review_required'}
    try:
        dt = datetime.fromisoformat(value)
        if dt.utcoffset() is None:
            raise ValueError('Missing explicit offset')
        return {'raw': value, 'utc': dt.astimezone(timezone.utc).isoformat(), 'state': 'offset_parsed'}
    except (ValueError, OverflowError):
        return {'raw': value, 'utc': None, 'state': 'human_review_required'}


def review(path, url):
    raw = read(path); url = source_url(url)
    lines = raw.decode('utf-8').splitlines()
    requirements, deadlines, amendments = [], [], []
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        e = {'url': url, 'sha256': digest(raw), 'line': n, 'excerpt': line}
        if MANDATORY.search(line):
            requirements.append(dict(e, state='human_review_required'))
        if match := DEADLINE.search(line):
            deadlines.append(dict(e, **deadline(match.group(1).strip())))
        if re.search(r'\b(?:amendment|addendum|supersedes)\b', line, re.I):
            amendments.append(e)
    return {'source': url, 'requirements': requirements, 'deadlines': deadlines,
            'amendment_flags': amendments, 'deadline_conflict': len({d['utc'] for d in deadlines if d['utc']}) > 1,
            'status': 'human_review_required'}


def verify(path, evidence):
    raw = read(path)
    try:
        lines = raw.decode('utf-8').splitlines(); n = evidence['line']
        return (type(n) is int and 1 <= n <= len(lines) and evidence['sha256'] == digest(raw)
                and evidence['excerpt'] == lines[n - 1])
    except (KeyError, TypeError, UnicodeError):
        return False


def notices(payload):
    rows = payload.get('opportunitiesData')
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError('Expected bounded SAM opportunity list')
    result = []
    for row in rows:
        link = source_url(row['uiLink'])
        if urlsplit(link).hostname != 'sam.gov':
            raise ValueError('Expected SAM.gov notice link')
        result.append({'notice_id': row['noticeId'], 'title': row['title'], 'source': link,
                       'deadline': deadline(row.get('responseDeadLine')), 'status': 'human_review_required'})
    return result


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused')


def collect(start, end, authorized=False):
    if authorized is not True:
        raise PermissionError('Explicit authorization required')
    a, b = date.fromisoformat(start), date.fromisoformat(end)
    if not 0 <= (b - a).days <= 31:
        raise ValueError('Select a date window of at most 31 days')
    key = os.environ.get('SAM_API_KEY')
    if not key:
        raise ValueError('Set SAM_API_KEY locally')
    query = urlencode({'api_key': key, 'postedFrom': a.strftime('%m/%d/%Y'), 'postedTo': b.strftime('%m/%d/%Y'), 'limit': 100, 'offset': 0})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(API + '?' + query, timeout=15) as response:
            if response.status != 200 or response.headers.get_content_type() != 'application/json':
                raise ValueError('Unexpected response')
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError('Response too large')
        return notices(json.loads(raw))
    except Exception:
        raise RuntimeError('SAM retrieval failed; check access and response') from None


def main():
    p = argparse.ArgumentParser(description=__doc__); sub = p.add_subparsers(dest='mode', required=True)
    r = sub.add_parser('review'); r.add_argument('file'); r.add_argument('--source', required=True)
    n = sub.add_parser('notices'); n.add_argument('file')
    c = sub.add_parser('collect'); c.add_argument('start'); c.add_argument('end'); c.add_argument('--authorized', action='store_true')
    args = p.parse_args()
    if args.mode == 'review': result = review(args.file, args.source)
    elif args.mode == 'notices': result = notices(json.loads(read(args.file)))
    else: result = collect(args.start, args.end, args.authorized)
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
