"""
LLM Validator Module (LLM #2).

Responsibilities:
- Validate the analysis provided by LLM #1 using OpenRouter (Mistral).
- Check if the gist, sentiment, and tone are supported by the article text.
- Provide strict JSON validation feedback.

Provider: OpenRouter (https://openrouter.ai)
Model: meta-llama/llama-3.1-8b-instruct:free (free-tier)
"""

import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

class ValidationError(Exception):
    """Custom exception for validation failures."""
    pass

class LLMValidator:
    """
    Class to handle validation of analysis results using LLM #2 (OpenRouter/Mistral).
    
    Responsibilities:
    - Validate that the analysis (gist, sentiment, tone) is supported by the article.
    - Catch hallucinations or inconsistencies.
    - Provide a strict JSON verification report.
    
    Note: Uses OpenRouter to avoid Gemini free-tier rate limits.
    """
    
    OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MODEL = "google/gemma-3-27b-it:free"  # Free-tier model (Google Gemma 3 27B)

    def __init__(self):
        """
        Initialize the OpenRouter client using the API key from environment variables.
        """
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is not set")

    def validate_analysis(self, article_title, article_content, analysis_result):
        """
        Validates the analysis of an article against its content.

        Args:
            article_title (str): The title of the article.
            article_content (str): The content of the article.
            analysis_result (dict): The result from LLMAnalyzer (gist, sentiment, tone).

        Returns:
            dict: Validation result containing 'is_valid', 'issues', 'corrected_sentiment', 'corrected_tone'.

        Raises:
            ValidationError: If HTTP call fails, JSON parsing fails, or schema validation fails.
            ValueError: If inputs are invalid.
        """
        if not article_content:
            raise ValueError("Article content is empty")
        if not analysis_result:
            raise ValueError("Analysis result is empty")

        prompt = self._construct_prompt(article_title, article_content, analysis_result)

        try:
            response = self._call_openrouter(prompt)
            raw_text = response
            cleaned_json = self._clean_json_string(raw_text)
            validation_data = json.loads(cleaned_json)
            
            self._validate_response_structure(validation_data)
            return validation_data

        except json.JSONDecodeError as e:
            raise ValidationError(f"Failed to parse Validation LLM output as JSON: {e}")
        except requests.exceptions.RequestException as e:
            raise ValidationError(f"HTTP request to OpenRouter failed: {e}")
        except Exception as e:
            raise ValidationError(f"Validation failed: {str(e)}")

    def _call_openrouter(self, prompt):
        """
        Makes an HTTP POST request to the OpenRouter Chat Completions API.
        
        Returns:
            str: The assistant's message content.
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/news-validator",  # Required by OpenRouter
            "X-Title": "News Analysis Validator"
        }
        
        payload = {
            "model": self.MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a strict fact-checker. You MUST respond with raw JSON only. No Markdown, no prose, no explanation."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1  # Low temperature for deterministic output
        }

        response = requests.post(
            self.OPENROUTER_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code != 200:
            raise ValidationError(f"OpenRouter API returned status {response.status_code}: {response.text}")

        data = response.json()
        
        # Extract assistant message
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            raise ValidationError(f"Unexpected OpenRouter response structure: {e}")

    def _construct_prompt(self, title, content, analysis):
        """Constructs the prompt for the Validator LLM."""
        return f"""
You are a strict fact-checker and consistency validator for a news analysis system.

Original Article:
Headline: "{title}"
Content: "{content[:4000]}"

Proposed Analysis (from another AI):
Gist: "{analysis.get('gist')}"
Sentiment: "{analysis.get('sentiment')}"
Tone: "{analysis.get('tone')}"

Task:
1. Determine if the "Gist" is factually supported by the article.
2. Determine if the "Sentiment" and "Tone" are accurately derived from the text.
3. Identify any hallucinations or missed context.

Output Requirement:
Return ONLY a raw JSON object. No Markdown formatting. No explanation.

JSON Schema:
{{
    "is_valid": true,
    "issues": [],
    "corrected_sentiment": null,
    "corrected_tone": null
}}

If there are MAJOR discrepancies, set is_valid to false and list issues.
Only suggest corrected values if invalid, otherwise use null.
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

    def _validate_response_structure(self, data):
        """
        Validates that the validation response matches the expected schema.
        """
        required_keys = {"is_valid", "issues", "corrected_sentiment", "corrected_tone"}
        if not required_keys.issubset(data.keys()):
            raise ValidationError(f"Missing keys in validation output. Expected {required_keys}")

        if not isinstance(data["is_valid"], bool):
            raise ValidationError("'is_valid' must be a boolean")
            
        if not isinstance(data["issues"], list):
             raise ValidationError("'issues' must be a list of strings")
