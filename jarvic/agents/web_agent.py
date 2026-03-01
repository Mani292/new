# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/web_agent.py
#  Web: search, Wikipedia, open URLs, page fetch/summarise
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import webbrowser
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from core.agent import BaseAgent


def _ddg_search(query: str, max_results: int = 5) -> str:
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return "No results found."
        lines = []
        for r in results:
            lines.append(f"• {r['title']}\n  {r['href']}\n  {r['body'][:200]}")
        return "\n\n".join(lines)
    except Exception as e:
        return f"Search failed: {e}"


def _open_url(url: str) -> str:
    if not url.startswith("http"):
        url = "https://" + url
    webbrowser.open(url)
    return f"Opened: {url}"


def _fetch_page(url: str, max_chars: int = 3000) -> str:
    try:
        resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, "html.parser")
        # Remove scripts/styles
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        return text[:max_chars]
    except Exception as e:
        return f"Failed to fetch page: {e}"


def _wikipedia(topic: str) -> str:
    try:
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{topic.replace(' ', '_')}"
        resp = requests.get(url, timeout=10)
        data = resp.json()
        return data.get("extract", "No summary found.")[:2000]
    except Exception as e:
        return f"Wikipedia lookup failed: {e}"


def _youtube_search(query: str) -> str:
    search_url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
    webbrowser.open(search_url)
    return f"Opened YouTube search for: {query}"


class WebAgent(BaseAgent):
    name = "WebAgent"
    description = "Searches the web (DuckDuckGo), fetches pages, looks up Wikipedia, opens URLs/YouTube."

    def _register_tools(self):
        r = self.registry

        r.register("web_search", _ddg_search, "Search the web using DuckDuckGo",
            parameters={
                "query": {"type": "string", "description": "Search query"},
                "max_results": {"type": "integer", "description": "Number of results (default 5)"},
            }, required=["query"])

        r.register("open_url", _open_url, "Open any URL in the default browser",
            parameters={"url": {"type": "string", "description": "URL to open"}},
            required=["url"])

        r.register("fetch_page", _fetch_page, "Scrape and read text content from a web page",
            parameters={"url": {"type": "string", "description": "URL to fetch"}},
            required=["url"])

        r.register("wikipedia", _wikipedia, "Look up a topic on Wikipedia",
            parameters={"topic": {"type": "string", "description": "Topic to look up"}},
            required=["topic"])

        r.register("youtube_search", _youtube_search, "Search YouTube and open results in browser",
            parameters={"query": {"type": "string", "description": "What to search on YouTube"}},
            required=["query"])
