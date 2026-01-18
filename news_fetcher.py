"""
News Fetcher Module.

Responsibilities:
- Interact with NewsAPI to fetch recent articles about Indian politics.
- Handle API errors and rate limits.
- Return a list of raw article data.
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

class NewsFetcher:
    """
    Class to handle news fetching operations using NewsAPI.
    """
    BASE_URL = "https://newsapi.org/v2/everything"

    def __init__(self):
        """
        Initialize the NewsFetcher with API key from environment variables.
        """
        self.api_key = os.getenv("NEWS_API_KEY")
        if not self.api_key:
            raise ValueError("NEWS_API_KEY environment variable is not set")

    def fetch_articles(self, topic="India politics", limit=10):
        """
        Fetches articles from the news source.

        Args:
            topic (str): The search topic/query.
            limit (int): The maximum number of articles to return.

        Returns:
            list: A list of dictionaries containing article details.
        """
        params = {
            "q": topic,
            "apiKey": self.api_key,
            "pageSize": limit,
            "language": "en",
            "sortBy": "publishedAt"
        }

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data.get("status") != "ok":
                print(f"Error fetching news: {data.get('message')}")
                return []

            articles = data.get("articles", [])
            valid_articles = []

            for article in articles:
                # Filter out articles with missing or empty content/title
                if not article.get("title") or not article.get("content") or article.get("content") == "[Removed]":
                    continue
                
                # Filter out very short content
                if len(article["content"]) < 100:
                    continue

                valid_articles.append({
                    "title": article.get("title"),
                    "content": article.get("content"),
                    "source": article.get("source", {}).get("name"),
                    "publishedAt": article.get("publishedAt"),
                    "url": article.get("url")
                })

            return valid_articles

        except requests.exceptions.RequestException as e:
            print(f"Network error occurred while fetching news: {e}")
            return []
        except ValueError as e:
             print(f"JSON decode error: {e}")
             return []
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            return []
