"""Free live US trend radar (no API keys required)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Dict, List
import requests

HEADERS = {"User-Agent": "SignalStackFactory/1.0 (+https://github.com)"}
TIMEOUT = 6


def fetch_google_trends_us(limit: int = 12) -> List[str]:
    """Fetch trending search terms from Google Trends US daily RSS."""
    url = "https://trends.google.com/trending/rss?geo=US"
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        root = ET.fromstring(r.text)
        titles = []
        for item in root.findall(".//item/title"):
            text = (item.text or "").strip()
            if text and text not in titles:
                titles.append(text)
            if len(titles) >= limit:
                break
        return titles
    except Exception:
        return []


def fetch_hacker_news_top(limit: int = 10) -> List[str]:
    """Fetch top US tech/science stories from Hacker News public API."""
    try:
        ids = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json",
            headers=HEADERS,
            timeout=TIMEOUT,
        ).json()[: limit * 2]
        out = []
        for story_id in ids:
            item = requests.get(
                f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                headers=HEADERS,
                timeout=TIMEOUT,
            ).json()
            title = (item or {}).get("title", "").strip()
            if title and len(title) < 110:
                out.append(title)
            if len(out) >= limit:
                break
        return out
    except Exception:
        return []


def fetch_youtube_autocomplete(seed: str, limit: int = 8) -> List[str]:
    """Pull free US YouTube search autocomplete keywords for SEO & topic mining."""
    url = "https://suggestqueries.google.com/complete/search"
    params = {"client": "firefox", "ds": "yt", "gl": "US", "hl": "en", "q": seed}
    try:
        r = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list) and len(data) > 1:
            return [str(s) for s in data[1][:limit]]
    except Exception:
        pass
    return []


def collect_us_trends(niche_seed: str = "how does") -> Dict[str, List[str]]:
    """Collect a compact snapshot of live US demand signals with graceful fallback."""
    google = fetch_google_trends_us(limit=10)
    hn = fetch_hacker_news_top(limit=8)
    yt_kw = fetch_youtube_autocomplete(niche_seed, limit=8)
    return {
        "google_trends_us": google,
        "hacker_news_top": hn,
        "youtube_autocomplete": yt_kw,
    }
