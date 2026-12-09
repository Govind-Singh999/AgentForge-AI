"""Approved-source, extractive web research with verifiable local snapshots."""
import argparse
import hashlib
import ipaddress
import json
import re
import socket
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

AGENT = 'GovindResearchBot'
LIMIT = 512 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def origin(url, fixture=False):
    if not isinstance(url, str) or not url.isascii() or any(c.isspace() or ord(c) < 32 for c in url) or '\\' in url:
        raise ValueError('Invalid URL')
    p = urlsplit(url)
    if not p.hostname or p.username is not None or p.password is not None or p.query or p.fragment:
        raise ValueError('No credentials, query or fragment permitted')
    if fixture and p.scheme == 'http' and p.hostname == '127.0.0.1':
        return p.scheme, p.hostname, p.port or 80
    if p.scheme != 'https' or p.port not in (None, 443) or not re.fullmatch(r'[a-z0-9.-]+', p.hostname):
        raise ValueError('Public HTTPS only')
    return p.scheme, p.hostname, 443


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused')


def fetch(url, kind, fixture=False):
    scheme, host, port = origin(url, fixture)
    if not (fixture and scheme == 'http'):
        addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
            raise ValueError('Nonpublic address refused')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(url, headers={'User-Agent': AGENT+'/1.0', 'Accept-Encoding': 'identity'})
    with opener.open(req, timeout=10) as response:
        if response.status != 200 or response.headers.get_content_type() != kind:
            raise ValueError('Unexpected response type or status')
        if response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
            raise ValueError('Encoded response refused')
        data = response.read(LIMIT+1)
    if len(data) > LIMIT:
        raise ValueError('Response too large')
    return data


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.active = False
        self.parts = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'template', 'noscript'):
            self.hidden += 1
        elif not self.hidden and tag in ('p', 'li', 'h1', 'h2', 'h3'):
            self.flush()
            self.active = True

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'template', 'noscript'):
            self.hidden = max(0, self.hidden-1)
        elif not self.hidden and tag in ('p', 'li', 'h1', 'h2', 'h3'):
            self.flush()
            self.active = False

    def handle_data(self, data):
        if self.active and not self.hidden:
            self.parts.append(data)

    def flush(self):
        text = ' '.join(''.join(self.parts).split())
        if text:
            self.rows.append(text[:1000])
        self.parts = []


def parse(data):
    p = Paragraphs()
    p.feed(data.decode('utf-8', errors='replace'))
    p.close()
    p.flush()
    return p.rows[:200]


def capture(url, allowed, approve=lambda _: False, fixture=False):
    site = origin(url, fixture)
    if site != origin(allowed, fixture) or urlsplit(allowed).path not in ('', '/'):
        raise ValueError('Origin not approved')
    robots_url = allowed.rstrip('/')+'/robots.txt'
    if approve((robots_url, url)) is not True:
        raise PermissionError('Operator approval required')
    rules = urllib.robotparser.RobotFileParser()
    rules.parse(fetch(robots_url, 'text/plain', fixture).decode('utf-8', errors='replace').splitlines())
    if not rules.can_fetch(AGENT, url):
        raise PermissionError('Robots policy denies URL')
    raw = fetch(url, 'text/html', fixture)
    return {'url': url, 'captured_at': datetime.now(timezone.utc).isoformat(), 'html_sha256': digest(raw),
            'paragraphs': parse(raw)}, raw


def tokens(text):
    return set(re.findall(r'\w+', text.casefold()))


def research(snapshots, query, k=5):
    if not isinstance(query, str) or not tokens(query) or type(k) is not int or not 1 <= k <= 20:
        raise ValueError('Invalid query or limit')
    terms = tokens(query)
    hits = []
    for snap in snapshots:
        for n, text in enumerate(snap['paragraphs'], 1):
            score = len(terms & tokens(text))/len(terms)
            if score >= .5:
                hits.append({'url': snap['url'], 'captured_at': snap['captured_at'], 'html_sha256': snap['html_sha256'],
                             'paragraph': n, 'excerpt': text, 'excerpt_sha256': digest(text.encode()), 'score': score})
    hits.sort(key=lambda h: (-h['score'], h['url'], h['paragraph']))
    return {'status': 'evidence_found' if hits else 'insufficient_evidence', 'evidence': hits[:k]}


def verify(snapshot, raw, citation):
    try:
        n = citation['paragraph']
        if type(n) is not int or n < 1 or snapshot['html_sha256'] != digest(raw) or snapshot['paragraphs'] != parse(raw):
            return False
        text = snapshot['paragraphs'][n-1]
        return (all(citation[key] == snapshot[key] for key in ('url', 'captured_at', 'html_sha256'))
                and citation['excerpt'] == text and citation['excerpt_sha256'] == digest(text.encode()))
    except (KeyError, IndexError, TypeError):
        return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('url'); p.add_argument('query'); p.add_argument('--allow-origin', required=True)
    p.add_argument('--fixture', action='store_true', help='Allow HTTP on 127.0.0.1 for local tests')
    a = p.parse_args()
    def approve(urls):
        print('Approve these two GET requests:', json.dumps(urls))
        return input('[y/N] ').strip().lower() == 'y'
    snap, raw = capture(a.url, a.allow_origin, approve, a.fixture)
    report = research([snap], a.query)
    for hit in report['evidence']:
        hit['integrity_verified'] = verify(snap, raw, hit)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
