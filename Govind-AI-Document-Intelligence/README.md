# Govind AI Document Intelligence | PDF & DOCX Evidence Search

**GOVIND AI LABS — Govind Singh Kushwah**

An original local-first document intelligence prototype for extracting text, locating evidence and checking citations in trusted PDF and Word documents. No paid API, LLM, or model download is required. Uses lexical matching, not semantic AI.

## Quick start

Python 3.10+; create a virtual environment and install:

```sh
python -m pip install -r requirements.txt
python document_intelligence.py "audit retention" policy.pdf procedure.docx --top-k 3
```

Supply your own authorized local files. To generate fictional documents in a temporary directory and run the reproducible benchmark:

```sh
python -m pip install -r requirements-dev.txt
python demo.py
python -m unittest discover -s tests -v
```

## Architecture

```mermaid
flowchart LR
 A[Trusted PDF or DOCX] --> B[Extract pages, paragraphs and table cells]
 B --> C[Lexical evidence search]
 C --> D[Source, locator, line, excerpt and SHA-256]
 D --> E[Re-extract original file to verify citation]
```

PDF citations use one-based page numbers; DOCX citations use one-based top-level paragraph or table/row/cell positions, not rendered page numbers. Lines are relative to extracted text. Results carry document and excerpt SHA-256 hashes. The `verify(path, citation)` function re-extracts the caller-selected original file and checks identity, location and exact text. It checks integrity, not factual truth or semantic relevance.

## Validation — 2026-12-09

Linux, Python 3.13.5: 13 unit and integration tests passed. Actual PDF and DOCX files are generated in tests. Four answerable synthetic queries returned the expected top-1 location and passed citation verification; two unrelated queries abstained. See TEST_REPORT.txt and benchmark-results.json. The benchmark is a tiny authored development fixture, not enterprise accuracy or an independent held-out evaluation.

## License and attribution

Original implementation with AI assistance, MIT. [pypdf](https://github.com/py-pdf/pypdf/blob/main/LICENSE) BSD-3-Clause and [python-docx](https://github.com/python-openxml/python-docx/blob/master/LICENSE) MIT license files reviewed; ReportLab (BSD, installed package metadata) generates test PDFs only. Dependencies are installed separately, not bundled. Versions are pinned for direct dependencies, not the entire environment. No upstream source copied; no affiliation claimed. Docling is not integrated. Proprietary OMEGA code and data are excluded.

## Limitations and responsible use

Use trusted local documents only. This is not a parser sandbox. File size, page count, encrypted PDF and DOCX ZIP expansion checks provide partial guardrails; decompression bombs, malformed files, symlink races, and resource exhaustion are not comprehensively addressed. No OCR, scanned-page recognition, layout reconstruction, nested tables, headers/footers, semantic embeddings, LLM generation, authentication or Windows testing. Extraction order and text quality can vary. No persistent database or external communication. Do not publish private source documents or excerpts. Future work: OCR, richer layout extraction, broader retrieval evaluation and isolated parsing.

## Contribute

Reproduce the tests, use fictional documents and submit focused fixes with regression coverage.

Search focus: document intelligence, PDF extraction, DOCX parser, document search, citation verification, evidence retrieval, Python, pypdf, python-docx, local AI, RAG foundations, open source.

## GOVIND AI LABS portfolio

PDF and DOCX extraction with source-linked evidence. Text extraction and citation verification; OCR and semantic inference are not implemented. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
