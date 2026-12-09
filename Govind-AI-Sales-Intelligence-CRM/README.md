# Govind AI Sales Intelligence CRM | Local Sales Pipeline & Follow-Up Tracking

**GOVIND AI LABS — Govind Singh Kushwah**

Independent local-first Python and SQLite CRM prototype for synthetic B2B lead management, sales opportunities, review-controlled pipeline stages and due follow-up tasks. No paid API, external Python dependencies or LLM. No external messaging or automatic outreach.

## Quick start (Python 3.10+)

```sh
python crm.py lead "Fictional Cedar LLC"
python crm.py opportunity 1 "Synthetic staffing project" 1250000
python crm.py propose 1 qualified
python crm.py approve 1 operator
python crm.py followup 1 "2027-01-05T10:00:00-05:00" "Review proposal"
python crm.py due "2027-01-05T15:00:00+00:00"
python crm.py pipeline
python -m unittest discover -s tests -v
```

Use returned IDs rather than assuming 1 in a reused database. Amounts are integer USD cents (1250000 = $12,500). `--db` before the subcommand selects a local database. `deny REVIEW REVIEWER` rejects a pending stage change, and `complete ID` marks a follow-up complete. Due tasks are queried explicitly, not sent or scheduled by a background service.

## Architecture

```mermaid
flowchart LR
 A[Lead and opportunity intake] --> B[Normalized duplicate checks]
 B --> C[(SQLite CRM)]
 C --> D[Stage change proposal]
 D --> E{Human review}
 E -->|Approve| C
 E -->|Deny| F[Decision recorded]
 C --> G[Pipeline totals and due follow-ups]
```

Stages: new, qualified, proposal, negotiation, won, lost. Forward transitions or loss require a recorded human decision. Won/lost are terminal. One pending review per opportunity; transactions guard stage changes. Lead names are whitespace-normalized and casefolded; opportunities deduplicate within a lead by normalized title, with conflicting amounts rejected. Follow-ups deduplicate by opportunity, exact normalized task and UTC due time. Dates require explicit offsets; pipeline sums are unweighted, not forecasts.

## Verification

16 unit/integration tests passed on Linux / Python 3.13.5. Actual CLI demonstration used a temporary database and generated examples/due.json and examples/pipeline.json. See TEST_REPORT.txt. Tests cover duplicate and conflicting input, approval, denial, stage validation, database reopening, due-time conversion, completion and monetary totals.

## Limitations

Synthetic business data only. Reviewer labels are not authenticated. Local plaintext SQLite is not encrypted. Name matching does not resolve corporate identities, aliases or subsidiaries. Follow-up times have second precision; no notifications, recurring tasks, CRM integrations, contact enrichment, automated prospecting, AI predictions, revenue forecasting, or Windows validation. No production security, concurrency stress or disaster recovery certification. Do not commit real business records, credentials or databases.

## License and attribution

Original implementation with AI assistance, MIT. Python standard library and SQLite (public domain core) are supplied by the Python runtime. No third-party CRM code copied or bundled. Proprietary OMEGA source, data and credentials excluded.

Search focus: sales intelligence CRM, B2B lead management, opportunity tracking, sales pipeline, follow-up scheduling, human-in-the-loop, duplicate detection, Python, SQLite, local-first, open source. AI-assisted sales analysis is future work.

## GOVIND AI LABS portfolio

Local B2B lead management and sales pipeline tracking. Due task retrieval is implemented; notifications and AI forecasting are not. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
