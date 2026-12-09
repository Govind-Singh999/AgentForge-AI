# Govind AI Resume Matcher ATS | Explainable Skill Evidence & Human Review

**GOVIND AI LABS — Govind Singh Kushwah**

An independently developed, offline Python prototype for evidence-linked resume review and persistent ATS review records. It uses only synthetic technical evidence and does not rank candidates or recommend hiring decisions. No paid API, external Python package or model is required.

## Quick start (Python 3.10+)

```sh
python matcher.py inspect examples/demo.json
python matcher.py benchmark examples/benchmark.json
python matcher.py add examples/demo.json review.db
python matcher.py get review.db 1
python matcher.py review review.db 1 operator
python -m unittest discover -s tests -v
```

Use the returned record ID instead of 1 when reusing a database. `review` records that an operator reviewed the evidence, not a hiring outcome. The reviewer label is not authenticated.

## Architecture

```mermaid
flowchart LR
 J[Explicit job skills] --> V[Validate requirements]
 C[Synthetic technical evidence] --> M[Alias and context matching]
 V --> M
 M --> E[Line-linked evidence and context flags]
 E --> D[(SQLite review record)]
 D --> H[Human reviewer]
 H --> R[Record review completion]
```

Each required or preferred skill receives one of four evidence states: mention, negation_context, mixed_context or not_found. Exact line numbers and excerpts support inspection. These are textual signals, not verified skills or proficiency. Absence of a mention is not proof of absence of a skill. No score, ranking, rejection, contact or external action is produced.

## Reproducible validation — 2026-12-09

Linux, Python 3.13.5: 18 unit tests passed in a fresh portfolio regression, zero failures. The CLI inspect, add and review commands were executed using a temporary SQLite database. Six synthetic benchmark cases, 11 skill-state labels, 11 correct (100% agreement on this tiny fixture). See TEST_REPORT.txt and examples/benchmark-results.json. The previously documented contrasting-clause negation error was fixed; clause-level heuristics still cannot resolve full linguistic context. The small authored dataset is not a held-out benchmark, hiring accuracy measure or fairness certification.

## Limitations and responsible use

Synthetic data only. The ID check is not a privacy scanner. The heuristic uses a small fixed skill vocabulary and clause-level negation indicators; it cannot resolve full linguistic context, verify experience or infer suitability. SQLite stores plaintext excerpts. Keep local databases out of version control. No PDF/DOCX extraction, LLM embeddings, production ATS integration, authentication or fairness validation is provided. Do not use this prototype to make employment decisions. Future work: clause-aware evidence, broader evaluation, document ingestion and independently reviewed privacy controls.

## License and attribution

Original implementation with AI assistance, MIT license. The upstream [Resume Matcher](https://github.com/srbhr/Resume-Matcher/blob/main/LICENSE) and [Sentence Transformers](https://github.com/huggingface/sentence-transformers/blob/main/LICENSE) Apache-2.0 license files were reviewed on 2026-12-09. These are related ecosystems, not bundled or imported dependencies. No upstream code was copied and no affiliation is claimed. Future integration requires dependency and notice review. Proprietary OMEGA source code and data are excluded.

## Contribute

Use synthetic test cases, reproduce the benchmark and propose focused improvements with regression tests. Do not submit real resumes or private employer data.

Search focus: resume matcher, ATS, recruitment automation, explainable AI, skill matching, evidence provenance, Python, SQLite, human-in-the-loop, technical skill review. Semantic AI matching is a future extension.

## GOVIND AI LABS portfolio

Explainable technical skill evidence and local review tracking. Lexical skill evidence, not hiring decisions or validated candidate scoring. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
