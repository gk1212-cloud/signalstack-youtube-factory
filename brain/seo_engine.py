"""
Dedicated Algorithmic YouTube SEO & Packaging Engine (ZERO LLM, $0).

Implements real YouTuber SEO best practices:
1. Live US YouTube Autocomplete mining across 3 high-intent query templates.
2. 4-tier tag hierarchy packed cleanly under YouTube's 500-character limit:
   - Tier 1: Exact-Match Core (topic & primary entity)
   - Tier 2: Long-Tail Question/Search Queries (autocomplete + "why/how/what if")
   - Tier 3: Format & Story Intent ("animated explainer", "part 1", "shorts")
   - Tier 4: Broad US Category Anchors (niche + "usa", "story", "explained")
3. Algorithmic SEO Health Score (0-100) + Description Alignment Check.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from brain.trend_radar import fetch_youtube_autocomplete

STYLE_INTENT_TAGS: Dict[str, List[str]] = {
    "history_story": ["invention story", "american history", "history explained", "how it was invented"],
    "what_if": ["what if scenario", "what if america", "alternate future", "chain reaction explained"],
    "what_would_you_do": ["what would you do", "survival dilemma", "decision game", "pick a b or c"],
    "fireship": ["tech explained fast", "coding disaster", "software engineering", "programming story"],
    "vox": ["deep dive documentary", "map explainer", "us geography", "explained"],
    "3b1b": ["math explained visually", "physics mystery", "science explained", "visual math"],
    "dataviz": ["data visualization", "rankings explained", "by the numbers", "us data"],
    "sysdesign": ["system design", "how systems work", "engineering breakdown", "tech architecture"],
    "shorts_quiz": ["trivia challenge", "quick quiz", "did you know", "mind blowing facts"],
    "character_explainer": ["animated explainer", "character skit explainer", "learn with animation", "story explainer"],
}


def _clean_tag(raw: str) -> str:
    t = re.sub(r"[^a-zA-Z0-9\s\-&'$]", " ", str(raw or "")).lower()
    t = re.sub(r"\s+", " ", t).strip()
    return t[:52]


def _extract_core_subject(title: str) -> str:
    t = re.sub(r"\(ep\.?\s*\d+.*?\)", "", title, flags=re.I)
    t = re.sub(r"#shorts", "", t, flags=re.I)
    t = t.split(":")[0].split("—")[0].strip()
    t = re.sub(r"^(how|why|what if|the story of|the hidden system behind|your)\s+", "", t, flags=re.I).strip()
    words = [w for w in t.split() if len(w) > 1][:5]
    return " ".join(words).lower()


def mine_autocomplete_tags(
    subject: str,
    style: str,
    skip_network: bool = False,
) -> List[str]:
    """Pull free US YouTube autocomplete phrases for high-intent long-tail SEO tags."""
    if skip_network or not subject:
        return []
    queries = [subject]
    if style == "what_if":
        queries.append(f"what if {subject}")
    elif style == "what_would_you_do":
        queries.append(f"what to do {subject}")
    else:
        queries.append(f"how {subject} works")
        queries.append(f"why {subject}")

    found: List[str] = []
    seen = set()
    for q in queries[:3]:
        for phrase in fetch_youtube_autocomplete(q, limit=6):
            ct = _clean_tag(phrase)
            if ct and ct not in seen and 2 <= len(ct.split()) <= 6:
                seen.add(ct)
                found.append(ct)
    return found[:12]


def build_tiered_tags(
    series: Dict[str, Any],
    part_num: int,
    total_parts: int,
    is_oneshot: bool,
    max_chars: int = 460,
    skip_network: bool = False,
) -> Tuple[List[str], Dict[str, List[str]]]:
    """Build deduplicated 4-tier YouTube SEO tags strictly under the character budget."""
    title = series.get("title", "")
    style = series.get("style", "vox")
    niche_label = series.get("niche", "").replace("_", " ")
    subject = _extract_core_subject(title)
    keywords = [_clean_tag(k) for k in series.get("keywords", []) if _clean_tag(k)]

    tier1_exact = [
        _clean_tag(subject),
        *keywords[:3],
    ]
    live_longtail = mine_autocomplete_tags(subject, style, skip_network=skip_network)
    if style == "what_if":
        fallback_lt = [
            f"what happens if {subject}",
            f"{subject} timeline",
            f"{subject} explained",
        ]
    elif style == "what_would_you_do":
        fallback_lt = [
            f"what to do {subject}",
            f"{subject} guide",
            f"survive {subject}",
        ]
    else:
        fallback_lt = [
            f"how {subject} works",
            f"why {subject} matters",
            f"{subject} explained",
        ]
    tier2_longtail = [
        *live_longtail[:6],
        *[_clean_tag(q) for q in fallback_lt],
    ]
    tier3_format = [
        *STYLE_INTENT_TAGS.get(style, ["animated explainer"]),
        "animated explainer",
        "storytelling",
        "youtube shorts" if is_oneshot else f"episode {part_num}",
        "full story" if is_oneshot else f"part {part_num} of {total_parts}",
    ]
    tier4_broad = [
        _clean_tag(niche_label),
        _clean_tag(series.get("domain", "")),
        "usa",
        "america",
        "explained",
        "documentary",
    ]

    tiers_raw = {
        "tier1_exact": tier1_exact,
        "tier2_longtail": tier2_longtail,
        "tier3_format": tier3_format,
        "tier4_broad": tier4_broad,
    }

    final_tags: List[str] = []
    tiers_used: Dict[str, List[str]] = {k: [] for k in tiers_raw}
    seen = set()
    used_chars = 0

    for tier_name, items in tiers_raw.items():
        for raw in items:
            tag = _clean_tag(raw)
            if not tag or len(tag) < 2 or tag in seen:
                continue
            cost = len(tag) + (1 if final_tags else 0)
            if used_chars + cost > max_chars:
                continue
            seen.add(tag)
            final_tags.append(tag)
            tiers_used[tier_name].append(tag)
            used_chars += cost

    return final_tags, tiers_used


def score_seo_package(
    title: str,
    description: str,
    tags: List[str],
    tiers: Dict[str, List[str]],
    hashtags: List[str],
) -> Dict[str, Any]:
    """Compute a transparent 0-100 YouTube SEO health score."""
    score = 0
    notes: List[str] = []

    tag_chars = sum(len(t) for t in tags) + max(0, len(tags) - 1)
    # 1. Tag budget utilization (max 25)
    if 260 <= tag_chars <= 480:
        score += 25
    elif 150 <= tag_chars < 260:
        score += 18
        notes.append("Could pack a few more relevant long-tail tags.")
    else:
        score += 10

    # 2. Long-tail query coverage (max 20)
    lt_count = len(tiers.get("tier2_longtail", []))
    score += min(20, lt_count * 4)

    # 3. Title keyword alignment & sweet spot (max 25)
    t_len = len(title)
    if 30 <= t_len <= 68:
        score += 15
    else:
        score += 8
        notes.append("Title length slightly outside 30-68 char CTR sweet spot.")
    t_low = title.lower()
    if any(tok in t_low for t in tiers.get("tier1_exact", [])[:2] for tok in t.split() if len(tok) > 3):
        score += 10

    # 4. First 2 lines of description contain core keyword (max 20)
    first_two = " ".join(description.splitlines()[:3]).lower()
    if any(tok in first_two for t in tiers.get("tier1_exact", [])[:2] for tok in t.split() if len(tok) > 3):
        score += 20
    else:
        score += 8
        notes.append("Add primary keyword to first 2 lines of description.")

    # 5. Optimal hashtag count 3-5 (max 10)
    if 3 <= len(hashtags) <= 5:
        score += 10
    else:
        score += 5

    return {
        "seo_score": min(100, score),
        "tag_count": len(tags),
        "tag_chars": tag_chars,
        "notes": notes,
    }
