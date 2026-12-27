"""Director translating any SignalStack story into a fast BeanWorld painted cartoon Short.

Automatically picks:
  - Hero illustrated prop (olive, popcorn, card, clock, rocket, coin, bulb, phone, coffee, cash)
  - 6 fast, distinct painted 3D perspective shots with whip-pan cuts & reaction holds
  - Expressive bean cast roles, expressions, plaques, whiteboard chart bars, and stamps
  - Distinct free Edge-TTS neural voices per character
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

BEAN_VOICES: Dict[str, str] = {
    "ceo": "en-US-ChristopherNeural",
    "crew": "en-US-AvaNeural",
    "passenger": "en-US-BrianNeural",
    "host": "en-US-AndrewNeural",
    "skeptic": "en-US-GuyNeural",
}


def _pick_prop(active: Dict[str, Any]) -> str:
    text = f"{active.get('title', '')} {active.get('domain', '')} {' '.join(active.get('keywords', []))}".lower()
    mapping = [
        (("olive", "salad", "airline"), "olive"),
        (("popcorn", "movie", "theater", "decoy"), "popcorn"),
        (("coffee", "latte", "bean", "starbucks"), "coffee"),
        (("card", "credit", "swipe", "fee", "bank"), "card"),
        (("apollo", "space", "rocket", "astronaut", "mars", "nasa"), "rocket"),
        (("y2k", "clock", "midnight", "time", "2038", "sleep"), "clock"),
        (("phone", "app", "netflix", "blockbuster", "screen", "internet"), "phone"),
        (("brain", "memory", "doorway", "idea", "mind", "psychology"), "bulb"),
        (("coin", "dollar", "million", "billion", "price", "money"), "coin"),
    ]
    for keys, prop in mapping:
        if any(k in text for k in keys):
            return prop
    return "cash"


def _compact_stamp(raw: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9$%+?!.,'&/\s-]", "", str(raw or "")).strip().upper()
    words = cleaned.split()
    if not words:
        return fallback
    return " ".join(words[:3])[:16]


def _extract_hero_stat(part_data: Dict[str, Any], fallback: str = "TRUE!") -> str:
    metrics = part_data.get("metrics") or []
    if metrics and isinstance(metrics[0], dict):
        val = metrics[0].get("value", "")
        unit = str(metrics[0].get("unit", "")).strip()
        if str(val) != "":
            if unit == "$":
                return f"${val}"[:8]
            if unit.endswith("$"):
                return f"${val}{unit[:-1]}"[:8]
            return f"{val}{unit}"[:8]
    return fallback


def _extract_plaque(active: Dict[str, Any]) -> str:
    m = re.search(r"\b(19\d{2}|20\d{2})\b", f"{active.get('title', '')} {json_text_hint(active)}")
    if m:
        return f"{m.group(1)} • FACT"
    return "TRUE STORY"


def json_text_hint(active: Dict[str, Any]) -> str:
    parts = active.get("parts") or []
    if not parts:
        return ""
    return " ".join(str(parts[0].get(k, "")) for k in ("hook_stat", "conflict"))


def _split_tight_line(text: str, max_words: int = 15) -> str:
    words = re.sub(r"\s+", " ", (text or "").replace("—", " - ")).strip().split()
    return " ".join(words[:max_words])


def build_bean_show_spec(
    active: Dict[str, Any],
    part_data: Dict[str, Any],
    part_num: int,
    total_parts: int,
    winning_hook: str,
    prev_summary: Optional[str],
    is_oneshot: bool,
    aspect_ratio: str,
    style_cfg: Dict[str, Any],
    brand: str = "SIGNALSTACK",
) -> Dict[str, Any]:
    """Build a complete BeanWorld show spec consumed by renderer/bean_world_engine.html."""
    prop = _pick_prop(active)
    plaque = _extract_plaque(active)
    hero_stat = _extract_hero_stat(part_data, "100%")
    short_title = active.get("short_title") or active.get("title", "True Story")
    thumb_stamp = _compact_stamp(active.get("thumb_text", ""), "WAIT WHAT?!")

    hook_text = _split_tight_line(winning_hook or part_data.get("hook_stat") or short_title, 16)
    conflict_text = _split_tight_line(part_data.get("conflict") or "", 18)
    fact_text = _split_tight_line(part_data.get("visual_fact") or conflict_text, 16)
    twist_text = _split_tight_line(part_data.get("breakthrough") or "", 16)
    cliff_text = _split_tight_line(part_data.get("cliffhanger") or "Follow for more wild true stories!", 14)

    metrics = part_data.get("metrics") or []
    bars = part_data.get("bars") or [
        {"label": str(m.get("label", f"M{i+1}"))[:8], "value": float(m.get("value", 25)) if str(m.get("value", "")).replace(".", "", 1).isdigit() else (i + 1) * 30}
        for i, m in enumerate(metrics[:3])
    ]
    if len(bars) < 3:
        bars = [{"label": "START", "value": 24}, {"label": "SHIFT", "value": 58}, {"label": "IMPACT", "value": 95}]

    stamp_tags = [
        _compact_stamp(m.get("label", ""), f"FACT {i+1}") if isinstance(m, dict) else f"FACT {i+1}"
        for i, m in enumerate(metrics[:3])
    ]
    while len(stamp_tags) < 3:
        stamp_tags.append(["PLOT TWIST", "REAL COST", "WHO KNEW?"][len(stamp_tags)])

    scenes: List[Dict[str, Any]] = [
        {
            "id": "bw_hook",
            "label": "Hook",
            "shot": "cabin_wide",
            "speaker": "crew",
            "expr": "shock",
            "prop": prop,
            "stamp": thumb_stamp,
            "narration": hook_text,
            "sfx": "boom",
        },
        {
            "id": "bw_setup",
            "label": "The Setup",
            "shot": "office_desk",
            "speaker": "ceo",
            "expr": "smug",
            "prop": prop,
            "plaque": plaque,
            "stamp": " ".join(_compact_stamp(part_data.get("subtitle", ""), "THE MOVE").split()[:2]),
            "narration": conflict_text,
            "sfx": "whoosh",
        },
        {
            "id": "bw_proof",
            "label": "The Numbers",
            "shot": "math_board",
            "speaker": "host",
            "expr": "happy",
            "prop": prop,
            "board_title": _compact_stamp(short_title, "THE REAL MATH"),
            "bars": bars[:3],
            "stamp": _compact_stamp(f"{hero_stat} SHOCK", "THE PROOF"),
            "narration": fact_text,
            "sfx": "chime",
        },
        {
            "id": "bw_react",
            "label": "Reaction",
            "shot": "seat_close",
            "speaker": "passenger",
            "expr": "happy",
            "stamp": "WAIT A SEC...",
            "narration": twist_text,
            "sfx": "pop",
        },
        {
            "id": "bw_twist",
            "label": "Plot Twist",
            "shot": "airport_modern",
            "speaker": "passenger",
            "expr": "shock",
            "stamps": stamp_tags[:3],
            "narration": _split_tight_line(f"Look at those numbers: {short_title}.", 12),
            "sfx": "whoosh",
        },
        {
            "id": "bw_finale",
            "label": "Payoff",
            "shot": "gold_hero",
            "speaker": "ceo",
            "expr": "wink",
            "prop": prop,
            "pedestal": hero_stat,
            "stamp": "FOLLOW FOR MORE",
            "narration": cliff_text,
            "sfx": "chime",
        },
    ]

    # Avoid blank narration on any scene
    for sc in scenes:
        if not sc["narration"].strip():
            sc["narration"] = short_title

    return {
        "mode": "bean_world",
        "title": active.get("title", short_title),
        "short_title": short_title,
        "prop": prop,
        "badge": brand,
        "aspect_ratio": aspect_ratio,
        "scenes": scenes,
    }
