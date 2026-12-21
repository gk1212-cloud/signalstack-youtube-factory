#!/usr/bin/env python3
"""Render a full multi-voice Character Skit Explainer demo MP4 (Alex + Sam + Dr. Maya)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from audio.sound_design import mix_master_audio
from audio.tts_engine import synthesize_scene_audio
from renderer.thumbnail_renderer import render_thumbnail_png

TEMPLATE_PATH = ROOT / "renderer" / "character_engine.html"
OUT_DIR = ROOT / "output" / "steam_engine_character_skit"
ART_DIR = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/a20973df-585f-4306-9e08-02e66670f9c7")

CAST_VOICES = {
    "alex": "en-US-AndrewNeural",
    "sam": "en-US-BrianNeural",
    "maya": "en-US-AvaNeural",
    "exec": "en-US-ChristopherNeural",
}

SHOW_SPEC: Dict[str, Any] = {
    "brand": "SIGNALSTACK • CAST EXPLAINER",
    "series_title": "How The Steam Engine Actually Works (Skit)",
    "style_config": {
        "bg_primary": "#0E1628",
        "bg_secondary": "#1B2947",
        "accent": "#FFBA08",
        "accent_2": "#38BDF8",
    },
    "seo": {
        "thumb_text": "BOIL WATER. MOVE WORLD.",
        "thumb_badge": "ANIMATED SKIT",
    },
    "scenes": [
        {
            "id": "sc1_problem",
            "badge": "SCENE 1 • THE PROBLEM",
            "speaker": "sam",
            "bubble": "Wait... why did mines keep flooding?!",
            "narration": "Wait a second, Alex. How did boiling plain water literally build modern America?",
            "sfx": "whoosh",
            "board": {"type": "flooded_mine", "title": "1712: THE FLOODED MINE CRISIS"},
            "cast": [
                {"id": "sam", "x": 195, "facing": 1, "gesture": "shrug", "mood": "curious", "reaction": "question", "enterFrom": "left"},
                {"id": "alex", "x": 1085, "facing": -1, "gesture": "point_board", "mood": "happy", "enterFrom": "right"},
            ],
        },
        {
            "id": "sc2_alex_explains",
            "badge": "SCENE 2 • THE SECRET",
            "speaker": "alex",
            "bubble": "98% of heat was totally wasted!",
            "narration": "Because early engines wasted ninety-eight percent of their heat just cooling one giant iron cylinder over and over.",
            "sfx": "pop",
            "board": {"type": "flooded_mine", "title": "WHY EARLY PUMPS FAILED"},
            "cast": [
                {"id": "sam", "x": 195, "facing": 1, "gesture": "panic", "mood": "shocked", "reaction": "alert"},
                {"id": "alex", "x": 1085, "facing": -1, "gesture": "point_board", "mood": "smug", "reaction": "idea"},
            ],
        },
        {
            "id": "sc3_maya_piston",
            "badge": "SCENE 3 • ENTER DR. MAYA",
            "speaker": "maya",
            "bubble": "Steam expands 1,600x in volume!",
            "narration": "Then James Watt added a separate condenser, and steam expands sixteen hundred times its volume to drive this spinning wheel.",
            "sfx": "riser",
            "board": {"type": "steam_piston", "title": "LIVE STEAM PISTON • 250 PSI"},
            "cast": [
                {"id": "sam", "x": 180, "facing": 1, "gesture": "wave", "mood": "shocked", "reaction": "sweat"},
                {"id": "maya", "x": 1090, "facing": -1, "gesture": "point_board", "mood": "happy", "reaction": "idea", "enterFrom": "right"},
            ],
        },
        {
            "id": "sc4_impact",
            "badge": "SCENE 4 • HOW BIG WAS IT?",
            "speaker": "alex",
            "bubble": "75% fuel saved overnight!",
            "narration": "That single brass valve slashed fuel use by seventy-five percent—and powered trains across the entire United States.",
            "sfx": "chime",
            "board": {"type": "impact_bars", "title": "HOW STEAM REWIRED AMERICA"},
            "cast": [
                {"id": "alex", "x": 190, "facing": 1, "gesture": "point_board", "mood": "happy"},
                {"id": "maya", "x": 1090, "facing": -1, "gesture": "explain", "mood": "happy"},
            ],
        },
        {
            "id": "sc5_cliff",
            "badge": "UP NEXT • PART 2",
            "speaker": "sam",
            "bubble": "Trains invented US TIME ZONES?!",
            "narration": "Hold on—trains literally invented American time zones? Okay, drop Part Two right now!",
            "sfx": "boom",
            "board": {"type": "cliffhanger", "title": "COMING UP NEXT"},
            "cast": [
                {"id": "sam", "x": 195, "facing": 1, "gesture": "panic", "mood": "shocked", "reaction": "alert"},
                {"id": "alex", "x": 1085, "facing": -1, "gesture": "wave", "mood": "smug"},
            ],
        },
    ],
}


def _chrome_executable() -> str | None:
    for candidate in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(candidate):
            return candidate
    return None


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audio_dir = OUT_DIR / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    scene_files: List[Path] = []
    scene_durs: List[float] = []
    scene_timings: List[List[Dict[str, Any]]] = []
    sfx_events: List[Dict[str, Any]] = []
    cursor = 0.0

    for sc in SHOW_SPEC["scenes"]:
        voice = CAST_VOICES[sc["speaker"]]
        ap, dur, timings, engine = synthesize_scene_audio(sc["narration"], voice, "+8%", audio_dir, sc["id"])
        print(f"  [{sc['id']}] speaker={sc['speaker']} ({voice}) dur={dur:.2f}s engine={engine}")
        scene_files.append(ap)
        scene_durs.append(dur)
        scene_timings.append(timings)
        sfx_events.append({"sfx": sc["sfx"], "start": cursor})
        cursor += dur

    master_audio = OUT_DIR / "master_audio.wav"
    mix_master_audio(scene_files, scene_durs, "wonder", sfx_events, master_audio, music_volume=0.14)

    fps = 16
    width, height = 1280, 720
    total_dur = sum(scene_durs)
    out_mp4 = OUT_DIR / "steam_engine_character_skit.mp4"
    out_thumb = OUT_DIR / "steam_engine_character_skit_thumb.png"

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
        "-i", str(master_audio),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", str(out_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    try:
        with sync_playwright() as p:
            exec_path = _chrome_executable()
            kwargs: Dict[str, Any] = {"headless": True, "args": ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"]}
            if exec_path:
                kwargs["executable_path"] = exec_path
            browser = p.chromium.launch(**kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(f"file://{TEMPLATE_PATH.resolve()}", wait_until="load")
            page.evaluate("(d) => window.initShow(d)", SHOW_SPEC)

            global_t = 0.0
            for idx, dur in enumerate(scene_durs):
                n_frames = max(1, int(round(dur * fps)))
                timings = scene_timings[idx]
                for f in range(n_frames):
                    local_t = f / fps
                    page.evaluate(
                        "([i, lt, sd, gt, td, wt]) => window.renderCharacterFrame(i, lt, sd, gt, td, wt)",
                        [idx, local_t, dur, global_t, total_dur, timings],
                    )
                    assert proc.stdin is not None
                    proc.stdin.write(page.screenshot(type="jpeg", quality=88))
                    global_t += 1.0 / fps
            browser.close()
    finally:
        if proc.stdin:
            proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(err[-500:])

    render_thumbnail_png(SHOW_SPEC, out_thumb)

    # Copy video + thumbnail + extract 1 keyframe per scene into artifact dir
    if ART_DIR.exists():
        subprocess.run(["cp", str(out_mp4), str(ART_DIR / "character_skit_demo.mp4")], check=True)
        subprocess.run(["cp", str(out_thumb), str(ART_DIR / "character_skit_thumb.png")], check=True)
        c = 0.0
        for idx, dur in enumerate(scene_durs, start=1):
            mid = c + min(dur * 0.52, max(1.0, dur - 0.6))
            subprocess.run(
                ["ffmpeg", "-y", "-ss", f"{mid:.2f}", "-i", str(out_mp4), "-frames:v", "1",
                 str(ART_DIR / f"char_scene_{idx}.png"), "-loglevel", "error"],
                check=True,
            )
            c += dur

    print(f"DONE: {out_mp4} ({total_dur:.2f}s, {out_mp4.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
