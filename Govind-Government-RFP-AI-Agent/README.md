# Govind Government RFP AI Agent | Procurement Compliance & Deadline Evidence

**GOVIND AI LABS — Govind Singh Kushwah**

Independent Python prototype for reviewing authorized government RFP text and SAM.gov public opportunity metadata. No LLM, third-party Python package or mandatory paid API. All output is advisory evidence for human review, not a bid recommendation or legal determination.

## Quick start (Python 3.10+)

```sh
python rfp.py review examples/rfp.txt --source https://example.com/synthetic-rfp
python rfp.py notices examples/notices.json
python -m unittest discover -s tests -v
```

All examples are fictional; example notice links are placeholders, not live opportunities. To review a real solicitation, save authorized UTF-8 text locally, preserve its original official link, and pass the file and link to `review`. The supplied URL is an operator declaration and is not authenticated by the parser.

Optional live metadata retrieval uses the [GSA SAM.gov Get Opportunities Public API](https://open.gsa.gov/api/get-opportunities-public-api/). Obtain your own public API key and configure `SAM_API_KEY` in your local environment without committing or printing it. Run `python rfp.py collect 2026-12-01 2026-12-09 --authorized` with a relevant date window. The adapter requests at most 100 records on the first page and does not fetch attachments or descriptions. No live API key was used in testing. Respect the API limits and source terms.

## Architecture

```mermaid
flowchart LR
 A[Authorized RFP text] --> B[Clause and deadline extraction]
 C[SAM public notice metadata] --> D[Notice links and deadline parsing]
 B --> E[Line evidence and file digest]
 E --> F[Amendment and conflict flags]
 D --> G[Human review]
 F --> G
```

The lexical extractor finds lines containing must, required, shall or mandatory, and labeled response deadlines. Only explicit ISO timestamps with an offset are normalized to UTC. Missing offsets or invalid dates are flagged rather than guessed. Multiple different parsed deadlines trigger a conflict; amendments are flagged, never automatically assumed to supersede another notice. `verify(path, evidence)` checks file digest, line number and exact excerpt, not URL authenticity or legal truth. All reports require human review; no approval record, automated compliance decision or submission is implemented.

## Validation

15 automated tests passed on Linux / Python 3.13.5. See TEST_REPORT.txt. The synthetic text fixture has two requirement lines, two conflicting deadlines and one amendment flag. `examples/review-results.json` is the actual CLI output. SAM API request/response contract and secret-redacted errors are mocked; live external access is not verified.

## Limitations and responsible use

Text and JSON only, no PDF/DOCX parsing, OCR, natural-language date resolution, semantic analysis, clause hierarchy, recurring monitoring or attachment ingestion. Keyword matching can miss obligations or misclassify negated statements; unparsed deadlines may hide conflicts. The API adapter retrieves only one page, not all opportunities or amendment history. The official portal, full solicitation, amendments and agency instructions control. Verify deadlines and eligibility manually. Do not share private bids or API keys. No production security audit or Windows testing. The program does not submit bids or communicate with agencies.

## License and attribution

Original implementation with AI assistance, MIT. Uses the Python standard library and documented GSA public API schema; no upstream code or data copied. No affiliation with SAM.gov or GSA. Proprietary OMEGA source, data and credentials excluded.

Search focus: government RFP AI agent, procurement automation, SAM.gov, public sector contracting, solicitation review, compliance checklist, amendment tracking, deadline detection, evidence verification, Python, local-first, human-in-the-loop. Generative AI is future work.

## GOVIND AI LABS portfolio

Procurement compliance evidence and deadline review. SAM.gov API contract tested with mocks; no live retrieval or bid submission. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
