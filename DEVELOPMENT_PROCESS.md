# Development Process

## Step 1: Project Skeleton

I began by designing a clean, modular, backend-only project structure before implementing any functionality.
AI assistance was used to propose an initial file layout, which I manually reviewed and approved.

At this stage, no business logic was written. This avoided premature coupling between components and ensured clear separation of responsibilities from the start.

This mirrors real-world engineering practice, where system boundaries and interfaces are defined before implementation.

---

## Step 2: NewsAPI Integration Test

After implementing the news fetching module, I configured the NewsAPI key via environment variables and performed a minimal end-to-end integration test to verify:

- API authentication
- Network connectivity
- Response structure
- Article filtering logic

Only after confirming that data retrieval was reliable and well-structured did I proceed to LLM integration.

---

## Step 3: LLM Integration (Primary Analysis – Gemini)

The primary LLM analyzer was implemented using Gemini, with a strong focus on output discipline, correctness, and robustness.

**Key design decisions:**

### Strict JSON Output
The analysis prompt explicitly enforces JSON-only output, disallowing Markdown or free-form text.
This ensures the output is machine-readable and safe for downstream processing.

### Treating LLM Output as Untrusted Input
All LLM responses are treated as untrusted data. Defensive safeguards include:
- Explicit JSON parsing
- Structural validation (required keys: gist, sentiment, tone)
- Enum validation for sentiment values
- Normalization of sentiment to a canonical lowercase format

### Defensive Error Handling
A custom `AnalysisError` is raised for:
- Missing or malformed LLM output
- JSON parsing failures
- Invalid or incomplete analysis fields

This prevents silent failures and ensures errors are isolated per article.

### Prompt Tightening for Stability
The prompt instructs fallback behavior (`neutral` or `other`) when sentiment or tone cannot be confidently determined.
This significantly reduces invalid or hallucinated outputs.

Overall, this design mirrors production AI systems where correctness, auditability, and controlled failure modes are more important than raw generation.

---

## Step 4: Validator Layer (Secondary LLM – OpenRouter/Mistral)

The validator module (`llm_validator.py`) was implemented as a second line of defense.

- **Goal**: Detect hallucinations or analysis drift relative to the source article
- **Mechanism**: The original article and the analyzer's output are jointly evaluated by an independent LLM
- **Output**: A strict JSON verdict containing:
  - `is_valid` (boolean)
  - `issues` (list of concrete discrepancies)
  - Optional corrected sentiment or tone
- **Consistency**: Uses the same strict JSON enforcement and validation patterns as the analyzer

This dual-LLM setup improves reliability by explicitly verifying analysis correctness instead of assuming it.

---

## Dual-Provider Architecture (Rate Limit Mitigation)

To avoid Gemini free-tier rate limits (5 requests/minute/model), the pipeline uses a **dual-provider architecture**:

| Component | Provider | Model |
|-----------|----------|-------|
| Analyzer (LLM #1) | Google Gemini | `gemini-flash-latest` |
| Validator (LLM #2) | OpenRouter | `meta-llama/llama-3.1-8b-instruct:free` |

**Why this works:**
- Each provider has its own independent rate limits
- Requests are distributed across two quotas instead of one
- The pipeline can process more articles per run without 429 errors

**Production Relevance:**
This reflects real-world multi-provider strategies used in production AI systems to ensure:
- Resilience against single-provider outages
- Cost optimization through provider arbitrage
- Rate limit distribution across services

---

## Dependency Management Note

An environment mismatch (Python 3.13 vs pip 3.11) was resolved by installing dependencies via
`python -m pip install -r requirements.txt`, ensuring packages are installed for the active interpreter.

---

## Platform Compatibility Note (Gemini)

During execution, the Gemini API returned a 404 error for the `gemini-pro` model, indicating that it was deprecated or unavailable for the active API version.

This was resolved by switching to a supported Gemini Flash model without changing prompts or business logic.

This reflects real-world LLM platform churn and highlights the importance of defensive design and model discoverability in production pipelines.

---

## Free-Tier Constraints & Rate Limiting

The pipeline intentionally uses Gemini Flash models compatible with the free tier.

During execution, rate limits were encountered after processing several articles. This behavior is expected given the free-tier constraint of limited requests per minute.

The system handles this gracefully:
- Errors are isolated per article
- The pipeline continues execution without crashing
- Partial results are persisted to disk

This design reflects real-world production constraints, where external API limits must not cause system-wide failure.

---

## Testing & Validation (Planned)

- Run unit tests for analyzer validation logic
- Validate output format consistency for JSON and Markdown reports

---

## ✅ Final Note

This project prioritizes **reliability**, **correctness**, and **operational realism** over raw throughput.
All observed warnings and limits are documented, intentional, and handled defensively.
