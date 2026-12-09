# Contributing to GOVIND AI LABS

Thank you for considering a contribution. This is a public portfolio of AI-assisted learning prototypes, with original project code, synthetic examples and documented limitations. Contributions should improve reproducibility, correctness, accessibility, documentation or safety rather than inflate activity metrics.

## Find a project
Start with [the project directory](PORTFOLIO.md). Each project's README describes what actually works, the test command and outstanding limitations. For nested projects, change into that project directory before running tests. For the root workflow prototype, run `python -m unittest discover -s tests -v` from the repository root. Read project-specific dependencies and use an isolated environment.

## Good first contributions
- Add a synthetic regression fixture for a documented edge case, such as a negated skill mention, ambiguous RFP deadline or interrupted workflow.
- Improve setup instructions after reproducing an installation problem, with operating system and dependency versions.
- Improve accessibility or navigation of the static portfolio website in `docs/`.
- Propose a small testable safety improvement to authorization, input validation or evidence checking.

These are suggestions, not assigned issues or verified bounty opportunities. Discuss larger changes before implementing them.

## Submit a focused change
1. Check existing issues and select the relevant project.
2. Reproduce the issue using fictional or authorized non-sensitive data.
3. Make a focused patch, preserve existing features and add a regression test.
4. Run the relevant tests; report the exact command, environment, results and any skipped or unavailable integration.
5. Open a pull request explaining the problem, observed before/after behavior and remaining limitations.

Review the applicable LICENSE and preserve third-party attribution. Do not include copied code without permission, confidential material, candidate records, credentials, customer data or private project source. Do not claim untested functionality, production security, hiring validity or business ROI.

## Security and collaboration
For suspected security vulnerabilities, avoid publishing exploitable details or sensitive records in a public issue. Use a minimal synthetic description and coordinate with the maintainer before sharing sensitive details. No automated solicitation, reciprocal-star schemes or mass promotional issues.

[Project directory](PORTFOLIO.md) · [Maintainer introduction](PROFILE.md)
