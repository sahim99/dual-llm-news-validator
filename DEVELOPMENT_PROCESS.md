# Development Process

This document describes the engineering decisions, trade-offs, and development philosophy behind the Dual LLM News Validator. Each step reflects intentional system design with production constraints in mind.

AI assistance was used throughout development as a productivity tool. All architectural decisions, code reviews, and design trade-offs were made through human judgment. AI-generated suggestions were evaluated, modified, and approved before integration.

---

## Step 1: Project Skeleton

The project began with defining a clean, modular structure before implementing any functionality.

**Engineering Rationale:**
- Establishing clear module boundaries prevents tight coupling between components
- Separating data acquisition, analysis, validation, and presentation enables independent testing and maintenance
- Defining interfaces before implementation reduces rework when requirements evolve

**Structure:**
```
news_fetcher.py   → Data acquisition
llm_analyzer.py   → Primary LLM analysis
llm_validator.py  → Secondary LLM validation
main.py           → Orchestration and rate limiting
ui/app.py         → Visualization layer
```

No business logic was written at this stage. This mirrors production practice where system boundaries are defined before implementation begins.

---

## Step 2: NewsAPI Integration

The first functional component implemented was the news fetching module. Before proceeding to LLM integration, a minimal end-to-end test was performed to verify:

- API authentication via environment variables
- Network connectivity and response handling
- Article structure and content filtering logic
- Error isolation for empty or malformed responses

**Why this order matters:**
Validating the data source independently ensures that downstream LLM processing operates on known-good input. Debugging LLM behavior is significantly harder when the input data itself is uncertain.

Only after confirming reliable data retrieval did development proceed to LLM integration.

---

## Step 3: Primary LLM Analysis (Gemini)

The analyzer module was implemented with a focus on output discipline, correctness, and defensive design.

### Strict JSON Output

The analysis prompt explicitly requires JSON-only output. This eliminates Markdown formatting, explanatory text, or free-form responses that would complicate parsing.

**Trade-off:** Slightly more constrained prompts in exchange for deterministic, machine-readable output.

### Treating LLM Output as Untrusted Input

All LLM responses are treated as untrusted data requiring validation:

- Explicit JSON parsing with error handling
- Structural validation for required keys (`gist`, `sentiment`, `tone`)
- Enum validation for sentiment values
- Normalization to canonical lowercase format

This defensive approach prevents malformed LLM output from propagating through the pipeline.

### Custom Error Handling

A dedicated `AnalysisError` exception is raised for:
- Missing or malformed LLM output
- JSON parsing failures
- Invalid or incomplete analysis fields

Errors are isolated per article, allowing the pipeline to continue processing remaining articles.

### Prompt Design for Stability

The prompt explicitly instructs fallback behavior when classification is uncertain:
- Sentiment defaults to `neutral` if unclear
- Tone defaults to `other` if not confidently determined

This reduces hallucination and improves output consistency.

**Production relevance:** These patterns reflect real-world AI systems where correctness, auditability, and controlled failure modes take priority over raw output generation.

---

## Step 4: Validator Layer (OpenRouter)

The validator module implements a second LLM as an independent verification layer.

**Purpose:**
- Detect hallucinations or analysis drift relative to the source article
- Provide explicit validation rather than assuming analyzer correctness

**Mechanism:**
The original article content and the analyzer's output are jointly evaluated by an independent LLM. The validator returns a structured verdict:

```json
{
  "is_valid": true,
  "issues": [],
  "corrected_sentiment": null
}
```

**Design consistency:**
The validator uses the same strict JSON enforcement and validation patterns as the analyzer, ensuring uniform error handling across both LLM calls.

**Why two LLMs:**
Single-LLM outputs are inherently unreliable. Cross-validation from a second model provides an additional confidence layer that a single model cannot offer.

---

## Step 5: Dual-Provider Architecture

To operate within free-tier API constraints, the pipeline uses a dual-provider architecture:

| Component | Provider | Model |
|-----------|----------|-------|
| Analyzer (LLM #1) | Google Gemini | `gemini-flash-latest` |
| Validator (LLM #2) | OpenRouter | `google/gemma-3-27b-it:free` |

**Why this design:**
- Each provider has independent rate limits
- Requests are distributed across two quotas instead of one
- Provider-specific failures do not crash the entire pipeline
- Cross-provider validation increases confidence in results

**Production relevance:**
Multi-provider strategies are common in production AI systems for:
- Resilience against single-provider outages
- Cost optimization through provider arbitrage
- Rate limit distribution across services

This is intentional system design, not a workaround.

---

## Step 6: Rate Limiting and Orchestration

The Gemini free tier allows approximately 5 requests per minute. The orchestration layer in `main.py` implements explicit rate-limit tracking:

```python
if gemini_calls >= MAX_GEMINI_CALLS_PER_WINDOW:
    sleep_time = max(0, RATE_LIMIT_WINDOW_SECONDS - elapsed + 1)
    time.sleep(sleep_time)
    gemini_calls = 0
```

**Behavior:**
- Articles are processed sequentially, not in parallel
- Gemini calls are counted explicitly
- After 5 calls, the pipeline pauses until the rate window resets
- Processing resumes automatically

**Why this approach:**
- Prevents 429 (rate limit exceeded) errors during normal operation
- Provides predictable execution time
- Avoids silent failures or partial processing

This design reflects real-world constraints where external API limits must not cause system-wide failure.

---

## Step 7: Platform Compatibility

During development, the Gemini API returned a 404 error for the `gemini-pro` model, indicating deprecation.

**Resolution:**
The model was changed to `gemini-flash-latest` without modifying prompts or business logic.

**Lesson:**
LLM platform churn is a real-world operational concern. Defensive design and model discoverability are essential for production pipelines that must adapt to provider changes.

---

## Step 8: Dependency Management

An environment mismatch (Python 3.13 vs pip 3.11) was resolved by installing dependencies via:

```bash
python -m pip install -r requirements.txt
```

This ensures packages are installed for the active interpreter, avoiding version conflicts.

---

## Step 9: Testing Strategy

Unit tests in `tests/test_analyzer.py` validate:
- Output structure correctness
- Sentiment value constraints
- Error handling for empty or invalid input

Tests are designed to be deterministic and do not make API calls. This allows continuous testing without consuming API quota.

**Testing philosophy:**
LLM output quality is inherently non-deterministic. Tests focus on structural correctness and error handling rather than output content validation.

---

## Step 10: Demo Mode

The Streamlit UI includes a Demo Mode feature that loads previously generated results without making API calls.

**Purpose:**
- Handle exhausted API quotas gracefully
- Allow reviewers to evaluate the system without API keys
- Demonstrate separation between UI and pipeline logic

**Behavior:**
- Loads results from `output/analysis_results.json`
- Disables the Run Analysis button
- Displays a clear banner indicating no API calls are made

Demo Mode displays actual results from previous pipeline runs. This is a professional assessment feature, not simulated data.

---

## AI-Assisted Development Philosophy

AI assistance was used throughout this project as a productivity tool. The development process followed a consistent pattern:

1. **AI generates initial implementation** based on requirements
2. **Human reviews code** for correctness, security, and alignment with design goals
3. **Human approves or modifies** before integration
4. **Human validates behavior** through testing and manual inspection

AI was never the decision-maker. All architectural choices, error handling strategies, and production trade-offs were determined through human engineering judgment.

This approach reflects a realistic AI-assisted workflow where AI accelerates development while humans maintain control over quality and correctness.

---

## Engineering Summary

This project demonstrates the following engineering principles:

**Defensive Design**
- LLM output treated as untrusted input
- Per-article error isolation
- Graceful degradation under API failures

**Production Awareness**
- Rate-limit handling without system failure
- Dual-provider architecture for resilience
- Model compatibility with free-tier constraints

**Separation of Concerns**
- Modular architecture with single-responsibility components
- UI layer decoupled from pipeline logic
- Configuration via environment variables

**Correctness Over Speed**
- Sequential processing with explicit rate tracking
- Validation layer for analysis verification
- Deterministic test suite

**Operational Realism**
- Handles real API rate limits and quotas
- Adapts to platform changes (model deprecation)
- Produces structured, reproducible outputs

---

## Conclusion

This project prioritizes reliability, correctness, and operational realism over raw throughput. Every design decision addresses a specific production concern: rate limits, LLM unreliability, API churn, or failure isolation.

The result is a dual-LLM pipeline that:
- Operates safely within free-tier constraints
- Produces validated, structured outputs
- Handles failures gracefully without crashing
- Demonstrates production-grade engineering thinking

All observed warnings, limits, and constraints are documented, intentional, and handled defensively.
