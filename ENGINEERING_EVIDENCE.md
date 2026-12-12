# GOVIND AI LABS — Verified engineering evidence

This public portfolio explores AI workflow orchestration, retrieval, responsible AI, recruitment automation, document intelligence and enterprise business processes through AI-assisted educational prototypes. The evidence below is a dated snapshot, not a claim of production certification or autonomous AI capability.

## Verified GitHub Actions — 2026-12-09

All 24 linked workflow runs were checked for completed/success status. Regression suites exercise project-specific behavior, including synthetic and mocked integrations. Dependency audits generate CycloneDX SBOMs. Source security checks use Bandit and Gitleaks, with redacted summaries and a documented high-severity/high-confidence gate.

| Public repository | Regression | Dependency audit and SBOM | SAST and secret scan |
| --- | --- | --- | --- |
| [AgentForge-AI](https://github.com/Govind-Singh999/AgentForge-AI) | [Passed](https://github.com/Govind-Singh999/AgentForge-AI/actions/runs/48412269098) | [Passed](https://github.com/Govind-Singh999/AgentForge-AI/actions/runs/48412269131) | [Passed](https://github.com/Govind-Singh999/AgentForge-AI/actions/runs/48412269147) |
| [Enterprise-RAG-Engine](https://github.com/Govind-Singh999/Enterprise-RAG-Engine) | [Passed](https://github.com/Govind-Singh999/Enterprise-RAG-Engine/actions/runs/48407587853) | [Passed](https://github.com/Govind-Singh999/Enterprise-RAG-Engine/actions/runs/48407588000) | [Passed](https://github.com/Govind-Singh999/Enterprise-RAG-Engine/actions/runs/48407587886) |
| [GIF-10-AI-Governance-Framework](https://github.com/Govind-Singh999/GIF-10-AI-Governance-Framework) | [Passed](https://github.com/Govind-Singh999/GIF-10-AI-Governance-Framework/actions/runs/48407599585) | [Passed](https://github.com/Govind-Singh999/GIF-10-AI-Governance-Framework/actions/runs/48407599488) | [Passed](https://github.com/Govind-Singh999/GIF-10-AI-Governance-Framework/actions/runs/48407599539) |
| [AI-Energy-Intelligence](https://github.com/Govind-Singh999/AI-Energy-Intelligence) | [Passed](https://github.com/Govind-Singh999/AI-Energy-Intelligence/actions/runs/48406082562) | [Passed](https://github.com/Govind-Singh999/AI-Energy-Intelligence/actions/runs/48406082709) | [Passed](https://github.com/Govind-Singh999/AI-Energy-Intelligence/actions/runs/48406082613) |
| [AI-Governance-Lab](https://github.com/Govind-Singh999/AI-Governance-Lab) | [Passed](https://github.com/Govind-Singh999/AI-Governance-Lab/actions/runs/48406108151) | [Passed](https://github.com/Govind-Singh999/AI-Governance-Lab/actions/runs/48406108181) | [Passed](https://github.com/Govind-Singh999/AI-Governance-Lab/actions/runs/48406108188) |
| [Govind-AI-Recruitment-Agent](https://github.com/Govind-Singh999/Govind-AI-Recruitment-Agent) | [Passed](https://github.com/Govind-Singh999/Govind-AI-Recruitment-Agent/actions/runs/48406120271) | [Passed](https://github.com/Govind-Singh999/Govind-AI-Recruitment-Agent/actions/runs/48406120194) | [Passed](https://github.com/Govind-Singh999/Govind-AI-Recruitment-Agent/actions/runs/48406120364) |
| [Resume-Parser-with-GUI-and-CSV-Export](https://github.com/Govind-Singh999/Resume-Parser-with-GUI-and-CSV-Export) | [Passed](https://github.com/Govind-Singh999/Resume-Parser-with-GUI-and-CSV-Export/actions/runs/48406150386) | [Passed](https://github.com/Govind-Singh999/Resume-Parser-with-GUI-and-CSV-Export/actions/runs/48406150604) | [Passed](https://github.com/Govind-Singh999/Resume-Parser-with-GUI-and-CSV-Export/actions/runs/48406150571) |
| [E-mail-Verifier](https://github.com/Govind-Singh999/E-mail-Verifier) | [Passed](https://github.com/Govind-Singh999/E-mail-Verifier/actions/runs/48406058489) | [Passed](https://github.com/Govind-Singh999/E-mail-Verifier/actions/runs/48406058482) | [Passed](https://github.com/Govind-Singh999/E-mail-Verifier/actions/runs/48406058492) |

## Selected reviewed fixes

- [Resume CSV export safety](https://github.com/Govind-Singh999/Resume-Parser-with-GUI-and-CSV-Export/pull/2): formula-like input neutralization with eight added regression cases; 13 tests passed in the wrapper test suite.
- [RAG document ingestion](https://github.com/Govind-Singh999/Enterprise-RAG-Engine/pull/3): regular-file validation, with directory and named-pipe regression cases; 16 tests passed. Concurrent filesystem replacement remains outside this fix.
- [AgentForge source-security rollout](https://github.com/Govind-Singh999/AgentForge-AI/pull/2): scanning enabled following review of a synthetic noncredential false positive; a narrowly scoped historical exception remains. The configured gate does not eliminate all SAST findings.

## Contribute

Start with the [project directory](PORTFOLIO.md) and [contribution guide](CONTRIBUTING.md). Reproducible issues, focused patches and independent review are welcome. Use synthetic fixtures, preserve attribution and never upload sensitive records or credentials. Stars and follows are optional; useful feedback is more valuable than vanity metrics.

## Limits

Results apply to the linked commits and test environments. Passing scans cannot prove an absence of vulnerabilities. Live-model compatibility, production integrations, hiring validity, ROI and search ranking are not established by these workflows. No private project is included. This page documents maintenance of owned projects, not contributions to third-party repositories.
