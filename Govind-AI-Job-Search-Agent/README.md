# Govind AI Job Search Agent | Public Job Feeds, Deduplication & Skill Filters

**GOVIND AI LABS — Govind Singh Kushwah**

Original Python job discovery prototype using the documented Greenhouse public Job Board API. Searches operator-selected company boards, removes duplicate posting IDs, filters location/title/skills, and preserves original job links. No LLM, paid API, or third-party Python package is required.

## Run locally

Python 3.10+; try the fictional fixture:

```sh
python job_search.py --board synthetic --fixture examples/jobs.json --location "Salt Lake City, UT" --skill Java --skill AWS
python -m unittest discover -s tests -v
```

For authorized public boards, replace BOARD_TOKEN with the actual token:

```sh
python job_search.py --board BOARD_TOKEN --authorized --skill Python
```

Repeat `--board` for multiple companies and `--skill` for all required search terms. `--authorized` is an operator declaration, not proof of permission. The CLI only retrieves the fixed HTTPS API endpoint; no arbitrary endpoint, authentication, application, scraping behind login, or automated outreach.

## Design

```mermaid
flowchart LR
 A[Authorized board tokens] --> B[Read-only API retrieval]
 B --> C[Normalize posting records]
 C --> D[Board and posting ID deduplication]
 D --> E[Location, title and skill filters]
 E --> F[Original links and JSON results]
```

Conflicting duplicates are reported and the first record retained; distinct boards are not merged. Filters are literal, case-insensitive bounded phrases, not geographic resolution or semantic AI. Java does not match JavaScript. Job descriptions are processed locally but omitted from CLI output. The API's updated_at field is not a verified posting date; retrieved_at is local capture time. Links are preserved, not independently checked for availability.

## Verified tests — 2026-12-09

Linux, Python 3.13.5: 14 tests passed. Real loopback HTTP JSON and redirect handling, mocked Greenhouse endpoint contract, synthetic duplicate and filtering cases. The CLI fixture contains five raw records, one prospect excluded, four eligible rows, three unique posts and one Salt Lake City Java + AWS match. See TEST_REPORT.txt. No actual external Greenhouse retrieval, Windows run, or live board coverage tested.

## Safety and limitations

Use only boards you have permission to access and respect source terms and rate limits. Public availability alone is not permission. No bulk scraping, private portal access, applicant processing or candidate ranking. One request per unique board per run; no retry, persistence, automatic discovery, schedule or pagination implemented. A failed board aborts the command. Cross-board duplicates, skill negation, synonyms and multi-location interpretation remain unresolved. This is a deterministic job discovery prototype, not an autonomous AI agent.

## Attribution and license

Independent implementation with AI assistance, MIT. Uses Python standard library. [Greenhouse Job Board API documentation](https://docs.greenhouse.io/job-board) describes public GET access; no affiliation claimed. [JobSpy](https://github.com/speedyapply/JobSpy/blob/main/LICENSE) MIT license (Cullen Watson) reviewed 2026-12-09; not imported or bundled. No upstream source copied. Proprietary OMEGA code, data and credentials excluded.

Search focus: job search agent, job discovery, Greenhouse API, public job boards, recruitment automation, deduplication, skill filters, location search, Python, local-first, open source. LLM and multi-provider integration are future extensions.

## GOVIND AI LABS portfolio

Public job-board feed normalization and deduplication. Greenhouse adapter live retrieval remains unverified. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
