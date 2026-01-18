import os
import json
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

class AnalysisError(Exception):
    """Custom exception for analysis failures."""
    pass

class LLMAnalyzer:
    """
    Class to handle article analysis using Google Gemini.
    
    Responsibilities:
    - Send article content to Gemini.
    - Enforce strict JSON output.
    - Validate the structure and values of the response.
    """
    
    def __init__(self):
        """
        Initialize the Gemini model using the API key from environment variables.
        """
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set")
        
        genai.configure(api_key=api_key)
        # Using gemini-flash-latest for free-tier compatibility and efficiency.
        # Note: Subject to API rate limits (caught by checks in main.py).
        self.model = genai.GenerativeModel('gemini-flash-latest')

    def analyze_article(self, title, content):
        """
        Analyze a news article to extract gist, sentiment, and tone.

        Args:
            title (str): The title of the article.
            content (str): The main content of the article.

        Returns:
            dict: Structured analysis with keys 'gist', 'sentiment', 'tone'.

        Raises:
            AnalysisError: If the LLM call fails, JSON parsing fails, or validation fails.
            ValueError: If inputs are invalid.
        """
        if not title or not title.strip():
            raise ValueError("Article title is empty")
        if not content:
            raise ValueError("Article content is empty")

        prompt = self._construct_prompt(title, content)

        try:
            response = self.model.generate_content(prompt)
            # Gemini might block content, so check for valid parts/text
            if not response.parts:
                raise AnalysisError("LLM returned no content (possibly blocked)")
            
            raw_text = response.text
            cleaned_json = self._clean_json_string(raw_text)
            analysis = json.loads(cleaned_json)
            
            self._validate_analysis(analysis)
            return analysis

        except json.JSONDecodeError as e:
            raise AnalysisError(f"Failed to parse LLM output as JSON: {e}")
        except Exception as e:
            raise AnalysisError(f"Analysis failed: {str(e)}")

    def _construct_prompt(self, title, content):
        """Constructs the prompt for the LLM."""
        return f"""
        You are a strict news analyst. Analyze the following article.

        Headline: "{title}"
        Content: "{content[:8000]}"  # Truncate to avoid context limit if extreme

        Task:
        1. Write a 1-2 sentence factual summary (gist).
        2. Determine the sentiment (positive, negative, or neutral).
        3. Identify the tone (e.g., analytical, urgent, balanced, critical).
        
        If you cannot determine a value, return "neutral" for sentiment and "other" for tone.

        Output Requirement:
        Return ONLY a raw JSON object. Do not use Markdown formatting (no ```json).
        
        JSON Schema:
        {{
            "gist": "string",
            "sentiment": "positive|negative|neutral",
            "tone": "string"
        }}
        """

    def _clean_json_string(self, text):
        """Removes Markdown code blocks if present."""
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()

    def _validate_analysis(self, data):
        """
        Validates the structure and limits of the analysis data.
        
        Raises:
            AnalysisError: If validation fails.
        """
        required_keys = {"gist", "sentiment", "tone"}
        if not required_keys.issubset(data.keys()):
            raise AnalysisError(f"Missing keys in analysis output. Expected {required_keys}")

        valid_sentiments = {"positive", "negative", "neutral"}
        if data["sentiment"].lower() not in valid_sentiments:
            raise AnalysisError(f"Invalid sentiment: {data['sentiment']}. Must be one of {valid_sentiments}")
        
        # Normalize sentiment to lowercase for consistency
        data["sentiment"] = data["sentiment"].lower()

        if not isinstance(data["tone"], str) or not data["tone"].strip():
            raise AnalysisError("Tone must be a non-empty string")
