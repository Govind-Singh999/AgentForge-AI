export function validateProvenance(data,audit){
 const errs=[],sha=x=>typeof x==="string"&&/^[0-9a-f]{40}$/.test(x);
 if(!data||!audit||!Array.isArray(data.rows)||!Array.isArray(audit.templates))return ["invalid register"];
 if(data.companyPin!==audit.companyPin||!sha(data.companyPin))errs.push("company pin mismatch");
 const bySlug=new Map(audit.templates.map(t=>[t.slug,t]));const seen=new Set();
 if(data.rows.length!==bySlug.size)errs.push("template count mismatch");
 for(const row of data.rows){
  if(!row||typeof row!=="object"){errs.push("invalid row");continue;}
  const t=bySlug.get(row.slug), e=row.sourceEvidence;
  if(!t||seen.has(row.slug)||!sha(row.manifestBlob)||row.manifestBlob!==t.manifestBlob)errs.push("manifest mismatch");
  seen.add(row.slug);
  if(typeof row.sourceRepo!=="string"||!/^[\w.-]+\/[\w.-]+$/.test(row.sourceRepo))errs.push("invalid repo");
  if(row.importClearance!==false)errs.push("clearance must remain false");
  if(!e||!["generation-pin","observed-snapshot","unresolved"].includes(e.kind)){errs.push("invalid evidence kind");continue;}
  if(e.kind==="unresolved"){if(!e.reason||e.commit||e.licenseBlob)errs.push("invalid unresolved evidence");}
  else if(!sha(e.commit)||!sha(e.licenseBlob)||!e.license||e.licensePath!=="LICENSE")errs.push("invalid source pin");
  if(e.kind==="generation-pin"){
   const approved={"agency-agents":["msitarzewski/agency-agents","6254154899f510eb4a4de10561fecfc1f32ff17f"],"trail-of-bits-security":["trailofbits/skills","5c15f4f5644b4bd3d48882a802a7232d501852b6"]}[row.slug];
   if(!approved||approved[0]!==row.sourceRepo||approved[1]!==e.commit)errs.push("unsupported generation pin");
  }
 }
 return errs;
}
