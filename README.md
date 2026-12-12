# AgentForge-AI | Durable AI Workflow Orchestration & Human Approval

**GOVIND AI LABS — Govind Singh Kushwah**

[Explore all 15 public project tracks](PORTFOLIO.md) · [Maintainer profile](PROFILE.md) · [Verified engineering evidence](ENGINEERING_EVIDENCE.md)

A dependency-aware agent workflow prototype with bounded retries, audit trails and human approval gates.

```mermaid
flowchart LR
 A[Goal and task DAG] --> B[Validate graph]
 B --> C[Scheduler]
 C --> D[Registered tools]
 D --> E[Results and audit log]
 C --> F{Approval required?}
 F -->|Not granted| G[Block task and dependents]
 F -->|Granted| D
```

## Quick start
```sh
python agentforge.py
python agentforge.py --approve publish
```
The example produces a synthetic consulting brief. The publish task returns a local draft-ready result, not an external action. Tasks are manually defined and sequential; failed dependency tasks block downstream work. Retries require idempotent tools.

## Optional model-backed drafting
Set AI_CHAT_URL to a trusted chat-completions-compatible endpoint, AI_MODEL to the model name and AI_API_KEY if needed. Run `python agentforge.py --model`. Only synthetic context is sent. Keep keys in environment variables; never commit secrets. Live model compatibility and output quality have not been tested. No model text is executed as code.

The original runner remains available. The separate durable runner below adds parallel execution and persistent approval records. Automated planning and tool isolation remain future work.

## Project status
AI-assisted educational portfolio prototype; synthetic examples only. Review and adapt before claiming expertise. Not production-ready. Python 3.10+, standard library only.
Run tests from this project folder: `python -m unittest discover -s tests -v`.

## Reproducible evaluation

Run the default demo to observe approval_required and the approved demo to observe the local draft-ready result. Run the supplied unit tests. Benchmark dependency blocking, retry behavior, approval denial and task success on synthetic DAGs; record the commit, Python version and observed results. The current scheduler is sequential, uses in-memory audit entries and is not a sandbox or autonomous planner. No fresh test or live model run was performed in this documentation review.

## Durable orchestration upgrade

The additive `durable.py` module provides a SQLite-backed, single-coordinator DAG runner for trusted registered Python tools. Independent tasks run in bounded parallel waves; agent names identify roles, not independent LLMs. Results, attempts, approval decisions and audit events persist across process restarts.

```mermaid
flowchart TD
 A[Explicit job DAG] --> B[Validate and persist plan]
 B --> C[Find ready jobs]
 C --> D{Approval needed}
 D -->|Pending| E[Persist waiting state]
 D -->|Allowed or not needed| F[Bounded worker pool]
 F --> G[Persist result and audit]
 G --> C
 E --> H[Operator decision]
 H --> C
```

### Local synthetic demonstration

Run this from the repository root using Python 3.10+ (standard library only).

```python
from durable import Engine, Job

jobs = [
    Job("research", "facts", "researcher"),
    Job("risk", "risks", "reviewer"),
    Job("brief", "merge", "writer", ("research", "risk"), approval=True),
]
tools = {
    "facts": lambda _: "Synthetic customer requires search",
    "risks": lambda _: "Privacy review required",
    "merge": lambda ctx: ctx,
}
engine = Engine("demo.db", jobs, tools, workers=2)
try:
    print(engine.run())  # brief waits for approval on a fresh DB
    if engine.snapshot()["brief"]["state"] == "waiting":
        engine.decide("brief", True, "local-operator")
    print(engine.run())
finally:
    engine.close()
```

Reuse the same database with the identical plan to resume completed work without repeating it. After interruption, call `recover()` only when the old coordinator and tools are confirmed stopped. Interrupted or failed non-replay-safe tools enter an uncertain state, blocking dependent jobs; reconcile their effects outside the engine. Only explicitly replay-safe jobs can retry, within the configured budget.

### Validation evidence (2026-12-09)

Executed locally in Linux, Python 3.13.5: `python -m unittest discover -s tests -v` — 14 passed (5 original tests and 9 new tests). Original source and tests were checked against their repository Git blob hashes; the new tested files were likewise matched to uploaded blob hashes. Tests cover approval persistence and rejection, parallel execution, dependency blocking, retry limits and recovery, plan mismatch and invalid DAGs. Recovery is tested via an injected interrupted state, not an actual process kill. No live model, production integration or business ROI benchmark was run.

### Safety boundaries

Use one trusted coordinator per database; no multi-process lease enforcement, tool sandbox, identity authentication, tamper-proof logging, hard timeout or exactly-once external effects. The caller must supply trusted thread-safe tools and honest replay-safe declarations; tool implementation versions are not bound to the stored plan. Actor labels are not authenticated. Approval applies to the stored task in this local prototype. Do not use this to authorize real external actions without independent policy enforcement. The database contains plaintext results; keep it outside public repositories, restrict filesystem access and use synthetic data. No proprietary OMEGA code is part of this upgrade.

The original in-memory runner and tests are unchanged. The durable API is opt-in.

### Portfolio regression security fix — 2026-12-09

17 root workflow tests passed in a fresh Linux / Python 3.13.5 run. Optional model drafting refuses redirects and disables environment proxies; stricter URL checks reject embedded credentials. A synthetic two-origin loopback regression verifies that the redirected server receives no request. The direct model HTTP contract was tested with a synthetic server, not a live LLM. A trusted endpoint and external network restrictions remain necessary.

## License and attribution

The original AI-assisted portfolio implementation maintained by GOVIND AI LABS (Govind Singh Kushwah) is distributed under the [MIT License](LICENSE). Copyright (c) 2026 Govind Singh Kushwah, to the extent copyright is held in the original material. This license does not relicense third-party components, model weights, external services, or separately licensed materials. Each nested project retains its own LICENSE and attribution notices. The root license covers the original root workflow implementation, tests, and authored documentation and examples; no proprietary OMEGA material is included.

License added 2026-12-09 following the repository owner's request, review of available ownership metadata and commit history, and inspection of original source imports and notices. This provenance review is not an independent legal copyright determination. Preserve all applicable third-party notices.

## Contribute

[Contribution guide](CONTRIBUTING.md) — reproducible bugs, focused improvements and synthetic regression tests are welcome. See the issue and pull request templates for submission requirements.


## Offline model usage budget estimator

Independent standard-library estimator for token-based costs from operator-supplied hypothetical USD rates per million tokens. Cached tokens are a subset of total input tokens. Decimal arithmetic aggregates by model and compares the unrounded estimate to the budget. Reports are not invoices, runtime enforcement or live pricing. No provider calls, subscriptions, taxes, discounts, image/audio units or provider-specific billing rules. Use fictional inputs only.

```sh
python usage_budget.py examples/model-usage-budget.json
python -m pytest -q tests/test_usage_budget.py
```

Local Python 3.13.5: 15 unit tests passed; the fictional example returned $4.625 against $5. Research references: [Ollama](https://github.com/ollama/ollama) (MIT) and [CrewAI](https://github.com/crewAIInc/crewAI) (MIT); root licenses previously reviewed. This adjacent cost-planning utility does not modify or bundle either runtime, upstream models, code, pricing or data. Original contribution uses the existing MIT license.
