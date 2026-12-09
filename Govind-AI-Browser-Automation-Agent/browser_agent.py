"""Approval-gated static HTML extraction with offline Playwright rendering."""
import argparse
import hashlib
import json
import os
import re
import urllib.request
from urllib.parse import urlsplit

LIMIT = 512 * 1024


def origin(url):
    if not isinstance(url, str) or not url.isascii() or any(c.isspace() or ord(c)<32 for c in url) or '\\' in url:
        raise ValueError('Invalid URL')
    p = urlsplit(url)
    if (p.scheme not in ('http', 'https') or not p.hostname or p.username is not None
            or p.password is not None or p.query or p.fragment or not re.fullmatch(r'[a-z0-9.-]+', p.hostname)):
        raise ValueError('Only plain HTTP(S) URLs without credentials, query or fragment')
    if p.scheme == 'http' and p.hostname != '127.0.0.1':
        raise ValueError('HTTP restricted to loopback fixtures')
    return p.scheme, p.hostname, p.port or (443 if p.scheme == 'https' else 80)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect denied')


def fetch(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(url, headers={'User-Agent': 'GovindBrowserAgent/1.0', 'Accept': 'text/html'})
    with opener.open(req, timeout=10) as response:
        if response.status != 200 or response.headers.get_content_type() != 'text/html':
            raise ValueError('Expected HTTP 200 HTML')
        if response.headers.get('Content-Encoding', 'identity').lower() != 'identity':
            raise ValueError('Encoded body refused')
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError('HTML size limit exceeded')
        return raw.decode('utf-8', errors='replace')


def render(html):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        opts = {'headless': True}
        if os.environ.get('CHROMIUM_PATH'):
            opts['executable_path'] = os.environ['CHROMIUM_PATH']
        browser = p.chromium.launch(**opts)
        try:
            context = browser.new_context(java_script_enabled=False, offline=True, service_workers='block', accept_downloads=False)
            context.route('**/*', lambda route: route.abort())
            page = context.new_page()
            page.set_content(html, wait_until='domcontentloaded', timeout=5000)
            text = page.locator('body').inner_text(timeout=5000)[:10000]
            return {'title': page.title()[:200], 'text': text}
        finally:
            browser.close()


def run(url, allowed_origin, approve=lambda _: False):
    if origin(url) != origin(allowed_origin) or urlsplit(allowed_origin).path not in ('', '/'):
        raise ValueError('Origin not allowlisted')
    if approve(url) is not True:
        return {'status': 'denied'}
    html = fetch(url)
    return {'status': 'extracted', 'source': url, 'decoded_html_sha256': hashlib.sha256(html.encode()).hexdigest(), **render(html)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url'); parser.add_argument('--allow-origin', required=True)
    args = parser.parse_args()
    def approve(url):
        print('Authorized read-only GET:', json.dumps(url))
        return input('Approve this exact URL? [y/N] ').strip().lower() == 'y'
    print(json.dumps(run(args.url, args.allow_origin, approve), indent=2))


if __name__ == '__main__':
    main()
