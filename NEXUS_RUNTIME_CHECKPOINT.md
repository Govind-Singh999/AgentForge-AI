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


## v0.4 — scoped persistent memory and knowledge evidence
- Base runtime 50959c0e0fc8ca45241f41c4d1e7cb325896be77: all three workflows passed, 14/14 portfolio jobs. Website repair PR #8 remains merged and unchanged.
- Verified 11 previous artifact SHA256 entries before changes. Local unittest: 40/40 passed (26 retained + 14 new) in 6.034s. Local pytest discovery bridge: 40/40 passed in 5.49s. New code matches tested Git blobs 04e493a70d5eb94b38302af55ca319517af3afaa and 5012a83862aaea7887274af5c8392002e499bb3e. Original root CI only ran pytest -q tests, so tests/test_nexus_runtime_suite.py now explicitly exposes all runtime tests.
- Reuse original RAG BM25 and governance signal rules, pinned Git blobs 79e4a3ab21f579969d70fd5b2e89e7caf3d46741 and 74b56d215cad26ecc65c307d1aaa98a1d003c803; identical MIT notices retained in NEXUS_RAG_GOVERNANCE_LICENSE.txt.
- SQLite memory now supports explicit consent, expiry, scoped deletion, tenant/owner filtering before ranking, heuristic privacy and injection rejection, citation digest checks, tamper and revision invalidation. Trusted host must establish scope; not an authentication system, comprehensive privacy control, encryption at rest, semantic truth assessment or production-grade security boundary. Synthetic tests only.
- No Ollama executable, weights or reachable loopback endpoint in local environment. No generative model inference, paid services, cloud fallback, OMEGA publication or new public runtime exposure. Public website unchanged. New CI pending independent verification.

### CI discovery correction
Prior root CI already discovered the original 18 NEXUS tests in tests/test_nexus_runtime.py (base main 32 tests; v0.3 PR root 50 tests). The first bridge duplicated those 18; root CI 90 passes included duplicates. Corrected bridge imports only the 8 evaluation and 14 memory tests, without removing any original tests. Local repository-layout pytest: exactly 40 NEXUS tests, all passed in 5.92 seconds. Expected full root CI 72 unique tests, pending verification. Corrected bridge Git blob bc74bcc26fd4d0e80d90d0877a76a06f61ed77d0. Latest public homepage checked via browser context: NEXUS section, all three navigation links and restored theme still present. No website source modified by this PR.


## v0.5 — FinOps, VoiceBench and local capability access
- v0.4 PR #7 merged at ead276a6737a32ae14de8b2012110ab5aa915a10 after CI 48908011644: 72 unique root tests, 12 subtests, 14 jobs, 15 website tests. All three post-merge workflows passed (48908480648, 48908480642, 48908480668). Website not modified in v0.5.
- Local pytest -q tests: 61/61 passed in 6.34 seconds (40 retained + 21 new). Input artifact manifest 16 entries verified. New source blobs match local tests: nexus_finops a7408054308c280cc01abfa51b71344f99e69b17; nexus_voicebench 67cf74f8c7f2105fc12a699b1f21d5f5cf11f9b4; nexus_access a9fe5d50d2836080665e935374ee9761288efc19; tests 7e79a7dddb1a5f2a273e0e7b29c90cca8c34a2c5.
- FinOps reuses usage_budget.py original blob a840fa3aee20744cb359ef46f71ad16b8717e37f and MIT license. Estimates supplied rates and records; missing telemetry unknown, retries included, no live billing or budget enforcement.
- Actual eSpeak synthetic WAV measured: 22050 Hz, mono, 90098 frames, duration 4.086077 seconds, peak -3.195 dBFS, RMS -20.016 dBFS, clipping 0.0. Signal measurements only; no ASR or human quality inference.
- Capability access derives tenant/owner from random token digest, denies reader writes, expired/revoked and cross-tenant operations. Trusted local administrator, filesystem and host required; not SSO, encryption at rest, concurrent revocation guarantees or public server authorization.
- Ollama absent; unchanged blocker, no repeated endpoint retries or real generative inference. No paid service, private OMEGA, or public runtime exposure. New CI required before merge.


## v0.6 — integrated loopback HTTP API and SDK
- Base v0.5 PR #9 merged at 3694823fc4315bf126383bce67ed6727794b795c. Pre-merge 93 root tests, 12 subtests, 14 CI jobs and 15 website tests passed. All 3 post-merge workflows passed (48909833887, 48909833985, 48909833950).
- Previous artifact manifest: 26 verified entries. 80 local runtime tests passed (61 retained + 19 new) in 8.20s. Actual HTTP integration demo executed, including previous eSpeak WAV sample, memory retrieval/citation, MCP sum 42, governance and recorded evaluation. Nine authenticated operations, explicit reader/writer roles, scoped memory, request limits, host/origin checks, local metadata audit. No public server or website modifications.
- Exact tested source blobs: nexus_api.py 6e8bf15d80b99988cd9c6cdec167832cacb9dd12; nexus_sdk.py d36301fda383daa426b5565a16921b7ba9653bc1; tests/test_nexus_v06.py 24d2ae5ef89f2658dc66049ba21fb0f4ba3aa726; nexus_local_demo.py 9f1e10050b77738d85935def6cb4630913d8f1e3.
- Local-only single-thread HTTP, trusted operator provisions tokens out of band. No enterprise SSO/MFA, TLS, comprehensive security certification, ASR or production SLA. Audit excludes pre-auth denials, mutable, not transactionally coupled to all effects. No generative weights or Ollama executable available; no inference claim or repeated endpoint retry. No paid services, private OMEGA, or public personal credit consumption. Require new CI before merge; expected 112 root tests.


## v0.7 — durable workflow API and keyed audit integrity
- v0.6 PR #10 merged at a19083bfadda3ecb091cce2d61beeb6739050698. Pre-merge 112 root tests, 12 subtests, 14 CI jobs and 15 website tests passed; all three post-merge workflows passed (48910607319, 48910607334, 48910607289).
- Prior v0.6 artifact manifest verified (33 entries); 80 baseline local tests passed in 8.07s; new local run 94 passed in 14.52s (14 additional tests). Exact local tested source blobs: nexus_integrity.py 65dd720bf7d86f68d6b58478863def6c8dfc4237; nexus_workflow_api.py d267aaa374bd8ef9ab2e04698bd715d12d5b69bd; tests/test_nexus_v07.py 7ea557ea64868d87ac817f2a47ff7742dd644d61.
- Opt-in WorkflowAPI adds three scoped authenticated operations on existing loopback server, with fixed MCP arithmetic workflow, explicit approval, clean restart persistence, denial, idempotence and input conflict checking. Existing nine API operations retained; no arbitrary tool execution.
- HMAC audit chain detects edits, middle deletion and wrong key; tail deletion only with trusted external saved tip. Records call-level authorization denial, not pre-dispatch HTTP denials. Trusted host/key/anchor required; no independent approval role, production auth, immutable audit or atomic coupling of audit to all effects. Full chain verification per call is not scalable; crash during execution recovery remains operator-controlled.
- No Ollama executable present; unchanged model blocker; no fake inference or repeated endpoint retries. Previous real PCM audio evidence preserved; no new ASR test. Website source and original licenses unchanged; no paid calls, public server or private OMEGA. Require new CI before merge; expected 126 root tests.


## v0.8 — independently reviewed bounded workflow authoring
- v0.7 merged PR #11 at 8864244820afe3dec12938d9b845abbaf457f186. Post-merge CI 48911151001: 126 unique root tests, 12 subtests, 14 jobs and 15 website tests. Dependency audit and source scan passed.
- 39 prior manifest entries checked; baseline 94 local tests passed. New local run 108/108 passed in 23.54s (14 new). Exact tested Git blobs: nexus_plan_api.py cec3ad438f89deb2485cdb1c5b8359facc509eea; tests/test_nexus_v08.py 90a513b3db588058ba88419dd6b96c9cc9ff6241; nexus_review_demo.py a3f56aad7e3634bba1472085f898798f3bdace38.
- Actual SDK HTTP demo calculated (6*7)+6 via local MCP; self-approval rejected 403; assigned reviewer released 48. Persistent clean restart, tenant/role denial, reviewer revocation, input bounds and blocked arbitrary operations tested. New PlanAPI retains nine base operations but excludes legacy self-approval routes. Old WorkflowAPI preserved separately, not suitable for independent review. Approval gates release, not computation; output inferable from numeric plan. Trusted operator issues roles; not SSO/MFA or verified human identity. HMAC audit limitations remain.
- Portable Python package with executable disposable demo, Linux tested. Windows installer not verified. No generative model or ASR inference, no repeat of unchanged Ollama blocker. Existing PCM evidence and licenses retained. No paid calls, public backend, website modifications or OMEGA. New CI required; expected 140 unique root tests.
