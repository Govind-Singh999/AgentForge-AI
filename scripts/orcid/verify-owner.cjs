"use strict";
const {webcrypto} = require("node:crypto");
const fs = require("node:fs");
const oidc = require("../../docs/assets/orcid-oidc.js");

async function run(secret, envelope, fetchImpl = fetch) {
  if (!secret || !envelope || envelope.length > 1024) throw Error("Missing verification request");
  const request = JSON.parse(envelope);
  if (!request || !/^[A-Za-z0-9_-]{6,256}$/.test(request.code || "") ||
      !/^[a-f0-9]{64}$/.test(request.nonce || "")) throw Error("Invalid request");
  const response = await fetchImpl(oidc.ISSUER+"/oauth/token", {
    method:"POST", redirect:"error", credentials:"omit", cache:"no-store",
    headers:{Accept:"application/json","Content-Type":"application/x-www-form-urlencoded"},
    body:new URLSearchParams({client_id:oidc.CLIENT,client_secret:secret,
      grant_type:"authorization_code",code:request.code,redirect_uri:oidc.REDIRECT}),
    signal:AbortSignal.timeout(20000)
  });
  if (!response.ok) throw Error("Exchange failed");
  const raw = await response.text();
  if (raw.length > 65536) throw Error("Invalid response");
  const data = JSON.parse(raw);
  if (data.orcid !== oidc.SUBJECT || data.scope !== "openid" ||
      String(data.token_type).toLowerCase() !== "bearer" || typeof data.id_token !== "string")
    throw Error("Unexpected token response");
  return oidc.verify(data.id_token,request.nonce,webcrypto,fetchImpl);
}
async function main() {
  try {
    const evidence = await run(process.env.ORCID_CLIENT_SECRET,process.env.ORCID_VERIFICATION_REQUEST);
    const runId = process.env.GITHUB_RUN_ID;
    const sha = process.env.GITHUB_SHA;
    if (!/^\d+$/.test(runId||"") || !/^[a-f0-9]{40}$/.test(sha||"")) throw Error("Missing provenance");
    fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY,
      "## ORCID owner authentication succeeded\n\n"+
      "- ORCID iD: "+evidence.orcid+"\n"+
      "- ORCID authentication time (UTC): "+evidence.authenticatedAt+"\n"+
      "- Verified at (UTC): "+new Date().toISOString()+"\n"+
      "- Run ID: "+runId+"\n- Commit: "+sha+"\n"+
      "- Method: production OIDC; RS256 signature, issuer, audience, nonce, expiry and subject validated.\n"+
      "- Historical account-control evidence only; not scientific accreditation.\n");
    console.log("Expected ORCID iD verified. Review the run summary.");
  } catch (_) {
    console.error("ORCID verification failed. No verified public status may be published.");
    process.exitCode=1;
  }
}
module.exports={run};
if(require.main===module) main();
