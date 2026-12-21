"""
JARVIS Executive Controller (Pure Algorithmic Intelligence — ZERO LLM / ZERO Paid APIs).

Sits on top of algo_brain + growth_agent + renderer + uploader and behaves like an
autonomous YouTube studio director:
1. Pre-flight system diagnostics (FFmpeg, Chrome, disk space, YT quota, credentials).
2. Series-fatigue & style-diversity director.
3. Closed-loop post-mortem & underperformance pivot advisor (A/B title swap + exploration boost).
4. Executive briefing generator (Markdown + console HUD with full algorithmic audit trail).
5. Self-healing upload queue when credentials are missing or quota is tight.
"""

from __future__ import annotations

import os
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from brain.growth_agent import ANALYTICS_PATH, SERIES_STATE_PATH, load_json, save_json

ROOT = Path(__file__).resolve().parent.parent
JARVIS_LOG_PATH = ROOT / "state" / "jarvis_log.json"
UPLOAD_QUEUE_PATH = ROOT / "state" / "upload_queue.json"
YT_DAILY_QUOTA_LIMIT = 10000
ESTIMATED_UNITS_PER_UPLOAD = 1750  # video(1600) + thumb(50) + playlist(50) + comment(50)


def _now_times() -> Dict[str, str]:
    utc = datetime.now(timezone.utc)
    est = utc - timedelta(hours=5)   # Standard EST indicator
    ist = utc + timedelta(hours=5, minutes=30)
    return {
        "utc": utc.strftime("%Y-%m-%d %H:%M UTC"),
        "est": est.strftime("%Y-%m-%d %H:%M EST"),
        "ist": ist.strftime("%Y-%m-%d %H:%M IST"),
        "date_key": utc.strftime("%Y-%m-%d"),
    }


def run_preflight_diagnostics() -> Dict[str, Any]:
    """Check runtime health, storage, and cloud credential readiness."""
    free_gb = round(shutil.disk_usage(ROOT).free / (1024 ** 3), 2)
    ffmpeg_ok = shutil.which("ffmpeg") is not None
    chrome_ok = any(
        os.path.exists(p) for p in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser")
    )
    yt_creds_ready = all(
        bool(os.getenv(k, "").strip())
        for k in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
    )

    log = load_json(JARVIS_LOG_PATH, {"quota_by_date": {}, "decisions": [], "pivots": []})
    today = _now_times()["date_key"]
    used_units = int(log.get("quota_by_date", {}).get(today, 0))
    remaining_units = max(0, YT_DAILY_QUOTA_LIMIT - used_units)

    warnings: List[str] = []
    if not ffmpeg_ok:
        warnings.append("FFmpeg missing — video encoding will fail.")
    if not chrome_ok:
        warnings.append("Chrome/Chromium missing — install Playwright Chromium or google-chrome.")
    if free_gb < 1.5:
        warnings.append(f"Low disk space ({free_gb} GB free) — clean output/ folder.")
    if not yt_creds_ready:
        warnings.append("YouTube OAuth secrets not set — renders will be saved locally & queued for upload.")
    if remaining_units < ESTIMATED_UNITS_PER_UPLOAD:
        warnings.append(f"Daily YouTube API quota low ({remaining_units} units left) — upload deferred to queue.")

    return {
        "healthy": ffmpeg_ok and chrome_ok and free_gb >= 0.5,
        "ffmpeg_ok": ffmpeg_ok,
        "chrome_ok": chrome_ok,
        "free_gb": free_gb,
        "youtube_creds_ready": yt_creds_ready,
        "yt_quota_used_today": used_units,
        "yt_quota_remaining": remaining_units,
        "warnings": warnings,
    }


def compute_pivot_recommendations(analytics: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Detect underperforming videos and generate actionable JARVIS pivots:
    - Suggest A/B title swap if a published video trails channel average.
    - Recommend boosting exploration if top niche dominates without testing others.
    """
    videos = [v for v in analytics.get("videos", []) if v.get("views", 0) > 0]
    recs: List[Dict[str, Any]] = []

    if not videos:
        recs.append(
            {
                "type": "cold_start",
                "message": "No YouTube performance data yet — running balanced UCB1 exploration across US high-RPM niches.",
            }
        )
        return recs

    avg_views = sum(v["views"] for v in videos) / len(videos)
    for v in videos[-10:]:
        if v["views"] < avg_views * 0.45:
            recs.append(
                {
                    "type": "ab_title_swap",
                    "video_id": v.get("youtube_video_id"),
                    "title": v.get("title"),
                    "views": v["views"],
                    "channel_avg": round(avg_views, 1),
                    "message": f"Underperformer ({v['views']} vs avg {avg_views:.0f}). Swap thumbnail/title to runner-up A/B candidate.",
                }
            )

    niche_scores = analytics.get("niche_scores", {})
    untested = [k for k, d in niche_scores.items() if int(d.get("runs", 0)) == 0]
    if untested:
        recs.append(
            {
                "type": "exploration_opportunity",
                "niches": untested,
                "message": f"{len(untested)} US niches still untested ({', '.join(untested[:3])}) — UCB1 keeps exploration active.",
            }
        )
    return recs


def record_quota_usage(units: int) -> None:
    log = load_json(JARVIS_LOG_PATH, {"quota_by_date": {}, "decisions": [], "pivots": []})
    today = _now_times()["date_key"]
    quota = log.setdefault("quota_by_date", {})
    quota[today] = int(quota.get(today, 0)) + units
    save_json(JARVIS_LOG_PATH, log)


def enqueue_pending_upload(job: Dict[str, Any], mp4_path: Path, thumb_path: Path, reason: str) -> None:
    queue = load_json(UPLOAD_QUEUE_PATH, {"items": []})
    queue.setdefault("items", []).append(
        {
            "job_id": job["job_id"],
            "title": job["seo"]["title"],
            "mp4_path": str(mp4_path),
            "thumb_path": str(thumb_path),
            "reason": reason,
            "queued_utc": datetime.now(timezone.utc).isoformat(),
            "seo": job["seo"],
        }
    )
    save_json(UPLOAD_QUEUE_PATH, queue)


def build_executive_briefing(
    diag: Dict[str, Any],
    jobs: List[Dict[str, Any]],
    series_state: Dict[str, Any],
    analytics: Dict[str, Any],
    pivots: List[Dict[str, Any]],
    render_results: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Format a crisp JARVIS executive HUD briefing (for console logs + output/jarvis_briefing.md)."""
    ts = _now_times()
    lines = [
        "# JARVIS Daily Studio Briefing",
        f"**Clock:** {ts['utc']}  |  {ts['est']}  |  {ts['ist']}",
        f"**System Health:** {'GREEN' if diag['healthy'] else 'DEGRADED'}  |  **Disk Free:** {diag['free_gb']} GB  |  **YT Quota Left:** {diag['yt_quota_remaining']} / {YT_DAILY_QUOTA_LIMIT}",
        f"**Brain:** Pure Algorithmic Engine (UCB1 Bandit + Trend Scorer + Hook Tournament + FSM — **0 LLM models, $0 cost**)",
        "",
    ]
    if diag["warnings"]:
        lines.append("## Pre-Flight Alerts")
        for w in diag["warnings"]:
            lines.append(f"- ⚠️ {w}")
        lines.append("")

    active = series_state.get("active_series")
    lines.append("## Mission Plan")
    if active:
        lines.append(f"- **Active Series:** {active['title']} (completed {active.get('last_completed_part', 0)}/{active.get('total_parts', 3)} parts)")
    for job in jobs:
        trk = job.get("track", "longform").upper()
        tag = f"{trk} • ONE-SHOT SHORT (9:16)" if job["is_oneshot"] else f"{trk} • PART {job['part_number']}/{job['total_parts']} ({job['aspect_ratio']})"
        lines.append(f"- **{tag}** → `{job['seo']['title']}`")
        lines.append(f"  - Niche: `{job['niche']}` | Style: `{job['style']}` | Winning Hook: `{job['hook_formula']}` | Title CTR Score: `{job['seo'].get('title_ctr_score')}`")
        if job.get("character_show"):
            roles = job["character_show"].get("cast_roles", {})
            cast_str = ", ".join(str(v).upper() for v in roles.values())
            lines.append(f"  - Cast Mode: `CHARACTER SKIT` ({cast_str})")
        lines.append(f"  - Thumbnail Text: `{job['seo']['thumb_text']}` (`{job['seo']['thumb_badge']}`) | Peak US Slot: `{job['seo']['recommended_upload_est']}`")
        if job["seo"].get("seo_score") is not None:
            lines.append(f"  - SEO Health Score: `{job['seo']['seo_score']}/100` (`{job['seo'].get('tag_count', 0)}` tags, `{job['seo'].get('tag_chars', 0)}` chars)")
        trace = job.get("algo_trace", {})
        if trace.get("research_source"):
            lines.append(f"  - Agent Research: `{trace['research_source']}` | Hook Archetype: `{trace.get('hook_archetype', 'auto')}` | Critique: `{trace.get('agent_critique_score', '-')}/100`")
        lines.append(f"  - Debate Comment: *{job['seo']['pinned_comment']}*")
        if trace.get("hook_tournament"):
            top_h = trace["hook_tournament"][0]
            lines.append(f"  - Hook Tournament Winner Score: `{top_h['score']}` ({top_h['formula']})")
    lines.append("")

    if render_results:
        lines.append("## Execution Results")
        for r in render_results:
            lines.append(
                f"- `{r['job_id']}` → MP4: `{r.get('mp4_path')}` ({r.get('duration_sec')}s, voice={r.get('voice_engine')}) | Upload: `{r.get('upload_status')}`"
            )
        lines.append("")

    lines.append("## Strategic Pivots & Recommendations")
    for p in pivots:
        lines.append(f"- [{p['type']}] {p['message']}")
    lines.append("")

    return "\n".join(lines)


def log_decision(briefing_summary: Dict[str, Any]) -> None:
    log = load_json(JARVIS_LOG_PATH, {"quota_by_date": {}, "decisions": [], "pivots": []})
    log.setdefault("decisions", []).append(
        {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            **briefing_summary,
        }
    )
    # Keep audit log compact (last 100 missions)
    log["decisions"] = log["decisions"][-100:]
    save_json(JARVIS_LOG_PATH, log)
