# EH-SBD-2027-V1.0 — SBD-C01

Parent checkpoint: EH-C01 (7e4cdec8e6ac28160ff9a38615030dd92300d256).

Branch: experthub/sbd-c01; implementation head before checkpoint: 5a01d63703d3a57e63d9304d86f0408afd40c30c.

Verified: five role configurations (VP Sales is an original supervisory configuration; four pinned Agency Agents role files were fetched successfully); pinned Paperclip README retrieved; 18/18 pure JavaScript logic assertions passed on the functions used to generate engine.mjs (not a browser or Node test runner run). Synthetic pipeline example: USD 200,000 gross, USD 46,000 weighted. Local-only allowlist; all paid or unknown/external actions denied; human approval remains required. Public synthetic examples only; no secrets or customer data. MIT attribution retained. No additional spending.

Implemented on branch: role reference JSON, local sales workflow engine, browser command center, editable fictional opportunity tracker, local JSON workflow export, Node regression test source, ExpertHub navigation.

Not accepted: CI, browser interaction/mobile/accessibility, public deployment, verified Paperclip import schema and live runtime, real AI execution, centralized server-side budget enforcement, genuine research/proposal generation. JSON is a reference plan, not a Paperclip import. No external outreach is enabled.

Next: review PR and latest main; run regression suite (node --test docs/expert-hub/sales/engine.test.mjs), browser acceptance and existing CI; reconcile concurrency; merge only after verified gates and review. Audit pinned Paperclip import/runtime compatibility without offline installation or paid services; advance other independent online work if blocked. Keep one existing master automation and record next verified checkpoint. Do not publish private commercial code/data or imply a live service.

## SBD-C02 — independent Node acceptance and CI coverage

Manual master cycle: exact PR head `8f4642a34777d5d3e4ae3a2eb191c14d19f9ae3e` source recovered through GitHub connector. Git blob hashes matched engine.mjs `3f4da244f6da2607a3f98c786a66e8b521f2ce87`, engine.test.mjs `53e407eb7af62d9327355e0d03005c48293784c1`, index.html `c15d5c31dbb564f88af17351ff38a7ef8c014a6d`. Node v22.16.0 `node --test engine.test.mjs`: 18 passed, 0 failed, 0 skipped. Browser launch succeeded but localhost navigation was blocked by administrator policy (`ERR_BLOCKED_BY_ADMINISTRATOR`); no browser pass claimed. Added SBD Node and Chromium workflow/export/mobile/label/negative-input tests to existing `test_site.py` in commit `8f5130146d3c8405108642e12e381762dff5a7fb`; new CI acceptance pending. Prior 14/14 regression and 3/3 workflows applied only to earlier head. Main was four commits ahead of previous base, modifying ecosystem, homepage and products pages; PR metadata reported not mergeable at start of cycle. Recheck latest main and exact head, resolve any conflicts without dropping concurrent work, require independent review and passing CI before merge. No paid API, deployment, runtime activation or external outreach. Existing hourly automation preserved; no duplicate task.
