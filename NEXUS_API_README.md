# NEXUS v0.6 local runtime API and SDK

Python 3.10+ standard library runtime. Test dependency: pytest. MIT notices from reused components remain in the package.

## Run a disposable demonstration

```sh
python nexus_local_demo.py
python -m pytest -q tests
```

The demonstration uses a temporary SQLite database and an ephemeral loopback port, issues a transient local capability, and shuts down when finished. The bundled synthetic WAV is analyzed when present. No external services, paid calls, public server or permanent credentials are used. On GitHub, the audio fixture is not bundled; automated tests generate PCM audio.

## Nine authenticated POST operations

| Operation (`/v1/` prefix) | Required capability | Required JSON fields | Optional |
| --- | --- | --- | --- |
| memory/search | reader or writer | question | k |
| memory/put | writer | ident, text, consent | ttl |
| memory/forget | writer | ident | — |
| memory/verify | reader or writer | citation | — |
| governance/inspect | reader or writer | prompt, response | required, forbidden |
| evaluation/score | reader or writer | cases | — |
| finops/reconcile | reader or writer | events, rates, budget_usd | — |
| mcp/add | writer | a, b | — |
| voice/analyze | reader or writer | wav_base64 | — |

`nexus_sdk.Client(port, token).call(operation, **data)` sends JSON and raises on non-200 responses. The trusted local host creates `Access` tokens outside the HTTP API and creates `API` and `serve` in the server's own thread. Never expose token issuance or forward the port. Requests require an exact loopback Host header, no Origin header, bearer capability, JSON content type, explicit content length and a maximum 256 KiB request. Audio payloads must fit that limit after base64 encoding. No arbitrary file path, shell command, model endpoint or external MCP target is accepted.

## Acceptance boundaries

- Local functional integration and synthetic regressions are verified. Authenticated operation metadata is logged in SQLite (tenant/owner, operation, outcome and elapsed milliseconds), not raw request bodies or bearer tokens. Denials before authorization are not recorded; audit is mutable and not transactionally coupled to all effects.
- Tokens are not user identity verification, SSO, MFA or a replacement for a trusted OS. HTTP is loopback-only and unencrypted; no TLS, multi-user process isolation, production rate limiting, independent penetration test or availability SLA. Do not expose this development server to a network or browser.
- Recorded scoring, heuristic governance and arithmetic MCP fixture are narrow demonstrations. FinOps uses supplied rates, not actual invoices. Voice measures PCM properties, not transcription accuracy or naturalness. Memory citation hashes establish text integrity, not semantic truth.
- Real generative model weights are unavailable in the current runtime. No claim of LLM inference, real-world accuracy or commercial production readiness. Public site remains independent; no personal API credits consumed.
