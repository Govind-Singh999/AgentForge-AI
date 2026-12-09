# Govind AI Recruitment Agent | Explainable Resume Matching & Boolean Sourcing

**GOVIND AI LABS — Govind Singh Kushwah**

An original, offline recruitment workflow prototype for IT staffing, human-reviewed skill evidence and Boolean sourcing. Python 3.10+, standard library only; no paid API, no scraping and no external actions.

## Quick start

```sh
python recruitment.py demo examples/demo.json
python recruitment.py benchmark examples/benchmark.json
python -m unittest discover -s tests -v
```

## Architecture

```mermaid
flowchart LR
 A[Structured job requirements] --> B[Skill validation]
 B --> C[Boolean sourcing query]
 B --> D[Technical evidence review]
 E[Synthetic candidate profiles] --> D
 D --> F[Mandatory and preferred mentions]
 C --> G[Human reviewer]
 F --> G
```

The input requires explicit mandatory and preferred skills from a small supported vocabulary. The review stage reports textual mentions and missing mentions, preserving candidate input order. All results require human review. No candidate score, automated rejection, recommendation, real contact data, or outreach is generated. The synthetic ID restriction is not a privacy scanner.

## Reproducible evidence — 2026-12-09

Local Linux / Python 3.13.5: 17 unit tests passed in the portfolio regression. Six synthetic benchmark cases, 11 expected skill labels, 11 correct (100% on this tiny fixture). Clause-level negation filtering corrects the previously documented 'No AWS experience' example. It can still miss complex negation or suppress valid mentions in the same clause. This benchmark measures agreement with manually authored labels on a tiny development fixture, not actual candidate suitability, hiring accuracy or fairness. No live model, ATS, resume-file parser or autonomous agents are implemented. Workflow stages are deterministic, not independent LLM agents. Do not use as a hiring decision system.

## Roadmap

More robust negation and context recognition; broader held-out synthetic tests; evidence provenance; privacy and fairness evaluation; optional local LLM integration; human-approved ATS connector. These are future features, not existing functionality.

## Related open-source ecosystems and attribution

- [CrewAI](https://github.com/crewAIInc/crewAI/blob/main/LICENSE) — MIT, crewAI, Inc.
- [LangGraph](https://github.com/langchain-ai/langgraph/blob/main/LICENSE) — MIT, LangChain, Inc.
- [Hiring Agent](https://github.com/interviewstreet/hiring-agent/blob/main/LICENSE) — MIT, HackerRank.
- [Resume Matcher](https://github.com/srbhr/Resume-Matcher/blob/main/LICENSE) — Apache-2.0.

License files reviewed 2026-12-09. These projects were evaluated as potential future ecosystem integrations. No upstream source code or dependencies are copied or bundled in this release; no affiliation or endorsement is claimed. Any future integration requires dependency and notice review. This project is independently implemented with AI assistance. Proprietary OMEGA code and business data are excluded.

## Contribute

Reproduce the tests, propose a focused improvement, and add synthetic fixtures. Do not submit real resumes, personal information, credentials or employer data. See LICENSE for this project's original code.

**Search focus:** AI recruitment agent, recruitment automation, resume matching, Boolean search, talent sourcing, skill gap analysis, human-in-the-loop, Python, local AI. Agentic AI and ATS integration are roadmap topics.
