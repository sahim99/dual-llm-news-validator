# Signal · Dual-LLM Newsroom

**[Open the live newsroom ↗](https://dual-llm-news-validator.vercel.app/)** · [Read the methodology](https://dual-llm-news-validator.vercel.app/methodology)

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

Story photographs appear when Signal finds a relevant NASA-origin image in the official item or has reviewed the exact linked article and image pair. Photos show their original credits. Other publishers, unclear credits, generic graphics and failed images use a text-first layout. The browser loads width-limited images directly from NASA; Signal does not mirror articles or proxy the media. See [NASA media use guidance](https://www.nasa.gov/nasa-brand-center/images-and-media/).

## Deployment

The public feed runs on Vercel Hobby (noncommercial portfolio). It uses no paid news API and displays real official-feed metadata. On 19 December 2026, the production dashboard and public feed were verified; the feed showed 26 recent updates from three sources. The private comparison workspace is configured for GPT-OSS 20B and Qwen 3.8 27B, and requires a separate workspace access token. Public feed verification does not imply that the two live model calls were independently retested.
