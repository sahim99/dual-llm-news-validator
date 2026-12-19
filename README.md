# Signal · Dual-LLM Newsroom

An original editorial interface for recent official-source publications and source-supported dual-model analysis. Next.js App Router, two distinct model families (GPT-OSS and Qwen via Groq), bounded RSS/Atom readers, category counts and private inference workspace.

The original Python/Streamlit implementation and screenshots are retained under [legacy-python](legacy-python/README.md).

## Run locally
```sh
npm ci
npm test
npm run build
npm start
```

Set the server-only variables from .env.example for private analysis. Never commit keys. Public source browsing requires no LLM key. No paid provider fallback; Groq's shared free plan quotas apply. Official publications are not independently reported news; only recent feed metadata and permitted excerpts are used, no publisher article mirrors. Source counts reflect retrieval results. Exact quote matching does not establish entailment or independently verified factual truth. No simulated results are returned when models fail.

Deployment target: Vercel Hobby, personal noncommercial portfolio. Live deployment and real model/feeds must be verified before a public demo link is claimed.
