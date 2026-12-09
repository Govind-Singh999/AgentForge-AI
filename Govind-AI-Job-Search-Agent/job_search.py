"""Read-only public Greenhouse job feed search with explicit authorization."""
import argparse
import html
import json
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

MAX_BYTES = 4 * 1024 * 1024
API = 'https://boards-api.greenhouse.io/v1/boards/'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused')


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain(value):
    if not isinstance(value, str):
        raise ValueError('Expected text')
    p = Text(); p.feed(html.unescape(value)); p.close()
    return ' '.join(' '.join(p.parts).split())


def board_token(token):
    if not isinstance(token, str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', token):
        raise ValueError('Invalid board token')
    return token.lower()


def safe_link(url):
    if not isinstance(url, str) or not url.isascii() or any(c.isspace() or ord(c) < 32 for c in url) or '\\' in url:
        raise ValueError('Invalid source link')
    p = urlsplit(url)
    if p.scheme != 'https' or not p.hostname or p.username is not None or p.password is not None or p.port not in (None, 443):
        raise ValueError('Expected HTTPS job link without credentials')
    return url


def fetch_json(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(url, headers={'User-Agent': 'GovindJobSearch/1.0', 'Accept': 'application/json', 'Accept-Encoding': 'identity'})
    with opener.open(request, timeout=15) as response:
        if response.status != 200 or response.headers.get_content_type() != 'application/json':
            raise ValueError('Expected JSON response')
        if response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
            raise ValueError('Encoded response refused')
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('Response too large')
    return json.loads(data)


def collect(token, authorized=False):
    token = board_token(token)
    if authorized is not True:
        raise PermissionError('Explicit authorization required')
    return normalize(token, fetch_json(API + token + '/jobs?content=true'))


def normalize(token, payload):
    token = board_token(token)
    if not isinstance(payload, dict) or not isinstance(payload.get('jobs'), list):
        raise ValueError('Expected Greenhouse jobs list')
    jobs = payload['jobs']
    if len(jobs) > 10000:
        raise ValueError('Too many jobs')
    rows = []
    stamp = datetime.now(timezone.utc).isoformat()
    for item in jobs:
        if not isinstance(item, dict) or type(item.get('id')) is not int or item['id'] <= 0:
            raise ValueError('Invalid posting ID')
        if item.get('internal_job_id', 1) is None:
            continue  # skip prospect postings
        loc = item.get('location') or {}
        if not isinstance(loc, dict):
            raise ValueError('Invalid location')
        rows.append({'board': token, 'id': item['id'], 'title': plain(item['title']),
                     'location': plain(loc.get('name') or ''), 'description': plain(item.get('content') or ''),
                     'url': safe_link(item['absolute_url']), 'updated_at': item.get('updated_at'),
                     'retrieved_at': stamp})
    return rows


def dedupe(rows):
    """Only exact board/post ID duplicates; conflicting rows are reported, not merged."""
    unique, conflicts = {}, []
    fields = ('title', 'location', 'description', 'url', 'updated_at')
    for row in rows:
        key = (row['board'], row['id'])
        if key not in unique:
            unique[key] = row
        elif any(unique[key][f] != row[f] for f in fields):
            conflicts.append({'board': key[0], 'id': key[1], 'reason': 'conflicting duplicate; first retained'})
    return list(unique.values()), conflicts


def contains(text, term):
    return bool(re.search(r'(?<![\w+#])' + re.escape(term.casefold()) + r'(?![\w+#])', text.casefold()))


def search(rows, location='', skills=(), title=''):
    if not isinstance(location, str) or not isinstance(title, str) or any(not isinstance(s, str) or not s.strip() for s in skills):
        raise ValueError('Invalid filters')
    return [r for r in rows if (not location.strip() or contains(r['location'], location.strip()))
            and (not title.strip() or contains(r['title'], title.strip()))
            and all(contains(r['title'] + ' ' + r['description'], s.strip()) for s in skills)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--board', action='append', required=True, help='Explicit Greenhouse board token; repeatable')
    p.add_argument('--fixture', type=Path, help='Local synthetic feed JSON (one board only)')
    p.add_argument('--authorized', action='store_true', help='Confirm authorization for read-only public API access')
    p.add_argument('--location', default=''); p.add_argument('--skill', action='append', default=[])
    p.add_argument('--title', default='')
    a = p.parse_args()
    if a.fixture:
        if len(a.board) != 1 or a.fixture.stat().st_size > MAX_BYTES:
            p.error('One board and bounded fixture required')
        rows = normalize(a.board[0], json.loads(a.fixture.read_text(encoding='utf-8')))
    else:
        rows = [row for token in dict.fromkeys(map(board_token, a.board)) for row in collect(token, a.authorized)]
    unique, conflicts = dedupe(rows)
    matches = search(unique, a.location, a.skill, a.title)
    # Return links and minimal metadata rather than republishing job descriptions.
    results = [{k: v for k, v in row.items() if k != 'description'} for row in matches]
    print(json.dumps({'mode': 'fixture' if a.fixture else 'public_api', 'input_count': len(rows),
                      'unique_count': len(unique), 'conflicts': conflicts, 'matches': results}, indent=2))


if __name__ == '__main__':
    main()
