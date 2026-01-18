"""
Streamlit UI for Dual LLM News Validator.

Purpose:
- Provide a thin visualization and control layer over the existing pipeline.
- Display real-time progress during article processing.
- Show analysis results and provide download options.
- Support Demo Mode for assessment scenarios (no API calls).

Why Streamlit:
- Simple, minimal-dependency UI framework.
- Perfect for data-centric assessment demos.
- Runs entirely in Python, no frontend build required.

Usage:
    streamlit run ui/app.py

Note:
- This UI does NOT modify core pipeline logic.
- Rate-limit pauses come from the underlying main.py orchestration.
- Results are sourced from the pipeline's output files.
- Demo Mode allows viewing saved results without API calls.
"""

import streamlit as st
import json
import os
import sys
import time
from datetime import datetime, timezone
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add parent directory to path to import pipeline modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from news_fetcher import NewsFetcher
from llm_analyzer import LLMAnalyzer, AnalysisError
from llm_validator import LLMValidator, ValidationError

# --- Configuration ---
OUTPUT_DIR = "output"
MAX_GEMINI_CALLS_PER_WINDOW = 5
RATE_LIMIT_WINDOW_SECONDS = 60


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def ensure_output_dir():
    """Creates output directory if it doesn't exist."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def has_saved_results():
    """Checks if saved results exist in the output directory."""
    results_path = os.path.join(OUTPUT_DIR, "analysis_results.json")
    if os.path.exists(results_path):
        try:
            with open(results_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return len(data) > 0  # Only return True if there are actual results
        except:
            return False
    return False


def load_results():
    """Loads analysis results from the output directory."""
    results_path = os.path.join(OUTPUT_DIR, "analysis_results.json")
    if os.path.exists(results_path):
        with open(results_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def load_report():
    """Loads the final markdown report."""
    report_path = os.path.join(OUTPUT_DIR, "final_report.md")
    if os.path.exists(report_path):
        with open(report_path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def run_pipeline(topic: str, num_articles: int, status_container, progress_bar):
    """
    Runs the dual-LLM pipeline with live UI updates.
    
    This replicates main.py logic but with Streamlit status updates.
    Rate limiting is handled exactly as in main.py.
    """
    ensure_output_dir()
    
    # Initialize components
    status_container.info("🔄 **Initializing pipeline components...**")
    time.sleep(0.5)
    
    try:
        fetcher = NewsFetcher()
        analyzer = LLMAnalyzer()
        validator = LLMValidator()
    except Exception as e:
        status_container.error(f"❌ **Initialization failed:** {str(e)[:100]}")
        return []
    
    # Fetch articles
    status_container.info(f"📡 **Fetching articles** on topic: `{topic}`...")
    articles = fetcher.fetch_articles(topic=topic, limit=num_articles)
    
    if not articles:
        status_container.error("❌ **No articles fetched.** Check your NewsAPI key.")
        return []
    
    status_container.success(f"📰 **Fetched {len(articles)} articles** from NewsAPI")
    time.sleep(0.5)
    
    # Save raw articles
    with open(os.path.join(OUTPUT_DIR, "raw_articles.json"), "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)
    
    results = []
    gemini_calls = 0
    window_start = time.time()
    
    for idx, article in enumerate(articles):
        # Update progress bar
        progress = (idx + 1) / len(articles)
        progress_bar.progress(progress, text=f"📊 Processing article {idx + 1} of {len(articles)}")
        
        # --- Rate Limit Check ---
        # Gemini free tier: 5 requests per minute
        # This pause is intentional and reflects real API constraints
        if gemini_calls >= MAX_GEMINI_CALLS_PER_WINDOW:
            elapsed = time.time() - window_start
            sleep_time = max(0, RATE_LIMIT_WINDOW_SECONDS - elapsed + 1)
            
            if sleep_time > 0:
                status_container.warning(
                    f"⏳ **Rate limit reached** ({gemini_calls} Gemini calls). "
                    f"Pausing for **{int(sleep_time)} seconds**..."
                )
                time.sleep(sleep_time)
            
            # Reset rate limit window
            gemini_calls = 0
            window_start = time.time()
            status_container.info("▶️ **Resuming** after cooldown...")
            time.sleep(0.5)
        
        try:
            # LLM #1: Analyze (Gemini)
            title_preview = article['title'][:45] + "..." if len(article['title']) > 45 else article['title']
            status_container.info(f"🔍 **Analyzing:** {title_preview}")
            
            analysis = analyzer.analyze_article(
                title=article["title"],
                content=article["content"]
            )
            gemini_calls += 1
            
            # LLM #2: Validate (OpenRouter)
            status_container.info(f"✅ **Validating:** Article {idx + 1}")
            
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
            
        except (AnalysisError, ValidationError, ValueError) as e:
            status_container.warning(f"⚠️ **Skipped article {idx + 1}:** {str(e)[:80]}")
            continue
    
    # Save results
    with open(os.path.join(OUTPUT_DIR, "analysis_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    # Generate report
    report = generate_report(results)
    with open(os.path.join(OUTPUT_DIR, "final_report.md"), "w", encoding="utf-8") as f:
        f.write(report)
    
    # Final status
    progress_bar.progress(1.0, text="✅ Complete!")
    status_container.success(
        f"✅ **Pipeline complete!** Successfully processed **{len(results)}/{len(articles)}** articles."
    )
    
    return results


def generate_report(results):
    """Generates markdown report from results."""
    lines = ["# News Analysis Report\n"]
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
        lines.append(f"- **URL:** [{a['url'][:50]}...]({a['url']})")
        lines.append(f"- **Gist:** {analysis['gist']}")
        lines.append(f"- **Sentiment:** {analysis['sentiment']}")
        lines.append(f"- **Tone:** {analysis['tone']}")
        lines.append(f"- **Validator Verdict:** {'✅ Valid' if validation['is_valid'] else '❌ Invalid'}")
        
        if validation.get("issues"):
            lines.append("- **Issues:**")
            for issue in validation["issues"]:
                lines.append(f"  - {issue}")
    
    return "\n".join(lines)


# =============================================================================
# STREAMLIT APP
# =============================================================================

st.set_page_config(
    page_title="Dual LLM News Validator",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Header ---
st.title("📰 Dual LLM News Validator")
st.caption("A dual-LLM pipeline for news analysis and validation using Gemini + OpenRouter")


# =============================================================================
# DEMO MODE LOGIC - START
# =============================================================================
# Demo Mode allows the UI to work without making any API calls.
# When enabled, the UI loads previously generated results from output/ directory.
# This is useful for assessment/demo scenarios where API quotas may be exhausted.
# =============================================================================

# Check if saved results exist for default demo mode state
saved_results_exist = has_saved_results()

# --- Sidebar: Controls ---
with st.sidebar:
    st.header("⚙️ Controls")
    
    # Topic is fixed from .env configuration (shown first)
    topic = os.getenv("NEWS_TOPIC", "India politics")
    
    # Display-only formatting: "India politics" → "Indian Politics"
    topic_display = {"India politics": "Indian Politics"}.get(topic, topic.title())
    
    st.markdown("##### 📰 Topic")
    st.info(f"**{topic_display}**")
    st.caption("*Configured in .env file*")
    
    st.markdown("---")
    
    # Demo Mode Toggle
    st.markdown("##### 🧪 Demo Mode")
    demo_mode = st.toggle(
        "Load from saved results",
        value=saved_results_exist,  # Default ON if results exist
        help="When enabled, shows previously generated results without making API calls"
    )
    
    if demo_mode:
        st.success("**Demo Mode Active**")
        st.caption("*No API calls will be made*")
    
    st.markdown("---")
    
    # Article slider and Run button - disabled in Demo Mode
    num_articles = st.slider(
        "Number of Articles",
        min_value=1,
        max_value=10,
        value=5,
        help="Select how many articles to analyze",
        disabled=demo_mode  # Disable in Demo Mode
    )
    
    # Run button - hidden/disabled in Demo Mode
    if demo_mode:
        st.button(
            "▶️ Run Analysis",
            type="secondary",
            use_container_width=True,
            disabled=True
        )
        st.caption("*Disabled in Demo Mode*")
    else:
        run_button = st.button(
            "▶️ Run Analysis",
            type="primary",
            use_container_width=True
        )
    
    st.divider()
    
    # Rate limit info box
    st.markdown("##### ⏱️ Rate Limiting")
    st.caption(
        "**Gemini:** 5 requests/min  \n"
        "**Behavior:** Pipeline pauses automatically after 5 Gemini calls, "
        "then resumes when the rate window resets.  \n"
        "**OpenRouter:** Separate quota (no pause needed)"
    )

# =============================================================================
# DEMO MODE LOGIC - END
# =============================================================================


# --- Demo Mode Banner (shown at top of main content) ---
if demo_mode:
    st.info(
        "🧪 **Demo Mode Active** — Showing previously generated results. "
        "No API calls are being made. Toggle off Demo Mode to run live analysis."
    )


# --- Main Content: Tabs ---
tab_results, tab_report, tab_downloads = st.tabs([
    "📊 Results",
    "📄 Report", 
    "⬇️ Downloads"
])


# --- Run Pipeline (only in Normal Mode) ---
if not demo_mode and 'run_button' in dir() and run_button:
    with tab_results:
        st.subheader("🔄 Pipeline Execution")
        
        # Status container for real-time updates
        status_container = st.empty()
        progress_bar = st.progress(0, text="Starting pipeline...")
        
        # Run the pipeline
        st.session_state.results = run_pipeline(
            topic, num_articles, status_container, progress_bar
        )
        st.session_state.pipeline_ran = True
        st.session_state.demo_mode = False


# --- Results Tab ---
with tab_results:
    # In Demo Mode, always load from saved files
    if demo_mode:
        results = load_results()
    else:
        results = st.session_state.get("results", load_results())
    
    if results:
        st.subheader("📋 Summary Table")
        
        # Build table data
        table_data = []
        for r in results:
            title = r["article"]["title"]
            if len(title) > 55:
                title = title[:55] + "..."
            
            table_data.append({
                "Title": title,
                "Sentiment": r["analysis"]["sentiment"].capitalize(),
                "Tone": r["analysis"]["tone"],
                "Valid": "✅" if r["validation"]["is_valid"] else "❌"
            })
        
        st.dataframe(table_data, use_container_width=True, hide_index=True)
        
        st.divider()
        
        st.subheader("🔎 Detailed Analysis")
        
        for idx, r in enumerate(results, start=1):
            title = r["article"]["title"]
            if len(title) > 65:
                title = title[:65] + "..."
            
            with st.expander(f"**Article {idx}:** {title}"):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.markdown(f"**📝 Gist:**  \n{r['analysis']['gist']}")
                    st.markdown(f"**🎭 Sentiment:** `{r['analysis']['sentiment']}`")
                    st.markdown(f"**🎨 Tone:** `{r['analysis']['tone']}`")
                
                with col2:
                    verdict = "✅ Valid" if r["validation"]["is_valid"] else "❌ Invalid"
                    st.markdown(f"**🔍 Validator Verdict:**  \n{verdict}")
                    
                    issues = r["validation"].get("issues", [])
                    if issues:
                        st.markdown("**⚠️ Issues:**")
                        for issue in issues:
                            st.markdown(f"- {issue}")
                    else:
                        st.markdown("**Issues:** None")
                
                st.markdown(f"🔗 [Read Full Article]({r['article']['url']})")
    
    elif demo_mode:
        st.warning("⚠️ No saved results found in `output/` directory. Run the pipeline first to generate results.")
    elif not st.session_state.get("pipeline_ran", False):
        st.info("👈 **Click 'Run Analysis'** in the sidebar to start the pipeline.")
    else:
        st.warning("⚠️ No results available. The pipeline may have encountered errors.")


# --- Report Tab ---
with tab_report:
    report = load_report()
    
    if report:
        st.markdown(report)
    elif demo_mode:
        st.warning("⚠️ No saved report found. Run the pipeline to generate a report.")
    else:
        st.info("📄 No report available yet. Run the analysis to generate a report.")


# --- Downloads Tab ---
with tab_downloads:
    st.subheader("⬇️ Download Outputs")
    st.caption("Download the generated analysis files")
    
    col1, col2 = st.columns(2)
    
    with col1:
        report = load_report()
        st.markdown("**📄 Markdown Report**")
        if report:
            st.download_button(
                label="Download final_report.md",
                data=report,
                file_name="final_report.md",
                mime="text/markdown",
                use_container_width=True
            )
        else:
            st.button("Download final_report.md", disabled=True, use_container_width=True)
            st.caption("*Report not yet generated*")
    
    with col2:
        results_path = os.path.join(OUTPUT_DIR, "analysis_results.json")
        st.markdown("**📊 JSON Results**")
        if os.path.exists(results_path):
            with open(results_path, "r", encoding="utf-8") as f:
                st.download_button(
                    label="Download analysis_results.json",
                    data=f.read(),
                    file_name="analysis_results.json",
                    mime="application/json",
                    use_container_width=True
                )
        else:
            st.button("Download analysis_results.json", disabled=True, use_container_width=True)
            st.caption("*Results not yet generated*")


# --- Footer ---
st.divider()
st.caption(
    "Built with Streamlit | "
    "**Dual LLM Architecture:** Gemini (Analyzer) + OpenRouter (Validator) | "
    "Rate-limit aware orchestration"
)
