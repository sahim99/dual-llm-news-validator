"""
Main Orchestration Module.

Coordinates the dual-LLM news analysis pipeline:
1. Fetches articles from NewsAPI
2. Analyzes each article with LLM #1 (Gemini)
3. Validates analysis with LLM #2 (OpenRouter)
4. Generates structured outputs

Rate Limiting:
- Gemini free-tier allows ~5 requests per minute.
- This module tracks Gemini calls and pauses after every 5 calls
  to avoid 429 rate-limit errors.
"""

import json
import os
import time
from datetime import datetime, timezone

from news_fetcher import NewsFetcher
from llm_analyzer import LLMAnalyzer, AnalysisError
from llm_validator import LLMValidator, ValidationError


# --- Configuration ---
OUTPUT_DIR = "output"
MAX_GEMINI_CALLS_PER_WINDOW = 5  # Gemini free-tier limit: 5 requests/minute
RATE_LIMIT_WINDOW_SECONDS = 60  # 1 minute window


def ensure_output_dir():
    """Creates the output directory if it doesn't exist."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def save_json(filename, data):
    """Saves data as JSON to the output directory."""
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def generate_markdown_report(results):
    """Generates a human-readable Markdown report from analysis results."""
    lines = []
    lines.append("# News Analysis Report\n")
    lines.append(f"**Date:** {datetime.now(timezone.utc).isoformat()}\n")
    lines.append(f"**Articles Analyzed:** {len(results)}\n")

    sentiment_count = {"positive": 0, "negative": 0, "neutral": 0}

    for r in results:
        sentiment = r["analysis"]["sentiment"]
        if sentiment in sentiment_count:
            sentiment_count[sentiment] += 1

    lines.append("## Summary\n")
    for k, v in sentiment_count.items():
        lines.append(f"- **{k.capitalize()}**: {v}")

    lines.append("\n## Detailed Analysis\n")

    for idx, r in enumerate(results, start=1):
        a = r["article"]
        analysis = r["analysis"]
        validation = r["validation"]

        lines.append(f"\n### Article {idx}: {a['title']}")
        lines.append(f"- **Source:** {a['source']}")
        lines.append(f"- **URL:** {a['url']}")
        lines.append(f"- **Gist:** {analysis['gist']}")
        lines.append(f"- **Sentiment:** {analysis['sentiment']}")
        lines.append(f"- **Tone:** {analysis['tone']}")
        lines.append(f"- **Validator Verdict:** {'✅ Valid' if validation['is_valid'] else '❌ Invalid'}")

        if validation["issues"]:
            lines.append("- **Issues:**")
            for issue in validation["issues"]:
                lines.append(f"  - {issue}")

    return "\n".join(lines)


def main():
    """
    Main entry point for the dual-LLM news analysis pipeline.
    
    Implements rate-limit-aware orchestration:
    - Tracks Gemini API calls per minute window
    - Pauses after 5 calls to respect free-tier limits
    - Continues processing after pause
    """
    print("🚀 Starting Dual LLM News Validator pipeline")
    print(f"   Rate limit: {MAX_GEMINI_CALLS_PER_WINDOW} Gemini calls per {RATE_LIMIT_WINDOW_SECONDS}s window")

    ensure_output_dir()

    fetcher = NewsFetcher()
    analyzer = LLMAnalyzer()
    validator = LLMValidator()

    articles = fetcher.fetch_articles(limit=10)
    print(f"📰 Fetched {len(articles)} articles")

    save_json("raw_articles.json", articles)

    results = []
    
    # Rate limiting state
    gemini_calls = 0
    window_start = time.time()

    for idx, article in enumerate(articles, start=1):
        print(f"\n🔍 Processing article {idx}/{len(articles)}")

        # --- Rate Limit Check ---
        # If we've made 5 Gemini calls in this window, pause until window resets
        if gemini_calls >= MAX_GEMINI_CALLS_PER_WINDOW:
            elapsed = time.time() - window_start
            sleep_time = max(0, RATE_LIMIT_WINDOW_SECONDS - elapsed + 1)
            
            if sleep_time > 0:
                print(f"⏳ Rate limit reached ({gemini_calls} calls). Pausing {sleep_time:.0f}s...")
                time.sleep(sleep_time)
            
            # Reset window
            gemini_calls = 0
            window_start = time.time()

        try:
            # LLM #1: Analyze (Gemini) - counts toward rate limit
            analysis = analyzer.analyze_article(
                title=article["title"],
                content=article["content"]
            )
            gemini_calls += 1  # Track Gemini call

            # LLM #2: Validate (OpenRouter) - separate quota, no tracking needed
            validation = validator.validate_analysis(
                article_title=article["title"],
                article_content=article["content"],
                analysis_result=analysis
            )

            results.append({
                "article": article,
                "analysis": analysis,
                "validation": validation
            })

            print("✅ Article processed successfully")

        except (AnalysisError, ValidationError, ValueError) as e:
            # Per-article error isolation: log and continue
            print(f"⚠️ Skipping article due to error: {e}")
            continue

    # --- Save outputs (after all articles attempted) ---
    save_json("analysis_results.json", results)

    report = generate_markdown_report(results)
    with open(os.path.join(OUTPUT_DIR, "final_report.md"), "w", encoding="utf-8") as f:
        f.write(report)

    print("\n✅ Pipeline complete")
    print(f"📁 Outputs saved in '{OUTPUT_DIR}/'")
    print(f"   - Articles processed: {len(results)}/{len(articles)}")


if __name__ == "__main__":
    main()
