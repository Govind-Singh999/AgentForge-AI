# Govind AI Web Research Agent | Verified Web Citations & Source Evidence

**GOVIND AI LABS — Govind Singh Kushwah**

An original, local-first extractive research prototype for authorized static public web pages. It collects evidence from operator-selected sources, ranks paragraphs by lexical overlap and verifies each citation against captured HTML. No paid API, browser runtime, model or third-party Python package is required.

## Quick start

Python 3.10+ (tested on 3.13.5). Supply an explicitly authorized HTTPS URL and its exact origin. The origin must return a readable text/plain robots.txt permitting the requested page.

```sh
python research.py https://example.com/policy "audit retention" --allow-origin https://example.com
```

This is an illustrative URL, not a live tested endpoint. Review both displayed GET URLs and enter y only if authorized. The Python API supports multiple captured sources via `research(snapshots, query)`. The CLI processes one URL per invocation and returns JSON evidence; captures are held in memory, not durably archived.

```sh
python -m unittest discover -s tests -v
```

## Architecture

```mermaid
flowchart LR
 A[Operator selected source] --> B[Origin validation and approval]
 B --> C[Robots policy check]
 C --> D[Bounded HTML retrieval]
 D --> E[Extract paragraph evidence]
 E --> F[Lexical retrieval or abstain]
 F --> G[Reparse captured HTML and verify citation]
```

Each citation includes URL, UTC capture timestamp, extracted paragraph number, exact normalized excerpt, HTML and excerpt SHA-256 hashes, and term coverage. Verification checks captured content integrity, not publisher identity, source reliability, semantic relevance or truth. Capture timestamps and URLs are local metadata, not independently signed. The verification function requires the original captured bytes.

## Validation — 2026-12-09

Linux, Python 3.13.5: 14 tests passed, zero failures or skips. A real loopback HTTP server serves fictional HTML and robots.txt. Tests cover approval denial, origin and URL rejection, public DNS precheck, robots denial, redirects, size and MIME checks, HTML parsing, multi-source retrieval, abstention and altered citations. See TEST_REPORT.txt. Live public HTTPS, Windows, large-scale crawling, independent benchmark and production security testing remain unverified.

## Safety boundaries

Use public sources only where you have authorization and comply with terms, copyright and applicable privacy obligations. No credentials, query strings, fragments, redirects, proxies, browser scripts, automatic link discovery or form submissions. A successful robots.txt check is not authorization. Missing or unsupported robots responses fail closed; this is a conservative subset of crawler policy handling, not full RFC compliance. Public DNS precheck is not DNS-rebinding protection; resolution occurs again at connection time. Use trusted domains and network isolation. Response limit is 512 KiB; socket timeouts are not total deadlines. The parser only handles selected HTML tags, not dynamic or CSS-rendered content. Do not publish private or copyrighted captures. No generative LLM, autonomous planning, web search API, source credibility scoring or persistent indexing is implemented.

## License and attribution

Original implementation with AI assistance, MIT license. Uses Python standard-library modules under the Python distribution license; see https://github.com/python/cpython/blob/main/LICENSE. Related ecosystem [Crawl4AI](https://github.com/unclecode/crawl4ai/blob/main/LICENSE) Apache-2.0 license reviewed 2026-12-09. Crawl4AI is not integrated or bundled. No upstream code copied, no affiliation claimed. Proprietary OMEGA source and data are excluded.

## Contribute

Use synthetic fixtures and add regression tests. Never commit captured private pages, tokens or personal data.

Search focus: web research agent, evidence retrieval, source citations, citation verification, Python, public web research, human-in-the-loop, robots.txt, local-first, open source. Agentic AI and Crawl4AI integration are future extensions.

## GOVIND AI LABS portfolio

Authorized web evidence retrieval and citation integrity. Static source retrieval with review; no autonomous web discovery. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
