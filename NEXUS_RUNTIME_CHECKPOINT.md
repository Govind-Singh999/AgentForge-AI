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
