/* ORCID OIDC verification for GOVIND AI LABS. Reference: ORCID OIDC documentation.
 * Browser and Node use native Web Crypto; no third-party scripts or credentials.
 */
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.GovindOrcidOIDC = factory();
})(globalThis, function () {
  "use strict";
  const ISSUER = "https://orcid.org";
  const CLIENT = "APP-51RDKJUG9REP98DI";
  const SUBJECT = "0009-0000-5675-7959";
  const REDIRECT = "https://govind-singh999.github.io/AgentForge-AI/network/personal/";
  const JWKS = ISSUER + "/oauth/jwks";
  function assert(ok) { if (!ok) throw new Error("ORCID identity validation failed"); }
  function bytes(part) {
    assert(typeof part === "string" && /^[A-Za-z0-9_-]+$/.test(part) && part.length % 4 !== 1);
    const raw = atob(part.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4-part.length%4)%4));
    return Uint8Array.from(raw, c => c.charCodeAt(0));
  }
  function json(part) {
    const value = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes(part)));
    assert(value && typeof value === "object" && !Array.isArray(value));
    return value;
  }
  function random(cryptoImpl) {
    return Array.from(cryptoImpl.getRandomValues(new Uint8Array(32)),
      b => b.toString(16).padStart(2, "0")).join("");
  }
  function requestURL(mode, state, nonce) {
    assert(mode === "id_token" || mode === "code");
    assert(/^[a-f0-9]{64}$/.test(state) && /^[a-f0-9]{64}$/.test(nonce));
    const url = new URL(ISSUER + "/oauth/authorize");
    url.search = new URLSearchParams({client_id:CLIENT, response_type:mode,
      scope:"openid", redirect_uri:REDIRECT, state, nonce, prompt:"login"}).toString();
    return url.href;
  }
  async function keys(fetchImpl) {
    const response = await fetchImpl(JWKS, {credentials:"omit", cache:"no-store",
      redirect:"error", headers:{Accept:"application/json"}, signal:AbortSignal.timeout(15000)});
    assert(response.ok);
    const raw = await response.text();
    assert(raw.length <= 65536);
    const parsed = JSON.parse(raw);
    assert(Array.isArray(parsed.keys));
    return parsed.keys;
  }
  async function verify(token, nonce, cryptoImpl, fetchImpl, now = Math.floor(Date.now()/1000)) {
    assert(typeof token === "string" && token.length <= 16384);
    assert(typeof nonce === "string" && /^[a-f0-9]{64}$/.test(nonce));
    const parts = token.split(".");
    assert(parts.length === 3);
    const [head, body, sig] = parts;
    const header = json(head);
    assert(header.alg === "RS256" && typeof header.kid === "string" &&
      header.kid.length > 0 && header.kid.length <= 256 &&
      !("crit" in header) && !("jku" in header) && !("jwk" in header) && !("x5u" in header));
    const matches = (await keys(fetchImpl)).filter(k => k && k.kid === header.kid &&
      k.kty === "RSA" && (k.use === undefined || k.use === "sig") &&
      (k.alg === undefined || k.alg === "RS256"));
    assert(matches.length === 1);
    const key = await cryptoImpl.subtle.importKey("jwk", matches[0],
      {name:"RSASSA-PKCS1-v1_5", hash:"SHA-256"}, false, ["verify"]);
    assert(key.algorithm.modulusLength >= 2048);
    assert(await cryptoImpl.subtle.verify("RSASSA-PKCS1-v1_5", key, bytes(sig),
      new TextEncoder().encode(head+"."+body)));
    const c = json(body);
    assert(c.iss === ISSUER && c.sub === SUBJECT && c.nonce === nonce);
    assert(c.aud === CLIENT || (Array.isArray(c.aud) && c.aud.length === 1 && c.aud[0] === CLIENT));
    assert(c.azp === undefined || c.azp === CLIENT);
    assert(Number.isSafeInteger(c.exp) && Number.isSafeInteger(c.iat) &&
      c.exp > now && c.exp > c.iat && c.iat <= now + 60 && c.iat >= now - 900);
    assert(c.nbf === undefined || (Number.isSafeInteger(c.nbf) && c.nbf <= now));
    assert(Number.isSafeInteger(c.auth_time) && c.auth_time <= now + 60 && c.auth_time >= now - 1800);
    return {orcid:SUBJECT, authenticatedAt:new Date(c.auth_time*1000).toISOString()};
  }
  return Object.freeze({ISSUER,CLIENT,SUBJECT,REDIRECT,JWKS,random,requestURL,verify});
});
