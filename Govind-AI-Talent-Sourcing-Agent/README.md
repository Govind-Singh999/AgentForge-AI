# Govind AI Talent Sourcing Agent | Boolean Search & Industry Taxonomy

**GOVIND AI LABS — Govind Singh Kushwah**

Original local-first Python prototype for recruiter-reviewed Boolean sourcing plans. Configurable industry keywords, peer-company lists, related technical search terms, job titles and location phrases generate four query strategies. No paid API, LLM, external package, candidate collection or outreach is required.

## Quick start (Python 3.10+)

```sh
python sourcing.py examples/request.json examples/taxonomy.json
python -m unittest discover -s tests -v
```

Inspect the four generated queries and copy the displayed SHA-256. To record an approval for manual use, run the same command with `--approve-hash HASH --reviewer reviewer1`, replacing HASH with the displayed value. The reviewer label is not authenticated. The hash binds approval to the current plan, not to a verified identity or authorization. No search is actually sent.

## Architecture

```mermaid
flowchart LR
 A[Structured sourcing request] --> B[Validated taxonomy]
 B --> C[AND skill groups / OR alternatives]
 C --> D[Broad, domain, peer and combined queries]
 D --> E[Review and SHA-256 approval]
 E --> F[Manual authorized search]
```

Every term is quoted; alternatives within a group use OR, mandatory skill groups use AND. The broad strategy omits domain and peer constraints; domain and peer strategies add one group; combined adds both. Location is an optional literal phrase group. All queries are previewed before optional approval. The example taxonomy covers banking and healthcare; peer-company names are fictional. Supply your own reviewed taxonomy for other industries and real companies. Related skill terms broaden discovery and are not proof of equivalent skills or experience.

## Validation

Executed on Linux, Python 3.13.5: 17 tests passed, zero failures or skips. CLI preview and approval were also executed successfully. See TEST_REPORT.txt and examples/preview.json. Tests cover grouping, deduplication, validation, injection-like input rejection, location and strategy separation, and rejection of changed plans. Search result quality and external platform syntax have not been validated.

## Responsible use and limitations

Use manual queries only in authorized search tools, subject to their terms and applicable privacy and employment obligations. Platform Boolean syntax and query length limits differ; adapt after review. Company terms can appear anywhere in a profile and are not proof of employer history. Location phrases do not resolve geography or residency; technical mentions do not verify proficiency. No scraping, candidate database, ranking, protected-trait filters, automated hiring decisions or messages. The small example taxonomy is not exhaustive, current competitor research, or a verified market map. This is a deterministic sourcing planner, not an autonomous AI agent. Windows, actual recruiter-platform execution, and production security remain untested.

## License and attribution

Original implementation with AI assistance, MIT. Uses Python standard-library modules under the [Python distribution license](https://github.com/python/cpython/blob/main/LICENSE). No third-party source or model weights copied or bundled. No affiliation claimed. Proprietary OMEGA source, business data and credentials excluded.

Search focus: talent sourcing, Boolean search generator, recruitment automation, technical skill taxonomy, industry keywords, competitor research workflow, IT staffing, Python, local-first, human-in-the-loop, open source. AI-powered taxonomy expansion is future work.

## GOVIND AI LABS portfolio

Configurable Boolean talent search and industry taxonomy. Manual query planning only; peer companies in fixtures are fictional. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
