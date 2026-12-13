# NEXUS v0.7 — durable workflow and audit integrity

Use WorkflowAPI instead of API with the same loopback serve() and SDK. The trusted operator supplies a persistent private random key of at least 32 bytes, a trusted workflow directory and SQLite paths. Never publish the key or expose the server outside loopback.

Three new POST operations:
- workflow/start: writer; id, a, b (bounded integer operands). Runs the shipped arithmetic MCP fixture and stops at a release approval.
- workflow/status: reader or writer; id. Returns states; does not execute tasks.
- workflow/decide: writer; id, allow (boolean). Approves or denies release and continues the stored plan.

IDs are scoped by tenant and owner, and inputs cannot be changed for an existing ID. This fixed two-step workflow is not a general workflow authoring API. The same writer may approve its own workflow; no independent approver identity is enforced. Clean restart while awaiting approval is tested; crash while executing a task needs trusted coordinator recovery.

AuditChain uses HMAC-SHA256 over sequence, event and previous MAC. Store the returned tip outside the database in a trusted location and pass it to verify(anchor) when checking the corresponding snapshot. Without a retained trusted anchor, tail truncation cannot be detected. Keys must remain private and outside the audit database. The chain is tamper-evident, not immutable or independently signed. Only calls reaching WorkflowAPI.call are chained (not HTTP framing/Host/Origin denials); the old API and old metadata table remain unchanged. Audit writes are not atomic with workflow effects. No SSO, MFA, TLS, or production security claim. No public website changes or model inference.

Run: python -m pytest -q tests
