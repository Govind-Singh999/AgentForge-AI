# NEXUS local runtime integration — v0.2

Base: 857118fccbfe00ce0c950d07c580f17adcbd6d17 (PR #6).

- Python 3.10+ standard library only. Run `python -m unittest discover -s tests -p test_nexus_runtime.py -v` and `python nexus_runtime.py`. Run `python nexus_runtime.py --workflow checkpoint.db` followed by `python nexus_runtime.py --workflow checkpoint.db --approve` to demonstrate persistent approval. Use a fresh DB for a new workflow.
- Local execution: 18 tests passed, including actual MCP subprocess exchange with a trusted fixture, durable SQLite approval/restart, retry and uncertain recovery. The MCP fixture is a narrow 2024-11-05 protocol subset, not universal compatibility. Local CLI approval is not authenticated RBAC.
- Reused durable.py byte-for-byte: Git blob 6d005e2b61943354dc4f3eb191430155cc77b308. New source and tests match locally tested Git blobs 6b692af768aa4ea2d76b1bf98a4dcc39dd7deee6 and bcabd5028e619c6ee04f9ff5d66ca0bfd7f6fd74 respectively.
- Local Ollama transport tested against an HTTP fixture only; no model weights/runtime available. No cloud fallback or redirects; never expose this CLI as a public service.
- Experimental Naive Bayes risk classifier: 4/6 authored held-out examples correct (one false positive, one false negative). Not an independent benchmark or a safety boundary.
- No public website changes; no paid calls, credentials, or OMEGA source.
- Prior post-merge CI 48904569532: 13 regression jobs passed, website job failed (6 failures, 2 errors). Pre-merge base CI 48904147065 already had 5 failures and 2 errors; additional keyboard skip failure unresolved. Security/SBOM workflows succeeded. Public deployment cannot be verified from network-restricted environment.
- Remaining work: actual local inference, full MCP interoperability, authenticated governance, real telemetry, integration with other repositories, enterprise security acceptance. Keep draft PR unmerged until verification.


## v0.3 — bounded model benchmark and routing checkpoint

- Website repair PR #8 merged at 54a0c1d511686c1dbfcb2b631794270b4bcdc7cf; PR CI 14/14 jobs and 15/15 website tests passed, including all 15 NEXUS playground modules; source scanning and SBOM passed. Post-merge CI must be checked separately.
- Local Python run: 26/26 tests passed (18 original + 8 evaluation tests), 5.460 seconds. Actual loopback HTTP transport exercised against an explicitly synthetic fixture. No real generative inference; local Ollama port 11434 returned connection refused and runtime/weights absent.
- AgentEval metrics reused byte-for-byte from Govind-Singh999/agent-eval-bench app.py, Git blob c5cc0dc581dc93f83edc21b14a0137be635861f8, MIT notice preserved in NEXUS_EVAL_METRICS_LICENSE.txt.
- Benchmark records per-case completion, token F1, exact match, measured latency and supplied token counts. Incomplete models excluded; missing counts remain unknown. Routing chooses lowest observed latency among qualifying completed models; this is not a billing or general capability benchmark.
- New runtime and test blobs matched local tested source: 31c5b5b4cae7149a2e450617887b235ed3b90501 and 663e39488cd0968a2af7e99c2a2ebd30e7a366b8.
- Keep PR #7 draft pending branch CI, integration review and real model validation. No paid service, no cloud fallback, no private OMEGA, no public runtime exposure.
