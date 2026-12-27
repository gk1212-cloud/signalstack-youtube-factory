"""AI Growth Brain: 80/20 niche/style bandit, hook tournament, smart Part N continuation, and full YouTube SEO packaging."""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from brain.algo_brain import (
    rank_live_trends,
    run_algorithmic_hook_tournament,
    score_title_ctr,
    ucb1_select,
)
from brain.bean_director import build_bean_show_spec
from brain.character_director import build_character_show_spec
from brain.channel_agent import run_autonomous_channel_agent
from brain.seo_engine import build_tiered_tags, score_seo_package
from brain.story_queue_manager import mark_story_consumed, pop_next_queued_story
from brain.topic_engine import generate_new_series_plan
from brain.trend_radar import collect_us_trends

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "factory_config.yaml"
STYLES_PATH = ROOT / "config" / "styles.yaml"
SERIES_STATE_PATH = ROOT / "state" / "series_state.json"
ANALYTICS_PATH = ROOT / "state" / "analytics_memory.json"


def load_yaml(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_json(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _pick_weighted_or_explore(
    items: List[str],
    scores_map: Dict[str, Dict[str, Any]],
    explore_rate: float,
    rng: random.Random,
) -> str:
    """80% exploit top-scoring niches/styles/hooks, 20% explore under-tested ones."""
    if not items:
        raise ValueError("Candidate list is empty")
    if rng.random() < explore_rate:
        # Favor least-run items during exploration
        least_runs = min(scores_map.get(i, {}).get("runs", 0) for i in items)
        fresh = [i for i in items if scores_map.get(i, {}).get("runs", 0) == least_runs]
        return rng.choice(fresh)
    weights = [max(0.1, float(scores_map.get(i, {}).get("score", 1.0))) for i in items]
    return rng.choices(items, weights=weights, k=1)[0]


def _run_hook_tournament(
    base_hook: str,
    title: str,
    part_num: int,
    total_parts: int,
    hook_scores: Dict[str, Dict[str, Any]],
    rng: random.Random,
) -> Tuple[str, str]:
    """Generate 3 retention-tested hook variants and pick the highest-scoring formula."""
    candidates = [
        ("shock_stat", base_hook),
        (
            "contradiction",
            f"Almost everyone gets this wrong about {title.split(':')[0].lower()}. {base_hook}",
        ),
        (
            "stakes_countdown",
            f"Stop scrolling for 30 seconds. {base_hook}" if part_num == 1 else f"Part {part_num} changes everything. {base_hook}",
        ),
    ]
    if part_num > 1:
        candidates.append(
            (
                "mystery_gap",
                f"Earlier we exposed the setup—now look at what actually broke next. {base_hook}",
            )
        )

    def score_hook(kind: str, text: str) -> float:
        base = float(hook_scores.get(kind, {}).get("score", 1.0))
        length_bonus = 0.25 if 45 <= len(text) <= 155 else 0.0
        number_bonus = 0.20 if any(ch.isdigit() for ch in text) else 0.0
        return base + length_bonus + number_bonus + rng.uniform(0, 0.12)

    winner_kind, winner_text = max(candidates, key=lambda pair: score_hook(pair[0], pair[1]))
    return winner_kind, winner_text


def _build_seo_package(
    series: Dict[str, Any],
    part_data: Dict[str, Any],
    part_num: int,
    total_parts: int,
    is_oneshot: bool,
    aspect_ratio: str,
    config: Dict[str, Any],
    scenes: List[Dict[str, Any]],
    skip_trends: bool = False,
) -> Dict[str, Any]:
    """Build complete YouTube growth packaging: A/B titles, SEO description, tags, pinned debate comment."""
    base_title = series["title"]
    short_title = series.get("short_title", base_title)
    subtitle = part_data.get("subtitle", "")

    is_short_format = aspect_ratio == "9:16"
    if is_oneshot:
        src = str(series.get("source", ""))
        if (src == "handcrafted_story_queue" or src.startswith("llm_")) and len(base_title) <= 78:
            primary_title = f"{base_title} #Shorts"
            alt_titles = [
                f"{short_title} #Shorts",
                f"{base_title} (True Story) #Shorts",
            ]
        else:
            primary_title = f"{short_title} in 60 Seconds #Shorts"
            alt_titles = [
                f"{base_title} (Full Story, 1 Shot) #Shorts",
                f"Why {short_title} Actually Matters #Shorts",
            ]
    elif is_short_format:
        primary_title = f"{short_title} (Part {part_num}/{total_parts}) #Shorts"
        alt_titles = [
            f"{subtitle} — {short_title} (Pt. {part_num}) #Shorts",
            f"{base_title[:48]} (Part {part_num}/{total_parts}) #Shorts",
        ]
    else:
        # Real YouTuber rule: front-load curiosity, tuck episode number at the end!
        primary_title = f"{base_title} (Ep. {part_num}/{total_parts})"
        if len(primary_title) > 74:
            primary_title = f"{short_title}: {subtitle} (Ep. {part_num}/{total_parts})"
        alt_titles = [
            f"{subtitle} — {short_title} (Ep. {part_num})",
            f"The Truth About {short_title} (Part {part_num}/{total_parts})",
        ]

    # Chapters from scene durations (placeholders replaced with exact timestamps after audio sync)
    chapter_lines = [f"0:00 {sc['label']}" for sc in scenes[:1]] + [
        f"0:{i*12:02d} {sc['label']}" for i, sc in enumerate(scenes[1:], start=1)
    ]

    hashtags = ["#Shorts", "#Explained", "#USA"] if is_short_format else ["#Documentary", "#Explained", "#USA"]
    niche_tag = f"#{series.get('niche', 'tech').replace('_', '')}"
    if niche_tag not in hashtags:
        hashtags.append(niche_tag)

    if is_oneshot:
        desc_intro = f"The complete story of {base_title} — no parts, straight to the payoff."
    elif is_short_format:
        desc_intro = (
            f"Shorts Series — Part {part_num} of {total_parts}: {subtitle}. "
            f"{part_data.get('hook_stat', '')}"
        )
    else:
        desc_intro = (
            f"Long-Form Deep Dive — Episode {part_num} of {total_parts}: {subtitle}. "
            f"{part_data.get('hook_stat', '')}"
        )

    description = "\n".join(
        [
            desc_intro,
            "",
            part_data.get("conflict", ""),
            "",
            "Series Roadmap:" if not is_oneshot else "Watch the full multi-part deep dive on the channel!",
            *(
                [f"• Part {idx}: {p.get('subtitle', '')}" for idx, p in enumerate(series["parts"], start=1)]
                if not is_oneshot
                else []
            ),
            "",
            "Chapters:",
            *chapter_lines,
            "",
            " ".join(hashtags),
        ]
    )

    # 4-tier algorithmic SEO tags (live US YouTube autocomplete + exact/longtail/format/broad)
    max_chars = int(config.get("youtube", {}).get("max_tags_chars", 460))
    tags, tag_tiers = build_tiered_tags(
        series=series,
        part_num=part_num,
        total_parts=total_parts,
        is_oneshot=is_oneshot,
        max_chars=max_chars,
        skip_network=skip_trends,
    )

    # High-velocity debate comment to boost algorithmic engagement
    if series.get("style") == "what_would_you_do" and part_num == 1:
        pinned_comment = "Quick vote before Part 2 drops: Are you picking A, B, or C? Defend your move below!"
    elif series.get("style") == "what_if":
        if "grid" in series.get("title", "").lower() or "blackout" in series.get("title", "").lower():
            pinned_comment = f"Be honest: how many days would you last in this scenario? Drop your prediction below (Part {part_num}/{total_parts})."
        else:
            pinned_comment = f"How do you think this plays out in America over the next 5 years? Drop your take below!"
    elif is_oneshot:
        pinned_comment = "Should we turn this into a deeper 3-part breakdown next? Comment your pick!"
    else:
        pinned_comment = f"What surprised you most in Episode {part_num}? Drop your take—and tell us which US topic we should investigate next!"

    all_titles = [primary_title, *alt_titles]
    scored_titles = sorted(
        [{"title": t[:98], "ctr_score": score_title_ctr(t)} for t in all_titles],
        key=lambda x: x["ctr_score"],
        reverse=True,
    )
    winner_title = scored_titles[0]["title"]
    other_titles = [x["title"] for x in scored_titles[1:]]
    seo_health = score_seo_package(winner_title, description, tags, tag_tiers, hashtags)

    return {
        "title": winner_title,
        "title_ctr_score": scored_titles[0]["ctr_score"],
        "ab_titles": other_titles,
        "title_candidates": scored_titles,
        "description": description[:4900],
        "tags": tags,
        "tag_tiers": tag_tiers,
        "seo_score": seo_health["seo_score"],
        "tag_count": seo_health["tag_count"],
        "tag_chars": seo_health["tag_chars"],
        "seo_notes": seo_health["notes"],
        "hashtags": hashtags,
        "pinned_comment": pinned_comment,
        "playlist_title": (
            "One-Shot Explained #Shorts"
            if is_oneshot
            else (
                f"{series['title']} (Part-by-Part #Shorts)"
                if aspect_ratio == "9:16"
                else f"{series['title']} (Full {total_parts}-Part Series)"
            )
        ),
        "recommended_upload_est": config.get("channel", {}).get("peak_upload_times_est", ["11:30"])[0] + " EST",
        "aspect_ratio": aspect_ratio,
        "is_oneshot": is_oneshot,
        "part_number": None if is_oneshot else part_num,
        "total_parts": None if is_oneshot else total_parts,
        "thumb_text": series.get("thumb_text", "WAIT FOR IT"),
        "thumb_badge": "ONE SHOT" if is_oneshot else f"EP. {part_num}/{total_parts}",
    }


def _build_scenes_for_part(
    series: Dict[str, Any],
    part_data: Dict[str, Any],
    part_num: int,
    total_parts: int,
    winning_hook: str,
    prev_summary: Optional[str],
    is_oneshot: bool,
) -> List[Dict[str, Any]]:
    """Build retention-paced scenes mapped directly to visual motifs in scene_engine.html."""
    style = series["style"]
    title = series["title"]
    subtitle = part_data.get("subtitle", "")
    badge = "FULL STORY • NO PARTS" if is_oneshot else f"PART {part_num} OF {total_parts}"

    if is_oneshot:
        p1 = series["parts"][0]
        p2 = series["parts"][1] if len(series["parts"]) > 1 else p1
        p3 = series["parts"][-1]
        return [
            {
                "id": "oneshot_hook",
                "label": "Hook",
                "layout": "hero_hook",
                "badge": badge,
                "headline": series.get("short_title", title),
                "subline": p1.get("hook_stat", ""),
                "narration": f"{p1.get('hook_stat', '')} Here's the entire story in under a minute.",
                "sfx": "whoosh",
                "accent_mode": "primary",
            },
            {
                "id": "oneshot_conflict",
                "label": "The Problem",
                "layout": "motif",
                "badge": "01 / SETUP",
                "headline": p1.get("subtitle", "The Setup"),
                "subline": p1.get("visual_fact", ""),
                "narration": p1.get("conflict", ""),
                "metrics": p1.get("metrics", []),
                "timeline": p1.get("timeline"),
                "code_lines": p1.get("code_lines"),
                "choices": p1.get("choices"),
                "sfx": "pop",
            },
            {
                "id": "oneshot_twist",
                "label": "How It Works",
                "layout": "metrics",
                "badge": "02 / MECHANISM",
                "headline": p2.get("subtitle", "The Turning Point"),
                "subline": p2.get("breakthrough", ""),
                "narration": p2.get("hook_stat", "") + " " + p2.get("breakthrough", ""),
                "metrics": p2.get("metrics", []),
                "bars": p2.get("bars"),
                "diagram_nodes": p2.get("diagram_nodes"),
                "sfx": "riser",
            },
            {
                "id": "oneshot_payoff",
                "label": "Final Verdict",
                "layout": "cliffhanger",
                "badge": "PAYOFF",
                "headline": p3.get("subtitle", "The Verdict"),
                "subline": p3.get("breakthrough", ""),
                "narration": f"{p3.get('breakthrough', '')} Subscribe for daily automated US deep dives.",
                "sfx": "boom",
            },
        ]

    scenes: List[Dict[str, Any]] = [
        {
            "id": "hook",
            "label": "Cold Open Hook",
            "layout": "hero_hook",
            "badge": badge,
            "headline": subtitle if part_num > 1 else series.get("short_title", title),
            "subline": winning_hook,
            "narration": winning_hook,
            "sfx": "whoosh",
        }
    ]

    if part_num > 1 and prev_summary:
        scenes.append(
            {
                "id": "recap_bridge",
                "label": "Quick Recap Bridge",
                "layout": "recap_bridge",
                "badge": f"PREVIOUSLY • EP. {part_num - 1}",
                "headline": "In 5 Seconds...",
                "subline": prev_summary,
                "narration": f"Quick recap: {prev_summary} Now watch what happened next.",
                "sfx": "pop",
            }
        )

    scenes.append(
        {
            "id": "stakes",
            "label": "Core Conflict",
            "layout": "motif",
            "badge": "THE STAKES",
            "headline": subtitle,
            "subline": part_data.get("visual_fact", ""),
            "narration": part_data.get("conflict", ""),
            "metrics": part_data.get("metrics", []),
            "timeline": part_data.get("timeline"),
            "diagram_nodes": part_data.get("diagram_nodes"),
            "code_lines": part_data.get("code_lines"),
            "choices": part_data.get("choices"),
            "sfx": "pop",
        }
    )

    if part_data.get("choices") and style == "what_would_you_do":
        scenes.append(
            {
                "id": "decision_board",
                "label": "Your Choice",
                "layout": "choices",
                "badge": "DECISION POINT",
                "headline": "What Would You Do?",
                "subline": "Lock your choice before the timer hits zero.",
                "narration": part_data.get("breakthrough", ""),
                "choices": part_data.get("choices"),
                "sfx": "tick",
            }
        )
    else:
        scenes.append(
            {
                "id": "mechanism",
                "label": "The Data & Proof",
                "layout": "metrics",
                "badge": "BY THE NUMBERS",
                "headline": "Look at the Scale",
                "subline": part_data.get("visual_fact", ""),
                "narration": part_data.get("visual_fact", ""),
                "metrics": part_data.get("metrics", []),
                "bars": part_data.get("bars"),
                "diagram_nodes": part_data.get("diagram_nodes"),
                "sfx": "riser",
            }
        )

    scenes.append(
        {
            "id": "breakthrough",
            "label": "The Turning Point",
            "layout": "insight",
            "badge": "THE TWIST",
            "headline": "What Changed Everything",
            "subline": part_data.get("breakthrough", ""),
            "narration": part_data.get("breakthrough", ""),
            "sfx": "chime",
        }
    )

    scenes.append(
        {
            "id": "cliffhanger",
            "label": "Next Part Tease" if part_num < total_parts else "Series Finale",
            "layout": "cliffhanger",
            "badge": f"UP NEXT • PART {part_num + 1}" if part_num < total_parts else "SERIES COMPLETE",
            "headline": "Coming in Part " + str(part_num + 1) if part_num < total_parts else "Comment Your Next Topic",
            "subline": part_data.get("cliffhanger", ""),
            "narration": part_data.get("cliffhanger", ""),
            "sfx": "boom",
        }
    )
    return scenes


def decide_next_jobs(
    mode: str = "auto",
    forced_style: Optional[str] = None,
    skip_trends: bool = False,
    track: str = "longform",
) -> Tuple[List[Dict[str, Any]], Dict[str, Any], Dict[str, Any]]:
    """
    Decide the next render job(s) for an INDEPENDENT track:
      - track="longform" -> 16:9, 5-part deeper story series (state/longform_state.json)
      - track="shorts"   -> 9:16, 3-part scripted Shorts series (state/shorts_state.json)
    Cross-excludes active and completed topics from the opposite track so Long-Form
    and Shorts ALWAYS cover DIFFERENT topics!
    """
    config = load_yaml(CONFIG_PATH)
    styles = load_yaml(STYLES_PATH).get("styles", {})
    tracks_cfg = config.get("tracks", {})
    if track not in tracks_cfg:
        track = "longform"
    track_cfg = tracks_cfg.get(track, {})
    state_rel = track_cfg.get("state_file", f"state/{track}_state.json")
    state_path = ROOT / state_rel
    track_aspect = track_cfg.get("aspect_ratio", "9:16" if track == "shorts" else "16:9")
    track_parts = int(track_cfg.get("parts_per_series", 3 if track == "shorts" else 5))
    output_subdir = track_cfg.get("output_subdir", track)

    other_track = "shorts" if track == "longform" else "longform"
    other_state_path = ROOT / tracks_cfg.get(other_track, {}).get("state_file", f"state/{other_track}_state.json")

    series_state = load_json(
        state_path,
        {
            "track": track,
            "active_series": None,
            "completed_topics": [],
            "style_queue": list(track_cfg.get("style_rotation_order", list(styles.keys()))),
            "round_robin_cycles": 1,
            "run_count": 0,
            "last_run_utc": None,
        },
    )
    other_state = load_json(other_state_path, {"active_series": None, "completed_topics": []})
    legacy_state = load_json(SERIES_STATE_PATH, {"active_series": None, "completed_topics": []})

    analytics = load_json(ANALYTICS_PATH, {"niche_scores": {}, "style_scores": {}, "hook_scores": {}, "videos": []})
    rng = random.Random()

    def _collect_excluded_topic_ids() -> set:
        ids = set()
        for st_obj in (series_state, other_state, legacy_state):
            for t in st_obj.get("completed_topics", []):
                if isinstance(t, dict) and t.get("topic_id"):
                    ids.add(t["topic_id"])
            act = st_obj.get("active_series")
            if isinstance(act, dict) and act.get("topic_id"):
                ids.add(act["topic_id"])
        return ids

    def ensure_active_series() -> Dict[str, Any]:
        active = series_state.get("active_series")
        if active and active.get("last_completed_part", 0) < active.get("total_parts", track_parts):
            return active

        explore_c = float(config.get("brain", {}).get("ucb_explore_c", 0.75))
        niches = config.get("niches", [])
        niche_ids = [n["id"] for n in niches]
        rotation_mode = config.get("series_policy", {}).get("style_rotation_mode", "round_robin_all_styles")
        rotation_order = list(track_cfg.get("style_rotation_order", list(styles.keys())))

        if forced_style and forced_style in styles:
            picked_style = forced_style
            style_ucb = {forced_style: 1.0}
        elif rotation_mode == "round_robin_all_styles" and rotation_order:
            queue = [s for s in series_state.get("style_queue", []) if s in styles]
            if not queue:
                queue = list(rotation_order)
                if int(series_state.get("round_robin_cycles", 0)) > 0:
                    rng.shuffle(queue)
                series_state["round_robin_cycles"] = int(series_state.get("round_robin_cycles", 0)) + 1
            picked_style = queue.pop(0)
            series_state["style_queue"] = queue
            style_ucb = {picked_style: 1.0}
        else:
            picked_niche_id_tmp, _ = ucb1_select(niche_ids, analytics.get("niche_scores", {}), explore_c=explore_c)
            tmp_niche = next(n for n in niches if n["id"] == picked_niche_id_tmp)
            picked_style, style_ucb = ucb1_select(tmp_niche.get("default_styles", list(styles.keys())), analytics.get("style_scores", {}), explore_c=explore_c)

        matching_niches = [n["id"] for n in niches if picked_style in n.get("default_styles", [])] or niche_ids
        picked_niche_id, niche_ucb = ucb1_select(matching_niches, analytics.get("niche_scores", {}), explore_c=explore_c)
        picked_niche = next(n for n in niches if n["id"] == picked_niche_id)

        trends = {} if skip_trends else collect_us_trends(picked_niche["label"].split(",")[0].lower())
        ranked_trends = rank_live_trends(trends, picked_niche.get("label", "").split())
        excluded_ids = _collect_excluded_topic_ids()
        recent_history = analytics.get("videos", [])[-8:]

        # Option 3 priority #1: hand-crafted story queue!
        plan = None
        if config.get("brain", {}).get("use_story_queue", True):
            queued = pop_next_queued_story(track, excluded_ids=excluded_ids)
            if queued:
                if queued.get("style") not in styles:
                    queued["style"] = picked_style
                plan = queued
                print(f"[Option3:{track}] Picked hand-crafted story from queue: {plan['title']} ({len(plan['parts'])} part(s))")

        # Option 3 priority #2 & #3: Free LLM (Gemini -> Groq) -> pure algorithmic fallback
        if plan is None:
            plan = run_autonomous_channel_agent(
                target_niche=picked_niche,
                picked_style=picked_style,
                completed_ids=excluded_ids,
                recent_history=recent_history,
                config=config,
                skip_network=skip_trends,
                rng=rng,
                num_parts=track_parts,
                track=track,
            )
        plan["last_completed_part"] = 0
        plan["completed_summaries"] = []
        plan["started_utc"] = datetime.now(timezone.utc).isoformat()
        plan["trends_snapshot"] = trends
        critique = plan.get("agent_critique", {})
        plan["algo_trace"] = {
            "engine": f"option3_{track}",
            "track": track,
            "source_tier": plan.get("source", "algorithmic"),
            "style_rotation_mode": rotation_mode,
            "remaining_style_queue": series_state.get("style_queue", []),
            "niche_ucb_scores": niche_ucb,
            "picked_niche": plan.get("niche", picked_niche_id),
            "style_ucb_scores": style_ucb,
            "picked_style": plan.get("style", picked_style),
            "research_source": plan.get("research_source", "offline"),
            "research_candidates_checked": plan.get("research_candidates_checked", 0),
            "hook_archetype": plan.get("hook_archetype", "curiosity_gap"),
            "agent_critique_score": critique.get("quality_score", 0),
            "top_ranked_trends": ranked_trends[:5],
            "cross_track_excluded_count": len(excluded_ids),
        }
        series_state["active_series"] = plan
        return plan

    jobs: List[Dict[str, Any]] = []
    char_mode = config.get("render", {}).get("character_mode", "auto_all")
    brand_name = config.get("channel", {}).get("brand_name", "SignalStack").upper()

    def make_part_job(active: Dict[str, Any]) -> Dict[str, Any]:
        part_num = int(active.get("last_completed_part", 0)) + 1
        total_parts = int(active.get("total_parts", len(active["parts"])))
        part_data = active["parts"][part_num - 1]
        prev_summary = active.get("completed_summaries", [])[-1] if active.get("completed_summaries") else None
        style_cfg = styles.get(active["style"], styles["vox"])

        hook_kind, winning_hook, hook_eval = run_algorithmic_hook_tournament(
            part_data.get("hook_stat", ""),
            active["title"],
            part_num,
            total_parts,
            analytics.get("hook_scores", {}),
        )
        use_bean = char_mode == "bean_world" or active["style"] == "bean_world"
        use_chars = (not use_bean) and (char_mode == "auto_all" or active["style"] == "character_explainer")
        bean_show = (
            build_bean_show_spec(
                active, part_data, part_num, total_parts, winning_hook, prev_summary, total_parts == 1, track_aspect, style_cfg, brand=brand_name
            )
            if use_bean
            else None
        )
        char_show = (
            build_character_show_spec(
                active, part_data, part_num, total_parts, winning_hook, prev_summary, False, track_aspect, style_cfg, brand=brand_name
            )
            if use_chars
            else None
        )
        scenes = (
            bean_show["scenes"]
            if bean_show
            else char_show["scenes"]
            if char_show
            else _build_scenes_for_part(active, part_data, part_num, total_parts, winning_hook, prev_summary, is_oneshot=False)
        )
        seo = _build_seo_package(active, part_data, part_num, total_parts, total_parts == 1, track_aspect, config, scenes, skip_trends=skip_trends)

        return {
            "job_id": f"{track}_{active['topic_id']}_ep{part_num}",
            "track": track,
            "state_file": state_rel,
            "output_subdir": output_subdir,
            "fps": int(track_cfg.get("fps", config.get("render", {}).get("fps", 20))),
            "topic_id": active["topic_id"],
            "series_title": active["title"],
            "niche": active["niche"],
            "style": active["style"],
            "style_config": style_cfg,
            "hook_formula": hook_kind,
            "algo_trace": {
                **active.get("algo_trace", {}),
                "character_mode": "bean_world" if use_bean else (char_mode if use_chars else "motion_graphics"),
                "hook_tournament": hook_eval,
                "winning_title_ctr_score": seo.get("title_ctr_score"),
                "seo_score": seo.get("seo_score"),
            },
            "aspect_ratio": track_aspect,
            "is_oneshot": False,
            "part_number": part_num,
            "total_parts": total_parts,
            "source": active.get("source", "offline"),
            "scenes": scenes,
            "character_show": char_show,
            "bean_show": bean_show,
            "seo": seo,
            "part_summary": part_data.get("conflict", "")[:140] + " " + part_data.get("cliffhanger", "")[:90],
        }

    def make_oneshot_job(series_obj: Dict[str, Any]) -> Dict[str, Any]:
        style_cfg = styles.get(series_obj["style"], styles["vox"])
        p1 = series_obj["parts"][0]
        use_bean = char_mode == "bean_world" or series_obj["style"] == "bean_world"
        use_chars = (not use_bean) and (char_mode == "auto_all" or series_obj["style"] == "character_explainer")
        bean_show = (
            build_bean_show_spec(
                series_obj, p1, 1, 1, p1.get("hook_stat", ""), None, True, "9:16", style_cfg, brand=brand_name
            )
            if use_bean
            else None
        )
        char_show = (
            build_character_show_spec(
                series_obj, p1, 1, 1, p1.get("hook_stat", ""), None, True, "9:16", style_cfg, brand=brand_name
            )
            if use_chars
            else None
        )
        scenes = (
            bean_show["scenes"]
            if bean_show
            else char_show["scenes"]
            if char_show
            else _build_scenes_for_part(series_obj, p1, 1, 1, p1.get("hook_stat", ""), None, is_oneshot=True)
        )
        seo = _build_seo_package(series_obj, p1, 1, 1, True, "9:16", config, scenes, skip_trends=skip_trends)
        return {
            "job_id": f"{track}_{series_obj['topic_id']}_oneshot_short",
            "track": track,
            "state_file": state_rel,
            "output_subdir": "shorts",
            "fps": int(tracks_cfg.get("shorts", {}).get("fps", 20)),
            "topic_id": series_obj["topic_id"],
            "series_title": series_obj["title"],
            "niche": series_obj["niche"],
            "style": series_obj["style"],
            "style_config": style_cfg,
            "hook_formula": "shock_stat",
            "algo_trace": {
                **series_obj.get("algo_trace", {}),
                "character_mode": "bean_world" if use_bean else (char_mode if use_chars else "motion_graphics"),
                "winning_title_ctr_score": seo.get("title_ctr_score"),
                "seo_score": seo.get("seo_score"),
            },
            "aspect_ratio": "9:16",
            "is_oneshot": True,
            "part_number": None,
            "total_parts": None,
            "source": series_obj.get("source", "offline"),
            "scenes": scenes,
            "character_show": char_show,
            "bean_show": bean_show,
            "seo": seo,
            "part_summary": "One-shot summary short",
        }

    active = ensure_active_series()
    if mode == "oneshot":
        jobs.append(make_oneshot_job(active))
    else:
        jobs.append(make_part_job(active))

    return jobs, series_state, analytics


def commit_job_completion(
    job: Dict[str, Any],
    series_state: Dict[str, Any],
    analytics: Dict[str, Any],
    video_id: Optional[str] = None,
) -> None:
    """Persist smart Part N continuation into the track's own isolated state file + bandit memory."""
    now = datetime.now(timezone.utc).isoformat()
    series_state["run_count"] = int(series_state.get("run_count", 0)) + 1
    series_state["last_run_utc"] = now
    series_state["last_aspect_ratio"] = job["aspect_ratio"]

    if not job["is_oneshot"] and series_state.get("active_series"):
        active = series_state["active_series"]
        active["last_completed_part"] = job["part_number"]
        summaries = active.setdefault("completed_summaries", [])
        summaries.append(job.get("part_summary", ""))

        if job["part_number"] >= active["total_parts"]:
            series_state.setdefault("completed_topics", []).append(
                {
                    "topic_id": active["topic_id"],
                    "title": active["title"],
                    "track": job.get("track", "longform"),
                    "niche": active["niche"],
                    "style": active["style"],
                    "completed_utc": now,
                }
            )
            if active.get("source") == "handcrafted_story_queue":
                mark_story_consumed(active["topic_id"], job.get("track", "longform"), active.get("title", ""))
            series_state["active_series"] = None

    for bucket, key in [
        ("niche_scores", job["niche"]),
        ("style_scores", job["style"]),
        ("hook_scores", job["hook_formula"]),
    ]:
        entry = analytics.setdefault(bucket, {}).setdefault(key, {"runs": 0, "score": 1.0})
        entry["runs"] = int(entry.get("runs", 0)) + 1

    analytics.setdefault("videos", []).append(
        {
            "job_id": job["job_id"],
            "track": job.get("track", "longform"),
            "topic_id": job["topic_id"],
            "title": job["seo"]["title"],
            "niche": job["niche"],
            "style": job["style"],
            "hook_formula": job["hook_formula"],
            "aspect_ratio": job["aspect_ratio"],
            "is_oneshot": job["is_oneshot"],
            "part_number": job["part_number"],
            "total_parts": job.get("total_parts"),
            "youtube_video_id": video_id,
            "created_utc": now,
            "views": 0,
            "likes": 0,
            "comments": 0,
        }
    )

    target_state_path = ROOT / job.get("state_file", "state/series_state.json")
    save_json(target_state_path, series_state)
    save_json(ANALYTICS_PATH, analytics)
