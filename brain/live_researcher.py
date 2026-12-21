"""
Free Live Web Research Engine ($0, ZERO API keys required).

Researches real, fresh, non-history curiosity topics across the web:
1. Wikipedia REST & Search API (extracts genuine verifiable facts & numbers).
2. Reddit public JSON (r/todayilearned, r/explainlikeimfive, r/psychology, r/science, r/technology, r/Economics).
3. Hacker News top stories API.
4. Google Trends US daily RSS.

Applies a safe family-friendly filter, anti-history fatigue weighting, and returns
clean structured research dossiers ready for multi-part YouTube scripting.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Tuple

import requests

from brain.trend_radar import fetch_google_trends_us, fetch_hacker_news_top

HEADERS = {"User-Agent": "SignalStackChannelAgent/2.0 (https://github.com/gk1212-cloud/signalstack-youtube-factory)"}
TIMEOUT = 7

# Diverse non-history subreddits for human-curiosity hooks
RESEARCH_SUBREDDITS = [
    ("psychology", "psychology_mind"),
    ("explainlikeimfive", "space_science"),
    ("todayilearned", "everyday_secrets"),
    ("science", "space_science"),
    ("technology", "us_tech_ai"),
    ("Economics", "us_money_econ"),
]

BLOCKED_TERMS = {
    "nsfw", "murder", "suicide", "rape", "porn", "sex", "trump", "biden",
    "election", "war crime", "genocide", "shooting", "death penalty", "abortion",
    "drug dealer", "overdose", "nazi", "hitler", "terrorist",
}

HISTORY_MARKERS = {"century", "18th", "19th", "1700", "1800", "empire", "king", "queen", "dynasty", "medieval", "ancient", "wwii", "ww1"}

CURIOSITY_MARKERS = {
    "why", "how", "secret", "hidden", "brain", "trick", "illusion", "paradox",
    "impossible", "never", "actually", "weird", "bizarre", "million", "billion",
    "space", "black hole", "sleep", "money", "bank", "ai", "quantum", "time",
    "ocean", "survival", "glitch", "bug", "crash", "mystery", "shock",
}


def _is_safe_and_clean(text: str) -> bool:
    low = text.lower()
    if any(bad in low for bad in BLOCKED_TERMS):
        return False
    if len(text) < 18 or len(text) > 160:
        return False
    return True


def _clean_headline(raw: str) -> str:
    t = re.sub(r"^(TIL\s+(that|about)?\s*|ELI5:?\s*|PSA:?\s*)", "", raw.strip(), flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" .:-")
    # If headline has a long subtitle after ':', keep the crisp hook clause when it's meaningful
    if len(t) > 64 and ":" in t:
        head = t.split(":", 1)[0].strip()
        if 18 <= len(head) <= 64:
            t = head
    return t[:110]


def _score_candidate(title: str, niche: str, recent_niches: List[str]) -> float:
    low = title.lower()
    score = 0.5
    score += sum(0.14 for w in CURIOSITY_MARKERS if w in low)
    if any(ch.isdigit() for ch in title):
        score += 0.25
    # Strongly boost non-history topics so the channel stays exciting & varied
    is_history = niche == "inventions_history" or any(h in low for h in HISTORY_MARKERS)
    if is_history and "inventions_history" in recent_niches[-2:]:
        score -= 0.70
    elif not is_history:
        score += 0.30
    if niche in recent_niches[-1:]:
        score -= 0.25
    wc = len(title.split())
    if 4 <= wc <= 14:
        score += 0.20
    return round(score, 4)


def fetch_reddit_curiosity(subreddit: str, limit: int = 8) -> List[str]:
    url = f"https://www.reddit.com/r/{subreddit}/top.json?t=week&limit={limit}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        r.raise_for_status()
        children = r.json().get("data", {}).get("children", [])
        out = []
        for ch in children:
            data = ch.get("data", {})
            if data.get("over_18"):
                continue
            title = _clean_headline(data.get("title", ""))
            if _is_safe_and_clean(title):
                out.append(title)
        return out
    except Exception:
        return []


def fetch_wikipedia_facts(query: str) -> Dict[str, Any]:
    """Search Wikipedia and return real verifiable summary sentences + extracted numbers."""
    try:
        search_url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": 3,
            "format": "json",
        }
        res = requests.get(search_url, params=params, headers=HEADERS, timeout=TIMEOUT).json()
        hits = res.get("query", {}).get("search", [])
        if not hits:
            return {}
        page_title = hits[0]["title"]
        slug = requests.utils.quote(page_title.replace(" ", "_"))
        summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}"
        s_res = requests.get(summary_url, headers=HEADERS, timeout=TIMEOUT)
        if s_res.status_code != 200:
            return {}
        data = s_res.json()
        extract = str(data.get("extract", "")).strip()
        if not extract:
            return {}
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", extract) if len(s.strip()) > 28]
        # Extract up to 3 numeric highlights for animated metric cards
        nums = re.findall(r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*(%|percent|million|billion|trillion|miles|feet|hours|days|years|seconds|km|°|hz|mph)?", extract, flags=re.I)
        metrics = []
        for val_s, unit in nums[:3]:
            try:
                num = float(val_s.replace(",", ""))
                if 1 <= num <= 999999:
                    metrics.append(
                        {
                            "label": (unit.title() + " Figure") if unit else "Key Stat",
                            "value": int(num) if num.is_integer() else round(num, 1),
                            "unit": "%" if unit.lower() == "percent" else (unit[:3] if unit else ""),
                        }
                    )
            except ValueError:
                continue
        return {
            "wiki_title": page_title,
            "wiki_url": data.get("content_urls", {}).get("desktop", {}).get("page", ""),
            "sentences": sentences[:6],
            "metrics": metrics,
        }
    except Exception:
        return {}


def research_fresh_topic_candidates(
    target_niche: str,
    recent_niches: List[str],
    completed_ids: set,
    skip_network: bool = False,
) -> List[Dict[str, Any]]:
    """
    Gather & rank real-world topic candidates from Wikipedia, Reddit, Hacker News, and Google Trends US.
    Never repeats completed topics; actively penalizes repetitive history topics.
    """
    if skip_network:
        return []

    raw_candidates: List[Tuple[str, str, str]] = []  # (title, niche, source)
    rng = random.Random()
    picked_subs = rng.sample(RESEARCH_SUBREDDITS, k=min(3, len(RESEARCH_SUBREDDITS)))
    for sub, n_id in picked_subs:
        for title in fetch_reddit_curiosity(sub, limit=6):
            raw_candidates.append((title, n_id, f"reddit:r/{sub}"))

    for title in fetch_hacker_news_top(limit=6):
        if _is_safe_and_clean(title):
            raw_candidates.append((_clean_headline(title), "us_tech_ai", "hacker_news"))

    for trend in fetch_google_trends_us(limit=6):
        if len(trend) >= 3 and _is_safe_and_clean(f"Why {trend} matters right now"):
            raw_candidates.append((trend.strip(), target_niche, "google_trends_us"))

    scored: List[Dict[str, Any]] = []
    seen = set()
    for title, n_id, src in raw_candidates:
        norm = re.sub(r"[^a-z0-9]+", "", title.lower())
        if not norm or norm in seen:
            continue
        if any(norm[:14] in cid.replace("-", "") for cid in completed_ids if len(cid) > 6):
            continue
        seen.add(norm)
        scored.append(
            {
                "title": title,
                "niche": n_id,
                "source": src,
                "score": _score_candidate(title, n_id, recent_niches),
            }
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:8]


def build_research_dossier(topic_title: str, skip_network: bool = False) -> Dict[str, Any]:
    """Fetch real grounded Wikipedia context & numbers for a chosen topic."""
    if skip_network:
        return {}
    # Extract clean search query (first 5 meaningful words)
    query = re.sub(r"^(why|how|what if|the secret|the truth about|when)\s+", "", topic_title, flags=re.I)
    query = " ".join(query.split()[:6])
    return fetch_wikipedia_facts(query)
