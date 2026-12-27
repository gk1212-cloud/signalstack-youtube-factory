"""Playwright -> FFmpeg streamer for renderer/bean_world_engine.html.

Renders bright painted 2D-in-3D bean-character Shorts with whip-pan cuts,
zero WebGL / zero npm, plus an optional shot contact sheet for visual critique.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image
from playwright.sync_api import sync_playwright

TEMPLATE_PATH = Path(__file__).resolve().parent / "bean_world_engine.html"


def _chrome_executable() -> str | None:
    for candidate in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(candidate):
            return candidate
    return None


def _build_contact_sheet(still_paths: List[Path], out_path: Path) -> None:
    if not still_paths:
        return
    imgs = [Image.open(p).convert("RGB").resize((270, 480)) for p in still_paths]
    cols = min(4, len(imgs))
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 270 + (cols + 1) * 12, rows * 480 + (rows + 1) * 12), (24, 20, 18))
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        sheet.paste(im, (12 + c * 282, 12 + r * 492))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)


def render_bean_world_mp4(
    bean_show: Dict[str, Any],
    scene_durations: List[float],
    scene_word_timings: List[List[Dict[str, Any]]],
    master_audio_path: Path,
    out_mp4: Path,
    width: int = 720,
    height: int = 1280,
    fps: int = 20,
    preset: str = "veryfast",
    crf: int = 21,
    contact_sheet_path: Optional[Path] = None,
) -> Path:
    """Render a BeanWorld painted cartoon MP4 and optional contact sheet via Chrome + FFmpeg."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_dur = max(1.0, sum(scene_durations))
    stills_dir = out_mp4.parent / "_bean_stills"
    still_paths: List[Path] = []
    if contact_sheet_path:
        stills_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
        "-i", str(master_audio_path),
        "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", "-shortest",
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
            page.evaluate("(d) => window.initBeanWorld(d)", bean_show)

            global_t = 0.0
            for idx, dur in enumerate(scene_durations):
                n_frames = max(1, int(round(dur * fps)))
                timings = scene_word_timings[idx]
                mid_f = max(0, int(n_frames * 0.52))
                for f in range(n_frames):
                    local_t = f / fps
                    page.evaluate(
                        "([i, lt, sd, gt, td, wt]) => window.renderBeanFrame(i, lt, sd, gt, td, wt)",
                        [idx, local_t, dur, global_t, total_dur, timings],
                    )
                    assert proc.stdin is not None
                    proc.stdin.write(page.screenshot(type="jpeg", quality=88))
                    if contact_sheet_path and f == mid_f:
                        sp = stills_dir / f"shot_{idx + 1}.png"
                        page.screenshot(path=str(sp))
                        still_paths.append(sp)
                    global_t += 1.0 / fps
            browser.close()
    finally:
        if proc.stdin:
            proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg BeanWorld encode failed: {err[-500:]}")

    if contact_sheet_path and still_paths:
        _build_contact_sheet(still_paths, contact_sheet_path)

    return out_mp4
