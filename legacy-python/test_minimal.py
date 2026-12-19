"""
Minimal Free-Tier Verification Script.

Purpose:
- Verify the dual-LLM pipeline works with exactly 2 API calls.
- 1 call to Gemini (Analyzer)
- 1 call to OpenRouter (Validator)

Usage:
    python test_minimal.py
"""

from news_fetcher import NewsFetcher
from llm_analyzer import LLMAnalyzer, AnalysisError
from llm_validator import LLMValidator, ValidationError

def main():
    print("=" * 60)
    print("FREE-TIER PIPELINE VERIFICATION (2 LLM calls max)")
    print("=" * 60)

    # Step 1: Fetch exactly 1 article
    print("\n[Step 1] Fetching 1 article from NewsAPI...")
    fetcher = NewsFetcher()
    articles = fetcher.fetch_articles(limit=1)
    
    if not articles:
        print("❌ FAILED: No articles fetched")
        return
    
    article = articles[0]
    print(f"✅ Article fetched: {article['title'][:60]}...")

    # Step 2: Analyze with LLM #1 (Gemini) - 1 API call
    print("\n[Step 2] Analyzing with LLM #1 (Gemini)...")
    try:
        analyzer = LLMAnalyzer()
        analysis = analyzer.analyze_article(
            title=article["title"],
            content=article["content"]
        )
        print(f"✅ Analysis received:")
        print(f"   - Gist: {analysis.get('gist', 'N/A')[:80]}...")
        print(f"   - Sentiment: {analysis.get('sentiment', 'N/A')}")
        print(f"   - Tone: {analysis.get('tone', 'N/A')}")
    except (AnalysisError, ValueError) as e:
        print(f"❌ FAILED: Analyzer error: {e}")
        return

    # Step 3: Validate with LLM #2 (OpenRouter) - 1 API call
    print("\n[Step 3] Validating with LLM #2 (OpenRouter)...")
    try:
        validator = LLMValidator()
        validation = validator.validate_analysis(
            article_title=article["title"],
            article_content=article["content"],
            analysis_result=analysis
        )
        print(f"✅ Validation received:")
        print(f"   - Is Valid: {validation.get('is_valid', 'N/A')}")
        print(f"   - Issues: {validation.get('issues', [])}")
    except (ValidationError, ValueError) as e:
        print(f"❌ FAILED: Validator error: {e}")
        return

    # Summary
    print("\n" + "=" * 60)
    print("✅ PIPELINE VERIFICATION COMPLETE")
    print("=" * 60)
    print(f"Total LLM calls: 2 (1 Gemini + 1 OpenRouter)")
    print(f"Analyzer: Working")
    print(f"Validator: Working")
    print(f"No rate limit errors observed")

if __name__ == "__main__":
    main()
