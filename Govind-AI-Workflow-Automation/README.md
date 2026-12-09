# Govind AI Workflow Automation | Durable Scheduling, Retries & Human Approval

**GOVIND AI LABS — Govind Singh Kushwah**

Original local-first Python workflow automation prototype for synthetic business records. SQLite stores workflow specifications, scheduling, approval decisions, retry state and results. No mandatory API, third-party Python dependencies or network access.

## Quick start (Python 3.10+)

```sh
python workflow.py submit examples/intake.json
python workflow.py approve synthetic-intake-001 operator
python workflow.py tick
python workflow.py watch --interval 1
```

The example deliberately fails once, then succeeds on its next due attempt. Ctrl+C stops the foreground worker. Inspect the result with `python workflow.py get synthetic-intake-001`. Select another database with `--db` before the subcommand. The same key and identical specification are a no-op; changed specifications with the same key are rejected. `due` is a Unix timestamp in seconds (0 means immediately eligible). Each submitted workflow is one-shot; recurring schedules are not implemented.

## Architecture

```mermaid
flowchart LR
 A[JSON workflow] --> B[Validate and deduplicate]
 B --> C[(SQLite durable queue)]
 C --> D{Approval and due time}
 D -->|Eligible| E[Transactional local steps]
 E -->|Retryable failure| C
 E -->|Success or exhausted| F[Persistent result or failure]
```

Registered steps: trim, uppercase, require nonempty text, and synthetic fail_once. A transaction serializes workers and atomically commits the result or retry state. No external side effects, shell execution, credentials, emails, browser actions or LLM are supported. Approval covers an immutable specification and is recorded once; reviewer labels are not authenticated. The worker must be running for due jobs to execute. SQLite stores plaintext data; use only synthetic or authorized non-sensitive records.

## Validation

```sh
python -m unittest discover -s tests -v
```

14 tests passed on Linux / Python 3.13.5, including two concurrent worker connections, scheduled execution, retry delay, restart persistence, rejection of conflicting duplicate keys, approval and denial, transaction rollback and failure exhaustion. See TEST_REPORT.txt. The tests use synthetic inputs; Windows, large-scale load, abrupt OS/power loss, recurring scheduling, external side effects and production security are not validated. Atomicity applies to the local SQLite transaction only, not exactly-once external delivery.

## License & attribution

Original implementation with AI assistance, MIT. Python standard library and SQLite are provided by the runtime. [n8n license](https://github.com/n8n-io/n8n/blob/master/LICENSE.md) reviewed: Sustainable Use License has use/distribution restrictions and enterprise files have separate terms. No n8n source, workflow format, runtime or compatibility is included or claimed. No upstream affiliation. Proprietary OMEGA source and data excluded.

Search focus: workflow automation, durable workflow engine, Python, SQLite, scheduling, idempotency, retries, human-in-the-loop, local-first automation, business process automation, open source. LLM workflow integration is future work.

## GOVIND AI LABS portfolio

Durable local task scheduling, retries and approval gates. One-shot local jobs; recurring schedules and external integrations are future work. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
