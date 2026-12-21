"""
Pure Algorithmic Growth Intelligence (ZERO neural LLM model, ZERO API keys).

Implements classical CS / AI decision algorithms that think like a YouTube producer:
1. UCB1 Multi-Armed Bandit for niche, visual style, and hook formula selection.
2. Lexical Curiosity + US-RPM Trend Scorer (scores live US trend signals).
3. Multi-Criteria Hook Tournament (retention rubric without any LLM call).
4. Bayesian Reward Update from real YouTube engagement (views, likes, comments).
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Tuple

POWER_WORDS = {
    "secret", "broken", "crash", "crashed", "million", "billion", "trillion",
    "never", "hidden", "shock", "freeze", "frozen", "dead", "panic", "trap",
    "disaster", "mistake", "collapsed", "collapse", "failed", "failure",
    "suddenly", "vanish", "vanished", "why", "nobody", "stop", "truth", "paradox",
    "rogue", "fatal", "banned", "warning", "blackout", "exploded", "drift",
    "einstein", "wall street", "america", "us", "grid", "hack", "bug", "zero",
}

US_RPM_KEYWORDS = {
    "bank", "fed", "mortgage", "tax", "stock", "wall street", "ai", "chip",
    "nvidia", "apple", "grid", "power", "software", "cyber", "hack", "dollar",
    "inflation", "housing", "train", "rail", "economy", "debt", "credit",
    "insurance", "fdic", "nasa", "gps", "satellite", "energy", "nuclear",
    "internet", "cloud", "quantum", "crypto", "dollar", "trade", "shipping",
}

FILLER_OPENERS = ("welcome back", "hey guys", "in this video", "today we will", "hello everyone")


def ucb1_select(
    arms: List[str],
    stats_map: Dict[str, Dict[str, Any]],
    explore_c: float = 0.75,
) -> Tuple[str, Dict[str, float]]:
    """
    Upper Confidence Bound (UCB1) bandit algorithm.
    Balances exploiting proven winning US niches/styles/hooks vs exploring under-tested arms.
    """
    if not arms:
        raise ValueError("No arms provided to UCB1")

    total_runs = sum(max(0, int(stats_map.get(a, {}).get("runs", 0))) for a in arms) + len(arms)
    scored: Dict[str, float] = {}

    for arm in arms:
        entry = stats_map.get(arm, {})
        runs = max(0, int(entry.get("runs", 0)))
        mean_reward = float(entry.get("score", 1.0))
        if runs == 0:
            # High optimistic prior scaled by base domain prior (e.g., US RPM weight)
            ucb = mean_reward + explore_c * 2.0
        else:
            bonus = explore_c * math.sqrt(math.log(total_runs + 1) / runs)
            ucb = mean_reward + bonus
        scored[arm] = round(ucb, 4)

    winner = max(scored, key=lambda k: scored[k])
    return winner, scored


def score_trend_phrase(phrase: str, niche_keywords: List[str] | None = None) -> float:
    """Heuristic curiosity + US-RPM + visual-codeability score for a live trend phrase."""
    text = phrase.lower().strip()
    if not text or len(text) < 4:
        return 0.0

    tokens = set(re.findall(r"[a-z0-9']+", text))
    score = 0.25

    # Curiosity / emotional trigger density
    pw_hits = sum(1 for w in POWER_WORDS if w in text)
    score += min(0.45, pw_hits * 0.15)

    # US high-RPM topic signal
    rpm_hits = sum(1 for w in US_RPM_KEYWORDS if w in text)
    score += min(0.40, rpm_hits * 0.12)

    # Numbers create instant credibility & CTR lift
    if any(ch.isdigit() for ch in text):
        score += 0.18

    # Niche relevance overlap
    if niche_keywords:
        kw_tokens = set(re.findall(r"[a-z0-9']+", " ".join(niche_keywords).lower()))
        overlap = len(tokens & kw_tokens)
        score += min(0.30, overlap * 0.10)

    # Prefer crisp topic lengths (good for titles & 3-4 word thumbnails)
    word_count = len(text.split())
    if 2 <= word_count <= 9:
        score += 0.15
    elif word_count > 14:
        score -= 0.15

    return round(max(0.0, score), 4)


def rank_live_trends(trends: Dict[str, List[str]], niche_keywords: List[str] | None = None) -> List[Tuple[str, float]]:
    """Combine and rank live US trend signals deterministically."""
    seen = set()
    ranked: List[Tuple[str, float]] = []
    for source_list in trends.values():
        for phrase in source_list:
            norm = phrase.strip().lower()
            if not norm or norm in seen:
                continue
            seen.add(norm)
            ranked.append((phrase.strip(), score_trend_phrase(phrase, niche_keywords)))
    ranked.sort(key=lambda pair: pair[1], reverse=True)
    return ranked


def score_hook_retention(hook_text: str, formula: str, hook_stats: Dict[str, Dict[str, Any]]) -> float:
    """
    Algorithmic 3-second retention rubric.
    Rewards concrete numbers, punchy cadence, power words, open-loop tension, and bans fluff intros.
    """
    text = hook_text.strip()
    lower = text.lower()
    words = text.split()
    wc = len(words)

    base = float(hook_stats.get(formula, {}).get("score", 1.0))

    # Penalty for slow YouTube death-sentences
    if any(lower.startswith(op) for op in FILLER_OPENERS):
        base -= 0.80

    # Ideal spoken 3-6 second cold open
    if 10 <= wc <= 28:
        base += 0.35
    elif wc < 7 or wc > 40:
        base -= 0.25

    # Concrete numbers / dollar figures / percentages
    if re.search(r"(\$\d|\d+%|\d+\s?(seconds|minutes|hours|days|miles|years|million|billion|x\b))", lower):
        base += 0.30
    elif any(ch.isdigit() for ch in text):
        base += 0.15

    # Power word tension
    pw_hits = sum(1 for w in POWER_WORDS if w in lower)
    base += min(0.35, pw_hits * 0.12)

    # Open-loop / contrast markers
    if any(marker in lower for marker in ("—", "?", "but ", "yet ", "until ", "what if", "imagine ")):
        base += 0.18

    return round(base, 4)


def run_algorithmic_hook_tournament(
    base_hook: str,
    title: str,
    part_num: int,
    total_parts: int,
    hook_stats: Dict[str, Dict[str, Any]],
) -> Tuple[str, str, List[Dict[str, Any]]]:
    """Generate competing hook candidates and pick the deterministic highest-scoring winner."""
    subject = title.split(":")[0].strip()
    candidates = [
        ("shock_stat", base_hook),
        ("contradiction", f"Most people completely miss the truth about {subject.lower()}. {base_hook}"),
        (
            "stakes_countdown",
            f"Stop and picture this for 30 seconds: {base_hook}"
            if part_num == 1
            else f"Episode {part_num} of {total_parts}—now the real failure begins. {base_hook}",
        ),
    ]
    if part_num > 1:
        candidates.append(
            ("mystery_gap", f"Last episode exposed the setup—yet nobody expected what broke next. {base_hook}")
        )

    evaluated = []
    for formula, text in candidates:
        s = score_hook_retention(text, formula, hook_stats)
        evaluated.append({"formula": formula, "score": s, "text": text})

    evaluated.sort(key=lambda item: item["score"], reverse=True)
    winner = evaluated[0]
    return winner["formula"], winner["text"], evaluated


def score_title_ctr(title: str) -> float:
    """Estimate YouTube Home-feed CTR quality purely algorithmically."""
    clean = title.strip()
    lower = clean.lower()
    score = 1.0

    # Length sweet spot for desktop + mobile YouTube cards
    if 34 <= len(clean) <= 62:
        score += 0.35
    elif len(clean) > 78:
        score -= 0.25

    # Don't lead with "Part 2" — tuck episode number at the end
    if re.match(r"^(part|ep\.?|episode)\s*\d+", lower):
        score -= 0.60

    if any(ch.isdigit() for ch in clean):
        score += 0.18
    if any(w in lower for w in POWER_WORDS):
        score += 0.25
    if "?" in clean or "—" in clean or ":" in clean:
        score += 0.12
    return round(score, 4)


def compute_video_reward(views: int, likes: int, comments: int) -> float:
    """
    Compute normalized algorithmic reward from real YouTube metrics.
    Heavily rewards comment velocity (huge algorithm signal for 'What Would You Do?' & US debates).
    """
    v = max(0, int(views))
    l = max(0, int(likes))
    c = max(0, int(comments))
    if v == 0:
        return 1.0
    like_rate = l / v
    comment_rate = c / v
    reach_score = math.log10(v + 10) / 4.0  # ~0.25 at 0, ~1.0 at 10k, ~1.5 at 1M
    engagement_score = (like_rate * 8.0) + (comment_rate * 25.0)
    return round(max(0.25, min(3.5, 0.6 + reach_score + engagement_score)), 4)


def update_bandit_score(entry: Dict[str, Any], reward: float, learning_rate: float = 0.25) -> None:
    """Exponential moving average reward update for continuous algorithmic learning."""
    old = float(entry.get("score", 1.0))
    entry["score"] = round((1.0 - learning_rate) * old + learning_rate * reward, 4)
