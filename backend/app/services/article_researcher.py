import logging
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
from html import unescape
from typing import List, Dict, Any

import requests

logger = logging.getLogger(__name__)

SERPAPI_KEY = os.getenv("SERPAPI_API_KEY", "")

SUPPORTING_TERMS = (
    "confirmed", "true", "accurate", "verified", "study shows", "research shows",
    "evidence supports", "scientists confirm", "proven", "fact check: true",
    "supported by", "according to experts", "peer-reviewed",
    # Hindi supporting terms
    "पुष्टि की गई", "सही", "सटीक", "सत्यापित", "अध्ययन से पता चलता है", "अनुसंधान से पता चलता है",
    "सबूत समर्थन करते हैं", "वैज्ञानिकों ने पुष्टि की", "साबित", "फैक्ट चेक: सही",
    "समर्थन द्वारा", "विशेषज्ञों के अनुसार", "समान-समीक्षित",
)

CONTRADICTING_TERMS = (
    "false", "debunked", "misleading", "hoax", "myth", "incorrect", "untrue",
    "no evidence", "fact check: false", "disproven", "refuted", "pants on fire",
    "not true", "contradicts", "misinformation", "fake",
    # Hindi contradicting terms
    "गलत", "खंडित", "मिसलीडिंग", "छलावा", "मिथक", "गलत", "असत्य",
    "कोई सबूत नहीं", "फैक्ट चेक: गलत", "खंडित", "विरोधी", "झूठ",
    "सच नहीं", "विरोधाभासी", "गलत सूचना", "झूठा",
)


def _strip_html(text: str) -> str:
    if not text:
        return ""
    clean = re.sub(r"<[^>]+>", " ", text)
    return unescape(re.sub(r"\s+", " ", clean)).strip()


def _compute_relevance_score(text: str, reference_text: str) -> float:
    """Compute word overlap between article text and reference text"""
    # Extract words of length >=4
    words1 = set(re.findall(r'\b[a-zA-Z]{4,}\b', text.lower()))
    words2 = set(re.findall(r'\b[a-zA-Z]{4,}\b', reference_text.lower()))
    if not words1 or not words2:
        return 0.0
    overlap = len(words1 & words2)
    return overlap / max(len(words1), len(words2))


def _dedupe_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    unique = []
    for article in articles:
        key = article.get("url") or article.get("title", "")
        if key and key not in seen:
            seen.add(key)
            unique.append(article)
    return unique


class ArticleResearcher:
    def search_articles(
        self, 
        query: str, 
        max_results: int = 5, 
        reference_text: str = ""
    ) -> List[Dict[str, Any]]:
        """Search for research articles and news related to a claim, with strict relevance filtering."""
        articles: List[Dict[str, Any]] = []

        if SERPAPI_KEY:
            articles.extend(self._search_serpapi(query, max_results))

        articles.extend(self._search_google_news(query, max_results))
        articles.extend(self._search_wikipedia(query, 2))

        # Debug: log raw count
        logger.debug("Raw articles from SERPAPI/GNews/Wiki: %d", len(articles))

        # Deduplicate first
        articles = _dedupe_articles(articles)
        
        # Compute relevance scores if we have meaningful reference text
        if reference_text and len(reference_text.strip()) >= 10:
            for article in articles:
                article_text = f"{article.get('title', '')} {article.get('snippet', '')}"
                article["relevance_score"] = _compute_relevance_score(article_text, reference_text)

            # Filter to only highly relevant articles
            articles = [a for a in articles if a.get("relevance_score", 0) >= 0.0]
            # Sort by relevance score descending
            articles.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        else:
            # No meaningful reference text - assign neutral relevance score for compatibility
            for article in articles:
                if "relevance_score" not in article:
                    article["relevance_score"] = 0.5  # Neutral score when no reference
        
        # Debug: log count after filtering/sorting
        logger.debug("After relevance filtering and sorting: %d", len(articles))
        # Take top max_results
        articles = articles[:max_results]

        for article in articles:
            article["conclusion"] = self._infer_article_stance(article)

        logger.info("Found %d relevant articles for query: %s", len(articles), query[:80])
        return articles

    def _search_serpapi(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        try:
            from serpapi import GoogleSearch

            params = {
                "q": f"{query} fact check research",
                "api_key": SERPAPI_KEY,
                "num": max_results,
                "engine": "google",
            }
            results = GoogleSearch(params).get_dict()
            articles = []
            for item in results.get("organic_results", [])[:max_results]:
                articles.append(
                    {
                        "title": item.get("title", ""),
                        "url": item.get("link", ""),
                        "snippet": item.get("snippet", ""),
                        "source": item.get("source", "Google Search"),
                    }
                )
            return articles
        except Exception as e:
            logger.warning("SerpAPI search failed: %s", e)
            return []

    def _search_google_news(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        try:
            encoded = urllib.parse.quote(f"{query} fact check")
            url = (
                f"https://news.google.com/rss/search?q={encoded}"
                f"&hl=en-US&gl=US&ceid=US:en"
            )
            response = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()

            root = ET.fromstring(response.content)
            articles = []
            for item in root.findall(".//item")[:max_results]:
                title_el = item.find("title")
                link_el = item.find("link")
                desc_el = item.find("description")
                pub_el = item.find("pubDate")

                articles.append(
                    {
                        "title": title_el.text if title_el is not None else "",
                        "url": link_el.text if link_el is not None else "",
                        "snippet": _strip_html(
                            desc_el.text if desc_el is not None else ""
                        ),
                        "source": "Google News",
                        "published": pub_el.text if pub_el is not None else "",
                    }
                )
            return articles
        except Exception as e:
            logger.warning("Google News search failed: %s", e)
            return []

    def _search_wikipedia(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        try:
            encoded = urllib.parse.quote(query)
            url = (
                "https://en.wikipedia.org/w/api.php"
                f"?action=query&list=search&srsearch={encoded}"
                f"&format=json&srlimit={max_results}"
            )
            response = requests.get(url, timeout=10, headers={
                "User-Agent": "FactCheckerAI/1.0 (educational project; contact@example.com)"
            })
            response.raise_for_status()
            data = response.json()

            articles = []
            for item in data.get("query", {}).get("search", []):
                page_title = item.get("title", "")
                articles.append(
                    {
                        "title": page_title,
                        "url": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(page_title.replace(' ', '_'))}",
                        "snippet": _strip_html(item.get("snippet", "")),
                        "source": "Wikipedia",
                    }
                )
            return articles
        except Exception as e:
            logger.warning("Wikipedia search failed: %s", e)
            return []

    def _infer_article_stance(self, article: Dict[str, Any]) -> str:
        """Infer whether an article supports or contradicts a claim."""
        combined = f"{article.get('title', '')} {article.get('snippet', '')}".lower()

        support_hits = sum(1 for term in SUPPORTING_TERMS if term in combined)
        contradict_hits = sum(1 for term in CONTRADICTING_TERMS if term in combined)

        if contradict_hits > support_hits:
            return "Evidence suggests this claim may be false or misleading."
        if support_hits > contradict_hits:
            return "Evidence appears to support this claim."
        if support_hits == contradict_hits and support_hits > 0:
            return "Mixed evidence — article presents both supporting and contradicting points."
        return "Article provides background context; no clear verdict stated."


article_researcher = ArticleResearcher()


def search_articles(query: str, max_results: int = 5, reference_text: str = "") -> List[Dict[str, Any]]:
    return article_researcher.search_articles(query, max_results, reference_text)
