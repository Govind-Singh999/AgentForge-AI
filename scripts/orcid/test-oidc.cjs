"use strict";
const {test,before}=require("node:test");
const assert=require("node:assert/strict");
const {webcrypto,generateKeyPairSync,sign}=require("node:crypto");
const oidc=require("../../docs/assets/orcid-oidc.js");
const {run}=require("./verify-owner.cjs");
const now=Math.floor(Date.now()/1000), nonce="a".repeat(64);
let pair,jwk;
before(()=>{pair=generateKeyPairSync("rsa",{modulusLength:2048});jwk={...pair.publicKey.export({format:"jwk"}),kid:"synthetic-key",alg:"RS256",use:"sig"};});
const b64=o=>Buffer.from(JSON.stringify(o)).toString("base64url");
function token(change={},header={}) {
 const data=b64({alg:"RS256",kid:"synthetic-key",...header})+"."+b64({iss:oidc.ISSUER,sub:oidc.SUBJECT,aud:oidc.CLIENT,nonce,iat:now,exp:now+600,auth_time:now,...change});
 return data+"."+sign("sha256",Buffer.from(data),pair.privateKey).toString("base64url");
}
const mockKeys=async url=>{assert.equal(url,oidc.JWKS);return new Response(JSON.stringify({keys:[jwk]}));};
const verify=(t,n=nonce,f=mockKeys)=>oidc.verify(t,n,webcrypto,f,now);
test("signed expected subject accepted",async()=>assert.equal((await verify(token())).orcid,oidc.SUBJECT));
for(const [name,change] of Object.entries({
 "wrong issuer":{iss:"https://example.invalid"},"wrong subject":{sub:"0000-0000-0000-0000"},
 "wrong audience":{aud:"bad"},"wrong nonce":{nonce:"b".repeat(64)},
 "expired":{exp:now-1},"stale issue":{iat:now-901},"future issue":{iat:now+61},
 "future nbf":{nbf:now+1},"wrong azp":{azp:"bad"},"stale auth":{auth_time:now-1801},
 "multiple audiences":{aud:[oidc.CLIENT,"bad"]}
})) test(name,async()=>assert.rejects(verify(token(change))));
test("alg none rejected",async()=>assert.rejects(verify(token({}, {alg:"none"}))));
test("unknown key rejected",async()=>assert.rejects(verify(token({}, {kid:"other"}))));
test("invalid signature rejected",async()=>{const t=token().split(".");t[2]=Buffer.alloc(256).toString("base64url");await assert.rejects(verify(t.join(".")));});
test("duplicate key rejected",async()=>assert.rejects(verify(token(),nonce,async()=>new Response(JSON.stringify({keys:[jwk,jwk]})))));
test("untrusted key URL rejected",async()=>assert.rejects(verify(token({}, {jku:"https://example.invalid"}))));
test("missing credential rejected",async()=>assert.rejects(run("",JSON.stringify({code:"abcdef",nonce}))));
test("mock code exchange validates signed token",async()=>{
 const result=await run("synthetic-secret",JSON.stringify({code:"abcdef",nonce}),async(url,options)=>{
  if(url===oidc.JWKS)return mockKeys(url);
  assert.equal(url,oidc.ISSUER+"/oauth/token");
  assert.equal(options.body.get("code"),"abcdef");
  assert.equal(options.body.get("client_secret"),"synthetic-secret");
  assert.equal(options.body.get("redirect_uri"),oidc.REDIRECT);
  return new Response(JSON.stringify({orcid:oidc.SUBJECT,scope:"openid",token_type:"bearer",id_token:token()}));
 });
 assert.equal(result.orcid,oidc.SUBJECT);
});
test("browser URL requests ID token only and never secret",()=>{const u=new URL(oidc.requestURL("id_token","b".repeat(64),nonce));assert.equal(u.searchParams.get("response_type"),"id_token");assert.equal(u.searchParams.get("scope"),"openid");assert.equal(u.searchParams.get("nonce"),nonce);assert.equal(u.searchParams.has("client_secret"),false);});
