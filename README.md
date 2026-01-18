# Dual LLM News Validator

A dual-LLM pipeline for news analysis and cross-validation under free-tier API constraints.

![UI Summary Table](screenshots/ui_summary_table.png)

---

## Problem Statement

Single-LLM outputs are often unreliable. Language models can hallucinate, misclassify sentiment, or generate gists that do not accurately reflect the source material. In production systems, trusting a single LLM output without verification introduces risk.

This project addresses that problem by implementing a **validator layer**: a second, independent LLM that evaluates the first LLM's output against the original article. If the analysis is inconsistent, the validator flags it.

Additionally, free-tier APIs impose strict rate limits. A production-ready pipeline must respect these limits without crashing or losing progress. This project demonstrates how to build rate-limit-aware orchestration that processes articles safely and predictably.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Dual LLM Pipeline                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   NewsAPI                                                           │
│      │                                                              │
│      ▼                                                              │
│   ┌──────────────┐                                                  │
│   │ news_fetcher │  Fetch articles by topic                         │
│   └──────────────┘                                                  │
│          │                                                          │
│          ▼                                                          │
│   ┌──────────────┐                                                  │
│   │ llm_analyzer │  LLM #1 (Gemini) → gist, sentiment, tone         │
│   └──────────────┘                                                  │
│          │                                                          │
│          ▼                                                          │
│   ┌───────────────┐                                                 │
│   │ llm_validator │  LLM #2 (OpenRouter) → validate analysis        │
│   └───────────────┘                                                 │
│          │                                                          │
│          ▼                                                          │
│   ┌──────────────┐                                                  │
│   │    output/   │  Persist JSON + Markdown                         │
│   └──────────────┘                                                  │
│          │                                                          │
│          ▼                                                          │
│   ┌──────────────┐                                                  │
│   │  Streamlit   │  Visualize, control, download                    │
│   └──────────────┘                                                  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Separation of Concerns:**
- `news_fetcher.py`: Data acquisition only
- `llm_analyzer.py`: Primary analysis (Gemini)
- `llm_validator.py`: Cross-validation (OpenRouter)
- `main.py`: Orchestration and rate limiting
- `ui/app.py`: Visualization layer

Each module has a single responsibility. The UI does not contain business logic. The pipeline does not know about the UI.

---

## Why Gemini + OpenRouter

### Gemini (LLM #1 - Analyzer)

- Fast response times for summarization tasks
- Free tier available for development and demos
- Strong at extracting structured data (gist, sentiment, tone)
- Sufficient context window for news articles

### OpenRouter (LLM #2 - Validator)

- Access to multiple model backends (Mistral, Llama, etc.)
- Independent rate limit quota from Gemini
- Allows model flexibility without code changes
- Provides cross-provider validation

### Why Two Providers

Using two different providers improves reliability:
1. Rate limits are distributed across independent quotas
2. Provider-specific failures do not crash the entire pipeline
3. Cross-validation from different model architectures increases confidence
4. Demonstrates real-world multi-vendor LLM orchestration

This is not a workaround; it is intentional system design.

---

## Rate Limiting and Reliability

The Gemini free tier allows approximately 5 requests per minute and 20 requests per day per model.

The pipeline handles this through explicit rate-limit tracking in `main.py`:

```python
MAX_GEMINI_CALLS_PER_WINDOW = 5
RATE_LIMIT_WINDOW_SECONDS = 60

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

This approach ensures:
- Zero 429 (rate limit exceeded) errors during normal operation
- Predictable execution time
- No silent failures

---

## Error Handling Strategy

The pipeline implements defensive error handling:

1. **Empty Articles**: Skipped with a warning, does not crash the pipeline
2. **API Failures**: Caught per-article; other articles continue processing
3. **JSON Parse Errors**: Treated as invalid LLM output; article is skipped
4. **Schema Validation**: All LLM responses are validated against expected structure

**Per-Article Isolation:**
```python
try:
    analysis = analyzer.analyze_article(...)
    validation = validator.validate_analysis(...)
    results.append(...)
except (AnalysisError, ValidationError, ValueError) as e:
    print(f"Skipping article: {e}")
    continue
```

The pipeline always completes. Partial results are saved. The system never crashes mid-run.

---

## Demo Mode

Demo Mode allows the Streamlit UI to function without making any API calls.

**Purpose:**
- API quotas may be exhausted during evaluation
- Reviewers should still be able to explore the UI
- Previously generated results are loaded from disk

**Behavior when enabled:**
- Loads `output/analysis_results.json`
- Loads `output/final_report.md`
- Disables the "Run Analysis" button
- Displays a banner indicating no API calls are made

**Demo Mode is not fake data.** It displays actual results from a previous successful pipeline run. This is a professional feature for assessment scenarios.

---

## Streamlit UI Overview

The UI provides controls, live execution status, results visualization, and file downloads.

### Results Tab - Summary Table and Pipeline Status

![UI Summary Table](screenshots/ui_summary_table.png)

- **Controls Sidebar**: Topic display, Demo Mode toggle, article count slider, Run Analysis button
- **Pipeline Execution**: Shows real-time progress and completion status
- **Summary Table**: Displays all processed articles with title, sentiment, tone, and validation verdict

### Results Tab - Detailed Analysis

![UI Detailed Analysis](screenshots/ui_detailed_analysis.png)

- **Expandable Sections**: Click any article to see full analysis
- **Gist**: LLM-generated summary of the article
- **Sentiment and Tone**: Classification results
- **Validator Verdict**: Whether the analysis passed validation
- **Issues**: Any problems identified by the validator
- **Article Link**: Direct link to original source

### Report Tab - Generated Markdown Report

![UI Report View](screenshots/ui_report_view.png)

- **Summary Section**: Sentiment distribution across all articles
- **Detailed Analysis**: Full breakdown per article including source, URL, gist, sentiment, tone, and validation status
- Rendered as formatted Markdown for easy reading

---

## Outputs

The pipeline generates three output files:

| File | Description |
|------|-------------|
| `output/raw_articles.json` | Raw articles fetched from NewsAPI |
| `output/analysis_results.json` | Combined analysis and validation results per article |
| `output/final_report.md` | Human-readable Markdown report |

**Format Stability:**
- JSON output uses consistent schema
- Results are reproducible given the same inputs
- Files are overwritten on each pipeline run

---

## How to Run Locally

### Prerequisites

- Python 3.10+
- API keys for NewsAPI, Gemini, and OpenRouter

### Setup

```bash
# Clone the repository
cd "Dual LLM News Validator"

# Install dependencies
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file:

```
NEWS_API_KEY=your_newsapi_key
GEMINI_API_KEY=your_gemini_key
OPENROUTER_API_KEY=your_openrouter_key
NEWS_TOPIC="India politics"
```

### Run the Pipeline (CLI)

```bash
python main.py
```

### Run the Streamlit UI

```bash
streamlit run ui/app.py
```

Access the UI at `http://localhost:8501`

---

## Evaluation Mapping

This project directly addresses the following evaluation criteria:

| Criterion | Implementation |
|-----------|----------------|
| Task broken into subtasks | Fetch → Analyze → Validate → Save → Visualize |
| Iteration using LLM validation | Validator LLM checks Analyzer LLM output |
| Error handling | Per-article isolation, partial success, no crashes |
| Tests included | `tests/test_analyzer.py`, `test_minimal.py` |
| API choice justification | Gemini for analysis, OpenRouter for validation (see above) |
| Rate limit handling | Explicit tracking and cool-down in orchestration |
| Clean architecture | Single-responsibility modules, no UI in pipeline logic |

---

## What This Project Demonstrates

- Production-grade thinking applied to LLM pipelines
- API-aware orchestration respecting free-tier constraints
- LLM reliability patterns through dual-model validation
- Clean separation of concerns across modules
- Defensive error handling for real-world robustness
- Assessment-ready UI with Demo Mode for reviewer convenience
- Practical AI engineering, not just prompt experimentation
