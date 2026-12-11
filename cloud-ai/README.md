# Govind AI Brain — Cloud deployment

This is deployment-ready source, not a deployed service. Visitors do not download models. Gemini is primary; cloud-hosted Qwen is optional backup. The browser still provides speech recognition and TTS. No cloud audio or file uploads are implemented.

## Owner setup (one time)
1. Create/sign in to a Cloudflare account on the Workers Free plan and a Google AI Studio project on the Gemini Free tier. Keep billing disabled if zero-cost is essential. Verify model/region availability and quota before enabling.
2. Clone this repository; in cloud-ai/ run `npx wrangler login` and `npx wrangler secret put GEMINI_API_KEY` (enter the key only in the secret prompt). Run `npx wrangler deploy`. The printed HTTPS Worker URL is the actual endpoint; do not guess it.
3. Set docs/ai-cloud-config.json endpoint to that URL plus /chat. Commit to main. Never place API keys in docs/ or the repository. For optional Qwen cloud backup, verify current Free-plan eligibility, change ENABLE_QWEN_BACKUP to true and redeploy. No paid upgrade is authorized.
4. Verify /health, then send an actual chat request from the homepage. Test Hindi, Tamil, Telugu, Marathi, English, quota failure, cancellation, and search fallback. Cloud inference has not been tested yet.

## Privacy and abuse controls
The free Gemini tier may use submitted content to improve products; visitors are warned before sending and must not send confidential data. Requests contain at most 9 messages and 12,000 characters. No attachment or raw audio is submitted. No application storage or request logging is implemented. Provider-side retention is governed by provider terms. CORS is not authentication; rate limits are per Cloudflare location, not a hard global spend cap. Keep both provider accounts on free-only plans and monitor abuse. For wider public rollout, add server-verified Turnstile or authenticated access; current rate limits are a basic safeguard only. Do not enable paid billing automatically.

Official docs: https://ai.google.dev/gemini-api/docs/pricing ; https://developers.cloudflare.com/workers-ai/platform/pricing/ ; https://developers.cloudflare.com/workers-ai/models/qwen3.8-27b/ ; https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/
