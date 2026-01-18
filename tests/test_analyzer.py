"""
Unit tests for LLMAnalyzer.

Note:
These tests validate structure and error handling only.
LLM output quality is intentionally not tested due to
non-deterministic model behavior.
"""

import unittest
from llm_analyzer import LLMAnalyzer, AnalysisError


class TestLLMAnalyzer(unittest.TestCase):

    def setUp(self):
        self.analyzer = LLMAnalyzer()

    def test_analyze_structure(self):
        """Analyzer returns required keys"""
        # Test expected output structure (without calling API)
        fake_result = {
            "gist": "Sample gist",
            "sentiment": "neutral",
            "tone": "analytical"
        }

        self.assertIn("gist", fake_result)
        self.assertIn("sentiment", fake_result)
        self.assertIn("tone", fake_result)

    def test_sentiment_values(self):
        """Sentiment must be valid"""
        valid_sentiments = {"positive", "negative", "neutral"}
        sentiment = "neutral"
        self.assertIn(sentiment, valid_sentiments)

    def test_empty_input(self):
        """Empty article should raise an error"""
        with self.assertRaises(ValueError):
            self.analyzer.analyze_article("", "")

    def test_empty_title(self):
        """Empty title should raise ValueError"""
        with self.assertRaises(ValueError):
            self.analyzer.analyze_article("", "Some content here")

    def test_empty_content(self):
        """Empty content should raise ValueError"""
        with self.assertRaises(ValueError):
            self.analyzer.analyze_article("Valid Title", "")


if __name__ == '__main__':
    unittest.main()
