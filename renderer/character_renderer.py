"""Reusable Playwright -> FFmpeg streamer for character_engine.html (supports 16:9 & 9:16)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from playwright.sync_api import sync_playwright

TEMPLATE_PATH = Path(__file__).resolve().parent / "character_engine.html"


def _chrome_executable() -> str | None:
    for candidate in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(candidate):
            return candidate
    return None


def render_character_mp4(
    character_show: Dict[str, Any],
    scene_durations: List[float],
    scene_word_timings: List[List[Dict[str, Any]]],
    master_audio_path: Path,
    out_mp4: Path,
    width: int = 1280,
    height: int = 720,
    fps: int = 20,
    preset: str = "veryfast",
    crf: int = 23,
) -> Path:
    """Render an articulated multi-voice character skit MP4 using headless Chrome + FFmpeg."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_dur = max(1.0, sum(scene_durations))

    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-i",
        str(master_audio_path),
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4),
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        with sync_playwright() as p:
            exec_path = _chrome_executable()
            kwargs: Dict[str, Any] = {
                "headless": True,
                "args": ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"],
            }
            if exec_path:
                kwargs["executable_path"] = exec_path
            browser = p.chromium.launch(**kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(f"file://{TEMPLATE_PATH.resolve()}", wait_until="load")
            page.evaluate("(d) => window.initShow(d)", character_show)

            global_t = 0.0
            for idx, dur in enumerate(scene_durations):
                n_frames = max(1, int(round(dur * fps)))
                timings = scene_word_timings[idx]
                for f in range(n_frames):
                    local_t = f / fps
                    page.evaluate(
                        "([i, lt, sd, gt, td, wt]) => window.renderCharacterFrame(i, lt, sd, gt, td, wt)",
                        [idx, local_t, dur, global_t, total_dur, timings],
                    )
                    assert proc.stdin is not None
                    proc.stdin.write(page.screenshot(type="jpeg", quality=87))
                    global_t += 1.0 / fps
            browser.close()
    finally:
        if proc.stdin:
            proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg character encode failed: {err[-500:]}")

    return out_mp4
