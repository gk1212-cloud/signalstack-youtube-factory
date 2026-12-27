#!/usr/bin/env python3
"""
JARVIS Master Orchestrator CLI — Pure Algorithmic YouTube Video Factory ($0, No LLM).

Usage:
  python3 scripts/jarvis.py briefing             # Diagnostics + decision preview (no render)
  python3 scripts/jarvis.py pivot                # Show strategy pivots & A/B title swaps
  python3 scripts/jarvis.py run                  # Full autonomous cycle (decide -> render -> package -> upload)
  python3 scripts/jarvis.py run --no-upload      # Render locally only (skip YT upload)
  python3 scripts/jarvis.py run --style history_story --mode both
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from audio.sound_design import mix_master_audio
from audio.tts_engine import synthesize_scene_audio
from brain.bean_director import BEAN_VOICES
from brain.character_director import CAST_VOICES
from brain.growth_agent import CONFIG_PATH, commit_job_completion, decide_next_jobs, load_yaml
from brain.jarvis import (
    build_executive_briefing,
    compute_pivot_recommendations,
    log_decision,
    run_preflight_diagnostics,
)
from brain.turn_controller import advance_turn_after_job, check_turn_allowed, load_turn_state
from brain.visual_critic import run_visual_critic
from renderer.bean_world_renderer import render_bean_world_mp4
from renderer.character_renderer import render_character_mp4
from renderer.thumbnail_renderer import render_thumbnail_png
from renderer.video_renderer import render_video_mp4
from uploader.analytics_sync import sync_youtube_analytics
from uploader.youtube_uploader import upload_video_bundle

OUTPUT_DIR = ROOT / "output"


def _fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60}:{s % 60:02d}"


def _update_chapter_timestamps(job: Dict[str, Any], scene_durations: List[float]) -> None:
    """Replace estimated description chapter lines with exact audio-synced timestamps."""
    desc = job["seo"]["description"]
    if "Chapters:\n" not in desc:
        return
    prefix, rest = desc.split("Chapters:\n", 1)
    # Keep trailing hashtags block after blank line
    tail_parts = rest.split("\n\n", 1)
    trailing = f"\n\n{tail_parts[1]}" if len(tail_parts) > 1 else ""
    cursor = 0.0
    lines = []
    for sc, dur in zip(job["scenes"], scene_durations):
        lines.append(f"{_fmt_mmss(cursor)} {sc['label']}")
        cursor += dur
    job["seo"]["description"] = f"{prefix}Chapters:\n" + "\n".join(lines) + trailing


def _render_single_job(job: Dict[str, Any], config: Dict[str, Any], fps_override: int | None = None, fast_preview: bool = False) -> Dict[str, Any]:
    render_cfg = config.get("render", {})
    subdir = job.get("output_subdir", job.get("track", "longform"))
    job_dir = OUTPUT_DIR / subdir / job["job_id"]
    audio_dir = job_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    voice_key = job["style_config"].get("voice", "default")
    voice_name = render_cfg.get("voices", {}).get(voice_key, "en-US-AndrewNeural")
    rate = render_cfg.get("tts_rate", "+8%")

    scene_files: List[Path] = []
    scene_durs: List[float] = []
    scene_timings: List[List[Dict[str, Any]]] = []
    sfx_events: List[Dict[str, Any]] = []
    voice_engines = set()
    cursor = 0.0

    char_show = job.get("character_show")
    bean_show = job.get("bean_show")
    for sc in job["scenes"]:
        speaker_id = sc.get("speaker")
        if bean_show and speaker_id:
            sc_voice = BEAN_VOICES.get(speaker_id, voice_name)
        elif char_show and speaker_id:
            sc_voice = CAST_VOICES.get(speaker_id, voice_name)
        else:
            sc_voice = voice_name
        ap, dur, timings, engine = synthesize_scene_audio(
            sc["narration"], sc_voice, rate, audio_dir, sc["id"]
        )
        if fast_preview:
            dur = min(dur, 4.2)
            timings = [t for t in timings if t["start"] < dur]
        scene_files.append(ap)
        scene_durs.append(dur)
        scene_timings.append(timings)
        voice_engines.add(engine)
        sfx_events.append({"sfx": sc.get("sfx", "pop"), "start": cursor})
        cursor += dur

    _update_chapter_timestamps(job, scene_durs)

    master_audio = job_dir / "master_audio.wav"
    mood = job["style_config"].get("mood", "cinematic")
    mix_master_audio(
        scene_files,
        scene_durs,
        mood,
        sfx_events,
        master_audio,
        music_volume=float(render_cfg.get("music_volume", 0.16)),
    )

    dim_key = "vertical" if job["aspect_ratio"] == "9:16" else "landscape"
    dims = render_cfg.get(dim_key, {"width": 1280, "height": 720})
    fps = fps_override or int(job.get("fps") or render_cfg.get("fps", 20))
    mp4_path = job_dir / f"{job['job_id']}.mp4"
    thumb_path = job_dir / f"{job['job_id']}_thumb.png"
    sheet_path = job_dir / f"{job['job_id']}_contact_sheet.png"

    if bean_show:
        render_bean_world_mp4(
            bean_show=bean_show,
            scene_durations=scene_durs,
            scene_word_timings=scene_timings,
            master_audio_path=master_audio,
            out_mp4=mp4_path,
            width=int(dims["width"]),
            height=int(dims["height"]),
            fps=fps,
            preset=render_cfg.get("ffmpeg_preset", "veryfast"),
            crf=int(render_cfg.get("ffmpeg_crf", 21)),
            contact_sheet_path=sheet_path,
        )
        critic_res = run_visual_critic(sheet_path, title=job.get("seo", {}).get("title", ""))
        job["visual_critic"] = critic_res
        print(f"[VisualCritic] {critic_res}")
    elif char_show:
        render_character_mp4(
            character_show=char_show,
            scene_durations=scene_durs,
            scene_word_timings=scene_timings,
            master_audio_path=master_audio,
            out_mp4=mp4_path,
            width=int(dims["width"]),
            height=int(dims["height"]),
            fps=fps,
            preset=render_cfg.get("ffmpeg_preset", "veryfast"),
            crf=int(render_cfg.get("ffmpeg_crf", 23)),
        )
    else:
        render_video_mp4(
            job=job,
            scene_durations=scene_durs,
            scene_word_timings=scene_timings,
            master_audio_path=master_audio,
            out_mp4=mp4_path,
            width=int(dims["width"]),
            height=int(dims["height"]),
            fps=fps,
            preset=render_cfg.get("ffmpeg_preset", "veryfast"),
            crf=int(render_cfg.get("ffmpeg_crf", 23)),
            brand=config.get("channel", {}).get("brand_name", "SignalStack").upper(),
        )

    render_thumbnail_png(job, thumb_path)

    metadata_path = job_dir / "metadata.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(job, f, indent=2)

    return {
        "job_id": job["job_id"],
        "track": job.get("track", "longform"),
        "mp4_path": str(mp4_path),
        "thumb_path": str(thumb_path),
        "metadata_path": str(metadata_path),
        "duration_sec": round(sum(scene_durs), 2),
        "voice_engine": ",".join(sorted(voice_engines)),
        "size_mb": round(mp4_path.stat().st_size / (1024 * 1024), 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="JARVIS Autonomous YouTube Video Factory")
    parser.add_argument("command", choices=["briefing", "run", "pivot", "baton"], nargs="?", default="briefing")
    parser.add_argument("--track", choices=["longform", "shorts"], default="longform", help="Independent pipeline track: longform (16:9, 5 parts) or shorts (9:16, 3 parts)")
    parser.add_argument("--mode", choices=["auto", "part", "oneshot"], default="auto")
    parser.add_argument("--style", default=None, help="Force one of the visual styles for a new series")
    parser.add_argument("--no-upload", action="store_true", help="Skip YouTube upload step")
    parser.add_argument("--skip-trends", action="store_true", help="Skip live trend RSS fetch")
    parser.add_argument("--fps", type=int, default=None, help="Override render FPS")
    parser.add_argument("--fast-preview", action="store_true", help="Cap scene duration for quick smoke test")
    parser.add_argument("--no-commit-state", action="store_true", help="Do not update track state JSON")
    parser.add_argument("--force", action="store_true", help="Bypass the turn baton and run this track immediately")
    args = parser.parse_args()

    if args.command == "baton":
        print(json.dumps(load_turn_state(), indent=2))
        return 0

    config = load_yaml(CONFIG_PATH)
    diag = run_preflight_diagnostics()
    allowed, turn_reason, turn_state = check_turn_allowed(args.track, force=args.force)

    track_out = OUTPUT_DIR / args.track
    track_out.mkdir(parents=True, exist_ok=True)

    # On scheduled/normal runs, cleanly skip (exit 0) if the baton belongs to the other track!
    if args.command == "run" and not allowed:
        msg = (
            f"# JARVIS Turn Gate — SKIPPED (`{args.track}`)\n"
            f"**Reason:** {turn_reason}\n"
            f"**Next Turn:** `{turn_state.get('next_turn')}`  |  "
            f"**Shorts Stories Completed:** {turn_state.get('shorts_stories_completed', 0)}  |  "
            f"**Long-Form Videos Generated:** {turn_state.get('longform_videos_generated', 0)}\n\n"
            f"Rule: Complete a full Shorts story first -> generate 1 Long-Form video -> next Shorts story -> repeat.\n"
        )
        (track_out / "jarvis_briefing.md").write_text(msg, encoding="utf-8")
        print(msg)
        return 0

    if args.command == "run" and not args.no_upload:
        try:
            sync_res = sync_youtube_analytics()
            print(f"[JARVIS:{args.track}] Analytics sync: {sync_res}")
        except Exception as exc:
            print(f"[JARVIS:{args.track}] Analytics sync skipped due to error: {type(exc).__name__}: {exc}")

    jobs, series_state, analytics = decide_next_jobs(
        mode=args.mode,
        forced_style=args.style,
        skip_trends=args.skip_trends,
        track=args.track,
    )
    pivots = compute_pivot_recommendations(analytics)

    if args.command == "pivot":
        print(json.dumps({"pivots": pivots}, indent=2))
        return 0

    if args.command == "briefing":
        briefing = build_executive_briefing(diag, jobs, series_state, analytics, pivots)
        briefing += (
            f"\n## Turn Baton Status\n"
            f"- **Allowed Now (`{args.track}`):** `{allowed}` ({turn_reason})\n"
            f"- **Next Turn:** `{turn_state.get('next_turn')}` | "
            f"**Shorts Stories Completed:** {turn_state.get('shorts_stories_completed', 0)} | "
            f"**Long-Form Videos Generated:** {turn_state.get('longform_videos_generated', 0)}\n"
        )
        (track_out / "jarvis_briefing.md").write_text(briefing, encoding="utf-8")
        print(briefing)
        return 0

    if not diag["healthy"]:
        print(f"[JARVIS:{args.track}] Pre-flight check failed:")
        for w in diag["warnings"]:
            print(f"  - {w}")
        return 1

    results = []
    for job in jobs:
        print(f"[JARVIS:{args.track}] Producing {job['job_id']} ({job['style']} | {job['aspect_ratio']} | {job.get('part_number')}/{job.get('total_parts')})...")
        res = _render_single_job(job, config, fps_override=args.fps, fast_preview=args.fast_preview)
        if args.no_upload:
            res["upload_status"] = "skipped_no_upload_flag"
            vid_id = None
        else:
            up = upload_video_bundle(
                job,
                Path(res["mp4_path"]),
                Path(res["thumb_path"]),
                config.get("youtube", {}),
                diag["yt_quota_remaining"],
            )
            res["upload_status"] = up["status"]
            res["youtube_url"] = up.get("url")
            vid_id = up.get("video_id")

        if not args.no_commit_state:
            commit_job_completion(job, series_state, analytics, video_id=vid_id)
            series_completed = (not job["is_oneshot"]) and (int(job.get("part_number") or 0) >= int(job.get("total_parts") or 1))
            turn_state = advance_turn_after_job(job, series_completed=series_completed, force_used=args.force)
            res["next_turn_after"] = turn_state["next_turn"]
        results.append(res)

    briefing = build_executive_briefing(diag, jobs, series_state, analytics, pivots, render_results=results)
    briefing += f"\n## Turn Baton Updated\n- **Next Turn:** `{turn_state.get('next_turn')}` | **Shorts Stories Done:** {turn_state.get('shorts_stories_completed', 0)} | **Long-Form Videos Done:** {turn_state.get('longform_videos_generated', 0)}\n"
    (track_out / "jarvis_briefing.md").write_text(briefing, encoding="utf-8")
    log_decision({"track": args.track, "jobs": [r["job_id"] for r in results], "next_turn": turn_state.get("next_turn"), "pivots": len(pivots), "healthy": diag["healthy"]})
    print(briefing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
