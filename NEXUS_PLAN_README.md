# NEXUS v0.8 — independent reviewer and bounded workflow authoring

Portable local research runtime. Extract the ZIP into a new directory, use Python 3.10+ and run `python nexus_review_demo.py` (`py -3 nexus_review_demo.py` on Windows). No third-party runtime dependencies, cloud keys, or installation privileges needed. The demo issues temporary local capabilities and deletes its temporary database on exit. Run `python -m pytest -q tests` if pytest is installed. Linux execution verified; Windows execution and installer packaging not verified.

Use `PlanAPI` with existing `serve` and SDK. It retains the nine base operations, and intentionally excludes v0.7 self-approval routes. The v0.7 API remains available separately for backward compatibility; do not deploy it where independent review is required.

- `plan/start` (writer): id, reviewer, nodes. One to eight topologically ordered nodes, fixed operations constant, add, multiply, mcp_add. Integer inputs/intermediate results limited to ±1 billion. Final node value is released only after approval of all successful nodes.
- `plan/status` (owner reader/writer or assigned reviewer): id, owner. Inspect plan and states. No intermediate values returned.
- `plan/decide` (assigned reviewer only): id, owner, allow (boolean). Reviewer identity must differ from author, match assigned reviewer, and belong to the same tenant. Trusted administrator provisions reviewer capabilities via ReviewAccess.issue; reviewer cannot call general APIs. Expired/revoked capabilities denied.

Only result release is gated, not prior computation, and numeric results can be inferred from the plan. This is not confidentiality, independent human identity verification, SSO/MFA, or general-purpose workflow orchestration. Trusted host, local database permissions, single coordinator, HMAC key and external audit anchor remain required. Reviewer selection is author-supplied; a trusted operator must control identity issuance. No public server, paid services, OMEGA or actual generative/ASR inference. Existing synthetic PCM voice evidence is retained. Audit is not atomic with workflow effects. Independent security acceptance remains pending.
