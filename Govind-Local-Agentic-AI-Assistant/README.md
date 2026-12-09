# Govind Local Agentic AI Assistant | Ollama, SQLite Memory & Human Approval

**GOVIND AI LABS — Govind Singh Kushwah**

An independent local-first Python assistant prototype that connects to Ollama's local chat API, retains conversation history in SQLite, and proposes a bounded read-only document search for human approval. No mandatory paid API or external Python packages.

## Quick start

Install Python 3.10+ and [Ollama](https://ollama.com/). Download a compatible local model whose license you have reviewed, and start Ollama if it is not already running. The model must support JSON output.

```sh
ollama pull qwen2.5:3b
python assistant.py --model qwen2.5:3b
```

The example model is a suggested starting point, not a tested model in this release. Try `Find policy in the local documents`, inspect the proposed literal search term, and approve or deny it. Type `/exit` to leave. Select a trusted TXT directory using `--docs` and a private database using `--db`. `--clear` deletes logical conversation rows; it is not secure disk erasure.

## Architecture

```mermaid
flowchart LR
 U[User] --> C[Local CLI]
 M[(SQLite conversation history)] --> C
 C --> O[Ollama loopback chat API]
 O --> V[Validate JSON proposal]
 V --> R[Plain reply]
 V --> A{Human approval}
 A -->|Allow| S[Literal TXT search]
 A -->|Deny| D[No execution]
 S --> E[Source and line excerpts]
 R --> M
 D --> M
 E --> C
```

## Implemented features

- Local HTTP chat request with JSON response format, timeout, response size cap, no proxy and no redirects.
- Six most recent conversation turns supplied as context; persistent SQLite history and logical clear operation.
- Exactly two validated model actions: reply and search. Search defaults to denial; approval covers the displayed literal term.
- Read-only search of up to 100 top-level TXT files, excluding symlinks and oversized files; up to five source-linked line excerpts. No arbitrary paths, shell commands, network tools or write tools are exposed to the model.
- Search excerpts are displayed to the operator, not automatically sent back to the model or saved in memory. No autonomous chaining.

## Test evidence — 2026-12-09

```sh
python -m unittest discover -s tests -v
```

Local Linux, Python 3.13.5: 16 tests passed, zero failures or skips. Includes a real loopback HTTP test server implementing the expected API response, not an Ollama model. See TEST_REPORT.txt for the actual test output. Ollama executable was unavailable and port 11434 refused connections; live inference, Windows execution and model quality remain untested.

## Security and limitations

Single-user educational prototype, not a production security boundary. Use trusted directories without concurrent hostile modifications; the symlink check is not race-proof. Local filesystem permissions, process isolation and encryption are not enforced. The database stores plaintext conversations, including any sensitive input; keep it private. Use a truly local installed model and offline Ollama configuration: loopback HTTP and a model-name check alone cannot guarantee Ollama itself does not contact cloud services. Do not store secrets in prompts or commit databases. No voice, GUI, multi-agent collaboration, semantic RAG, autonomous planning or business integrations are implemented. These are possible future extensions, not current features.

## Attribution and license

Original project independently implemented with AI assistance under MIT. [Ollama MIT license](https://github.com/ollama/ollama/blob/main/LICENSE) reviewed 2026-12-09; its source is not copied or bundled. Uses the documented [chat API](https://docs.ollama.com/api/chat) and [JSON output](https://docs.ollama.com/capabilities/structured-outputs). Model weights have separate licenses. No affiliation or endorsement is claimed. Proprietary OMEGA code and data are excluded.

## Contribute

Use synthetic examples, reproduce tests, and submit focused improvements with regression tests. Never submit private prompts or databases.

Search focus: local AI assistant, Ollama, local LLM, agentic AI, Python, SQLite memory, tool approval, human-in-the-loop, document search, privacy-aware local automation.

## GOVIND AI LABS portfolio

Local Ollama chat and approval-gated document search. Optional local model integration; actual Ollama inference remains unverified. Explore related public prototypes and evidence in the [GOVIND AI LABS project directory](../PORTFOLIO.md). Maintained by Govind Singh Kushwah with AI assistance.
