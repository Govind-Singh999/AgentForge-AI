# Govind AI Browser Automation Agent | Playwright, Human Approval & Read-Only Extraction

**GOVIND AI LABS — Govind Singh Kushwah**

Original Python prototype for authorized static HTML extraction with Playwright Chromium. The operator selects an exact origin and approves each URL before a single application-level GET. The downloaded HTML is rendered in a fresh offline browser context and converted to a source-linked JSON report. No LLM, paid API, login, form submission or autonomous agent is implemented.

## Quick start

Python 3.10+; install the tested Playwright dependency and its Chromium browser:

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Run a local synthetic demo in a dedicated terminal:

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory examples
```

Then run:

```sh
python browser_agent.py http://127.0.0.1:8765/demo.html --allow-origin http://127.0.0.1:8765
```

Approve the exact displayed URL with `y`. The output includes title, visible body text (up to 10,000 characters), source URL and SHA-256 of decoded HTML. Declining prevents fetch. Use only pages you are authorized to retrieve. The allowlist is an operator declaration, not evidence of authorization.

## Architecture

```mermaid
flowchart LR
 A[Operator URL and origin] --> B[Validate URL and origin]
 B --> C{Explicit approval}
 C -->|Deny| D[No fetch]
 C -->|Allow| E[Bounded GET without redirects]
 E --> F[Offline Playwright Chromium]
 F --> G[Source-linked JSON report]
```

Controls: HTTPS or HTTP loopback fixtures only; no credentials, query strings or fragments; exact scheme/host/port matching; no proxies or redirects; HTTP 200 HTML only; 512 KiB response limit; fresh offline browser context with JavaScript disabled, service workers blocked, downloads disabled and network routes aborted. No external actions or page interaction. URL approval is not a security sandbox: use trusted origins, avoid sensitive paths, and run with network/filesystem isolation when necessary.

## Verification (2026-12-09)

Run `python -m unittest discover -s tests -v`. On Linux, Python 3.13.5, Playwright 1.57.0 and system Chromium 144.0.7559.96, all 10 tests passed including a real headless Chromium render of a loopback fixture. `CHROMIUM_PATH` may point to an installed Chromium executable; it was set to `/usr/bin/chromium` in the test environment. The integration test checks that absolute image/frame URLs and page scripts make no additional requests to the fixture. See TEST_REPORT.txt. No external site, Windows, authentication, or dynamic browser workflow was tested.

## Limitations

Static HTML only. No cookies or sessions are deliberately imported. GET requests can still have server-side effects; only use explicitly authorized read-only endpoints. DNS rebinding, malicious browser content, total wall-clock deadlines, UTF-8 decoding of non-UTF-8 pages, browser vulnerabilities and system-level network isolation are not comprehensively addressed. HTML and results may include private content; do not publish them. This is a deterministic operator-controlled prototype, not an autonomous AI browser agent or production security boundary.

## License and attribution

Original implementation with AI assistance, MIT. [Microsoft Playwright Python](https://github.com/microsoft/playwright-python/blob/main/LICENSE) Apache-2.0 license reviewed on 2026-12-09. Playwright is installed separately, not bundled. Browser binaries and transitive packages have their own notices; review them before redistribution. No upstream source copied and no affiliation claimed. Proprietary OMEGA code and data excluded.

Search focus: Playwright Python, browser automation, AI browser agent roadmap, authorized web extraction, human-in-the-loop, offline rendering, read-only automation, browser security, open source.

## GOVIND AI LABS portfolio

Approval-gated Playwright page extraction. Local synthetic HTTP/browser testing; live authenticated sites are not validated. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
