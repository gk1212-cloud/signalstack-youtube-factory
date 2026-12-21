"""
Pure Algorithmic Character Skit Director (ZERO LLM model, ZERO API keys).

Converts ANY series part or one-shot Short produced by the JARVIS brain into a
multi-voice, back-and-forth animated cast skit with:
- Niche-matched casting (Alex, Sam, Dr. Maya, Exec)
- Natural dialogue alternation & concise floating speech bubbles
- Moods, arm gestures, entrance choreography, and reaction icons (?, !, idea, sweat)
- Dynamic data-driven stage boards (flooded_mine, steam_piston, timeline, impact_bars,
  choices A/B/C, code_terminal, diagram_flow, hook_stat, cliffhanger)
- Automatic Part N continuity bridges ("Last time we saw...")
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

CAST_VOICES: Dict[str, str] = {
    "alex": "en-US-AndrewNeural",
    "sam": "en-US-BrianNeural",
    "maya": "en-US-AvaNeural",
    "exec": "en-US-ChristopherNeural",
}


def _select_cast_pair(niche: str, style: str) -> Dict[str, str]:
    """Deterministically pick host, skeptic/viewer stand-in, and domain expert for any topic."""
    if niche in {"us_money_econ", "dilemma_survival"} or style == "what_would_you_do":
        return {"host": "alex", "skeptic": "sam", "expert": "exec"}
    if niche in {"inventions_history", "math_cs_mysteries", "us_tech_ai"} or style in {"3b1b", "fireship", "sysdesign", "history_story"}:
        return {"host": "alex", "skeptic": "sam", "expert": "maya"}
    return {"host": "alex", "skeptic": "sam", "expert": "maya"}


TRAILING_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "of", "to", "in", "on", "at",
    "for", "with", "by", "from", "was", "were", "is", "are", "kept", "had",
}


def _make_bubble(text: str, max_len: int = 38) -> str:
    """Distill a sentence into a punchy comic speech bubble algorithmically."""
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    if not clean:
        return "Whoa—wait a second!"
    first = re.split(r"(?<=[.!?—])\s+", clean)[0].strip()
    if len(first) <= max_len:
        return first
    words = first.split()
    out = []
    cur = 0
    for w in words:
        if cur + len(w) + (1 if out else 0) > max_len - 1:
            break
        out.append(w)
        cur += len(w) + 1
    while len(out) > 2 and out[-1].lower().strip(",;:-—") in TRAILING_STOPWORDS:
        out.pop()
    res = " ".join(out).rstrip(",;:-—")
    if res and res[-1] not in ".!?":
        res += "…"
    return res


def _build_dynamic_board(
    part_data: Dict[str, Any],
    series: Dict[str, Any],
    slot: str,
    part_num: int,
    total_parts: int,
    is_oneshot: bool,
) -> Dict[str, Any]:
    """Pick the best animated stage board visualization for this scene beat."""
    title_l = series.get("title", "").lower()
    sub = part_data.get("subtitle", series.get("short_title", "KEY FACT"))

    if slot == "hook":
        if "steam engine" in title_l and part_num == 1:
            return {"type": "flooded_mine", "title": "1712: THE FLOODED MINE CRISIS"}
        if "steam engine" in title_l and part_num == 2:
            return {"type": "steam_piston", "title": "LIVE STEAM PISTON • 250 PSI"}
        metrics = part_data.get("metrics") or []
        top_m = metrics[0] if metrics else {"label": "SCALE", "value": 98, "unit": "%"}
        return {
            "type": "hook_stat",
            "title": (f"ONE SHOT • {series.get('domain', 'US EXPLAINER')}" if is_oneshot else f"PART {part_num}/{total_parts} • {series.get('domain', 'US EXPLAINER')}").upper()[:34],
            "stat_value": f"{top_m.get('value', '')}{top_m.get('unit', '')}",
            "stat_label": str(top_m.get("label", sub)).upper()[:24],
            "sub_text": str(sub)[:38],
        }

    if slot == "conflict":
        if part_data.get("code_lines"):
            return {"type": "code_terminal", "title": "INSIDE THE CODE", "code_lines": part_data["code_lines"][:5]}
        if part_data.get("timeline"):
            return {"type": "timeline", "title": sub.upper()[:32], "timeline": part_data["timeline"][:4]}
        if "steam engine" in title_l and part_num == 1:
            return {"type": "flooded_mine", "title": "WHY EARLY PUMPS FAILED"}
        if "steam engine" in title_l and part_num == 2:
            return {"type": "steam_piston", "title": "HOW PRESSURE BECOMES MOTION"}
        if part_data.get("diagram_nodes"):
            return {"type": "diagram_flow", "title": "SYSTEM CHAIN REACTION", "nodes": part_data["diagram_nodes"][:5]}
        metrics = part_data.get("metrics") or []
        return {
            "type": "impact_bars",
            "title": sub.upper()[:32],
            "bars": [
                {"label": str(m.get("label", "Metric"))[:18], "value": min(100, max(10, abs(float(m.get("value", 50))))), "display": f"{m.get('value')}{m.get('unit', '')}"}
                for m in metrics[:3]
            ],
        }

    if slot == "mechanism":
        if part_data.get("choices") and series.get("style") == "what_would_you_do":
            return {
                "type": "choices",
                "title": "PICK YOUR MOVE: A, B, OR C",
                "choices": part_data["choices"][:3],
            }
        if "steam engine" in title_l and part_num == 2:
            return {"type": "steam_piston", "title": "LIVE STEAM PISTON • 250 PSI"}
        if part_data.get("diagram_nodes"):
            return {"type": "diagram_flow", "title": "HOW IT ACTUALLY WORKS", "nodes": part_data["diagram_nodes"][:5]}
        if part_data.get("bars"):
            raw = part_data["bars"][:4]
            mx = max(abs(float(b.get("value", 1))) for b in raw) or 1
            return {
                "type": "impact_bars",
                "title": "BY THE NUMBERS",
                "bars": [
                    {"label": str(b.get("label", ""))[:18], "value": round((abs(float(b.get("value", 0))) / mx) * 100), "display": str(b.get("value", ""))}
                    for b in raw
                ],
            }
        if part_data.get("timeline"):
            return {"type": "timeline", "title": "STEP-BY-STEP ARC", "timeline": part_data["timeline"][:4]}
        metrics = part_data.get("metrics") or []
        return {
            "type": "impact_bars",
            "title": "REAL-WORLD SCALE",
            "bars": [
                {"label": str(m.get("label", "Stat"))[:18], "value": min(100, max(12, abs(float(m.get("value", 50))) % 101)), "display": f"{m.get('value')}{m.get('unit', '')}"}
                for m in metrics[:3]
            ],
        }

    if slot == "cliffhanger":
        if is_oneshot:
            return {
                "type": "cliffhanger",
                "title": "FULL STORY COMPLETE",
                "headline": "WATCH MORE ON CHANNEL",
                "subline": series.get("short_title", series.get("title", ""))[:32].upper(),
            }
        if part_num < total_parts:
            next_sub = series["parts"][part_num].get("subtitle", "What Breaks Next") if part_num < len(series.get("parts", [])) else "The Finale"
            return {
                "type": "cliffhanger",
                "title": "COMING UP NEXT",
                "headline": f"NEXT: EPISODE {part_num + 1}",
                "subline": str(next_sub).upper()[:34],
            }
        return {
            "type": "cliffhanger",
            "title": "SERIES FINALE",
            "headline": "COMMENT NEXT TOPIC!",
            "subline": "SUBSCRIBE FOR PART 1 TOMORROW",
        }

    return {"type": "hook_stat", "title": "KEY INSIGHT", "stat_value": "!", "stat_label": "PAYOFF", "sub_text": str(sub)[:38]}


def build_character_show_spec(
    series: Dict[str, Any],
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
    """Build a complete multi-voice character skit payload consumable by character_engine.html."""
    roles = _select_cast_pair(series.get("niche", ""), series.get("style", ""))
    host, skeptic, expert = roles["host"], roles["skeptic"], roles["expert"]
    badge_top = "ONE SHOT • NO PARTS" if is_oneshot else f"PART {part_num} OF {total_parts}"

    left_x = 195 if aspect_ratio == "16:9" else 175
    right_x = 1085 if aspect_ratio == "16:9" else 545

    scenes: List[Dict[str, Any]] = []

    if is_oneshot:
        p1 = series["parts"][0]
        p2 = series["parts"][1] if len(series["parts"]) > 1 else p1
        p3 = series["parts"][-1]
        scenes = [
            {
                "id": "skit_os_hook",
                "label": "Hook",
                "badge": badge_top,
                "speaker": skeptic,
                "bubble": _make_bubble(f"Wait—{p1.get('hook_stat', '')}"),
                "narration": f"{p1.get('hook_stat', '')} Wait, how is that even possible?",
                "sfx": "whoosh",
                "board": _build_dynamic_board(p1, series, "hook", 1, 1, True),
                "cast": [
                    {"id": skeptic, "x": left_x, "facing": 1, "gesture": "shrug", "mood": "shocked", "reaction": "question", "enterFrom": "left"},
                    {"id": host, "x": right_x, "facing": -1, "gesture": "point_board", "mood": "happy", "enterFrom": "right"},
                ],
            },
            {
                "id": "skit_os_problem",
                "label": "The Setup",
                "badge": "01 / SETUP",
                "speaker": host,
                "bubble": _make_bubble(p1.get("visual_fact", p1.get("subtitle", ""))),
                "narration": p1.get("conflict", ""),
                "sfx": "pop",
                "board": _build_dynamic_board(p1, series, "conflict", 1, 1, True),
                "cast": [
                    {"id": skeptic, "x": left_x, "facing": 1, "gesture": "panic", "mood": "worried", "reaction": "alert"},
                    {"id": host, "x": right_x, "facing": -1, "gesture": "point_board", "mood": "smug", "reaction": "idea"},
                ],
            },
            {
                "id": "skit_os_mech",
                "label": "How It Works",
                "badge": "02 / MECHANISM",
                "speaker": expert,
                "bubble": _make_bubble(p2.get("breakthrough", p2.get("subtitle", ""))),
                "narration": p2.get("breakthrough", ""),
                "sfx": "riser",
                "board": _build_dynamic_board(p2, series, "mechanism", 2, 3, True),
                "cast": [
                    {"id": skeptic, "x": left_x, "facing": 1, "gesture": "wave", "mood": "shocked", "reaction": "sweat"},
                    {"id": expert, "x": right_x, "facing": -1, "gesture": "point_board", "mood": "happy", "reaction": "idea", "enterFrom": "right"},
                ],
            },
            {
                "id": "skit_os_payoff",
                "label": "The Verdict",
                "badge": "FULL PAYOFF",
                "speaker": host,
                "bubble": _make_bubble("Full story—zero parts!"),
                "narration": f"{p3.get('breakthrough', '')} Subscribe for daily animated US explainers!",
                "sfx": "boom",
                "board": _build_dynamic_board(p3, series, "cliffhanger", 1, 1, True),
                "cast": [
                    {"id": host, "x": left_x, "facing": 1, "gesture": "wave", "mood": "happy"},
                    {"id": expert, "x": right_x, "facing": -1, "gesture": "explain", "mood": "happy"},
                ],
            },
        ]
    else:
        # Scene 1: Cold-open character hook
        scenes.append(
            {
                "id": "skit_hook",
                "label": "Cold Open Hook",
                "badge": badge_top,
                "speaker": skeptic,
                "bubble": _make_bubble(winning_hook),
                "narration": winning_hook,
                "sfx": "whoosh",
                "board": _build_dynamic_board(part_data, series, "hook", part_num, total_parts, False),
                "cast": [
                    {"id": skeptic, "x": left_x, "facing": 1, "gesture": "shrug", "mood": "shocked", "reaction": "question", "enterFrom": "left"},
                    {"id": host, "x": right_x, "facing": -1, "gesture": "point_board", "mood": "happy", "enterFrom": "right"},
                ],
            }
        )

        # Scene 2 (Part 2+): Explicit Part N-1 -> Part N continuity bridge!
        if part_num > 1 and prev_summary:
            scenes.append(
                {
                    "id": "skit_recap",
                    "label": "Quick Recap Bridge",
                    "badge": f"PREVIOUSLY • EP. {part_num - 1}",
                    "speaker": host,
                    "bubble": f"Quick recap from Part {part_num - 1}!",
                    "narration": f"Quick recap from Part {part_num - 1}: {prev_summary} Now here's where things get crazy.",
                    "sfx": "pop",
                    "board": _build_dynamic_board(part_data, series, "conflict", part_num, total_parts, False),
                    "cast": [
                        {"id": skeptic, "x": left_x, "facing": 1, "gesture": "idle", "mood": "curious"},
                        {"id": host, "x": right_x, "facing": -1, "gesture": "explain", "mood": "smug", "reaction": "idea"},
                    ],
                }
            )

        # Scene 3: Core Conflict (story-driven stakes & tension)
        scenes.append(
            {
                "id": "skit_conflict",
                "label": "The Stakes",
                "badge": "ACT 1 • THE STAKES",
                "speaker": host,
                "bubble": _make_bubble(part_data.get("visual_fact", part_data.get("subtitle", ""))),
                "narration": f"Here's why this matters in real life: {part_data.get('conflict', '')}",
                "sfx": "pop",
                "board": _build_dynamic_board(part_data, series, "conflict", part_num, total_parts, False),
                "cast": [
                    {"id": skeptic, "x": left_x, "facing": 1, "gesture": "panic", "mood": "worried", "reaction": "alert"},
                    {"id": host, "x": right_x, "facing": -1, "gesture": "point_board", "mood": "curious"},
                ],
            }
        )

        # Extra Deep-Dive Act (Long-Form 16:9 only — makes videos substantially deeper!)
        if aspect_ratio == "16:9" and part_data.get("deep_dive"):
            scenes.append(
                {
                    "id": "skit_deep_dive",
                    "label": "Deep Dive",
                    "badge": "ACT 2 • DEEP DIVE",
                    "speaker": expert,
                    "bubble": _make_bubble(part_data.get("subtitle", "Zooming in deeper")),
                    "narration": part_data["deep_dive"],
                    "sfx": "pop",
                    "board": _build_dynamic_board(part_data, series, "conflict", part_num, total_parts, False),
                    "cast": [
                        {"id": host, "x": left_x, "facing": 1, "gesture": "idle", "mood": "curious"},
                        {"id": expert, "x": right_x, "facing": -1, "gesture": "point_board", "mood": "happy", "enterFrom": "right"},
                    ],
                }
            )

        # Scene 4: Expert enters & breaks down the mechanism / A-B-C choice board!
        is_choice = bool(part_data.get("choices") and series.get("style") == "what_would_you_do")
        scenes.append(
            {
                "id": "skit_mechanism",
                "label": "Your Choice" if is_choice else "Escalation & Proof",
                "badge": "DECISION POINT" if is_choice else ("ACT 3 • PROOF & DATA" if aspect_ratio == "16:9" else "ACT 2 • PROOF"),
                "speaker": expert,
                "bubble": _make_bubble("Pick A, B, or C right now!" if is_choice else part_data.get("visual_fact", "")),
                "narration": (
                    part_data.get("breakthrough", "")
                    if is_choice
                    else f"Then things escalated fast: {part_data.get('visual_fact', '')}"
                ),
                "sfx": "tick" if is_choice else "riser",
                "board": _build_dynamic_board(part_data, series, "mechanism", part_num, total_parts, False),
                "cast": [
                    {"id": skeptic, "x": left_x, "facing": 1, "gesture": "wave", "mood": "shocked", "reaction": "sweat"},
                    {"id": expert, "x": right_x, "facing": -1, "gesture": "point_board", "mood": "happy", "reaction": "idea", "enterFrom": "right"},
                ],
            }
        )

        # Extra Counterpoint Beat (Long-Form 16:9 only — skeptic pushes back like a real human!)
        if aspect_ratio == "16:9" and part_data.get("counterpoint"):
            scenes.append(
                {
                    "id": "skit_counterpoint",
                    "label": "The Counter-Argument",
                    "badge": "WAIT A SECOND...",
                    "speaker": skeptic,
                    "bubble": _make_bubble(part_data["counterpoint"]),
                    "narration": part_data["counterpoint"],
                    "sfx": "tick",
                    "board": _build_dynamic_board(part_data, series, "hook", part_num, total_parts, False),
                    "cast": [
                        {"id": skeptic, "x": left_x, "facing": 1, "gesture": "shrug", "mood": "curious", "reaction": "question"},
                        {"id": expert, "x": right_x, "facing": -1, "gesture": "idle", "mood": "smug"},
                    ],
                }
            )

        # Scene 5: Turning Point / Aha! Twist
        scenes.append(
            {
                "id": "skit_twist",
                "label": "The Turning Point",
                "badge": "ACT 4 • THE TWIST" if aspect_ratio == "16:9" else "THE TWIST",
                "speaker": host,
                "bubble": _make_bubble(part_data.get("breakthrough", "")),
                "narration": f"And here is the twist nobody expected: {part_data.get('breakthrough', '')}",
                "sfx": "chime",
                "board": _build_dynamic_board(part_data, series, "mechanism", part_num, total_parts, False),
                "cast": [
                    {"id": host, "x": left_x, "facing": 1, "gesture": "point_board", "mood": "happy", "reaction": "idea"},
                    {"id": expert, "x": right_x, "facing": -1, "gesture": "explain", "mood": "happy"},
                ],
            }
        )

        # Scene 6: Cliffhanger / Next Episode Tease
        scenes.append(
            {
                "id": "skit_cliff",
                "label": "Next Part Tease" if part_num < total_parts else "Series Finale",
                "badge": f"UP NEXT • PART {part_num + 1}/{total_parts}" if part_num < total_parts else f"FINALE • PART {part_num}/{total_parts}",
                "speaker": skeptic,
                "bubble": _make_bubble(
                    f"Wait—what happens in Part {part_num + 1}?" if part_num < total_parts else "Drop our next US topic!"
                ),
                "narration": part_data.get("cliffhanger", ""),
                "sfx": "boom",
                "board": _build_dynamic_board(part_data, series, "cliffhanger", part_num, total_parts, False),
                "cast": [
                    {"id": skeptic, "x": left_x, "facing": 1, "gesture": "panic", "mood": "shocked", "reaction": "alert"},
                    {"id": host, "x": right_x, "facing": -1, "gesture": "wave", "mood": "smug"},
                ],
            }
        )

    return {
        "brand": f"{brand} • CAST EXPLAINER",
        "aspect_ratio": aspect_ratio,
        "style_config": style_cfg,
        "cast_roles": roles,
        "scenes": scenes,
    }
