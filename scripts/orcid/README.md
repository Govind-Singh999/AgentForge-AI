# ORCID owner verification (one-time)
The public profile remains explicitly self-provided until a successful, reviewed production ORCID OAuth exchange. No public status is changed by this workflow. This is for the site owner, not a general login or scientific certification.

## Owner steps (after review, merge and Pages deployment)
1. Confirm the registered redirect exactly matches https://govind-singh999.github.io/AgentForge-AI/network/personal/ and the existing ORCID_CLIENT_SECRET repository secret is current.
2. Open that page in one browser tab. Click Authenticate with ORCID, sign in to ORCID, and authorize read-only authentication. A random browser-session state is checked and the callback query is removed before other page scripts run.
3. Use Copy one-time authorization code. Immediately add it as the temporary repository secret ORCID_AUTH_CODE (never as a workflow input, issue, commit, screenshot or chat message).
4. Run the ORCID owner verification workflow on main. It exchanges the one-use code with ORCID over TLS using the repository secret, checks the returned iD, scope and token type, and does not persist tokens. If unsuccessful, reauthorize with a fresh code.
5. Delete the temporary ORCID_AUTH_CODE secret after the run, and clear the clipboard. Review the successful run summary with exact iD, timestamp and run ID. Only then submit a separate reviewed public-profile change citing the run; no raw credentials, codes or tokens may be published. A successful run is evidence of account control at that time, not independent scientific accreditation.

## Security and costs
Workflow has read-only repository permissions, manual dispatch only, a short timeout and no external hosting. GitHub Actions usage is subject to account quotas. Use public repository standard hosted runners without paid extras. The callback stores only state in sessionStorage, the authorization code in memory, and never the client secret. The short-lived code is transferred explicitly by the owner into GitHub Secrets; do not leave it on the clipboard. This approach requires owner participation because Pages is static. GitHub administrators must independently review and approve the verifier before executing it with secrets. No existing scheduled workflow is modified. 
