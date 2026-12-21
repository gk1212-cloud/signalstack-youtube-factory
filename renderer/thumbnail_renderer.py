"""Renders crisp 1280x720 high-CTR YouTube thumbnails matching each video's style palette."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

from playwright.sync_api import sync_playwright


def _chrome_executable() -> str | None:
    for candidate in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(candidate):
            return candidate
    return None


def render_thumbnail_png(job: Dict[str, Any], out_png: Path) -> Path:
    """Create a bold, readable, 3-4 word high-CTR 1280x720 thumbnail."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    st = job.get("style_config", {})
    seo = job.get("seo", {})
    bg1 = st.get("bg_primary", "#0B1020")
    bg2 = st.get("bg_secondary", "#1A2238")
    accent = st.get("accent", "#F59E0B")
    accent2 = st.get("accent_2", "#38BDF8")
    thumb_text = str(seo.get("thumb_text", "WATCH THIS")).upper()
    badge = str(seo.get("thumb_badge", "EP. 1/3")).upper()
    sub = str(job.get("series_title", ""))[:58]

    html = f"""<!doctype html>
<html><head><meta charset="utf-8"/><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{
  width:1280px; height:720px; overflow:hidden;
  background: radial-gradient(circle at 82% 28%, {accent}55, transparent 42%),
              radial-gradient(circle at 12% 85%, {accent2}44, transparent 46%),
              linear-gradient(135deg, {bg1}, {bg2});
  font-family: "Liberation Sans", "DejaVu Sans", sans-serif;
  color: #FFFFFF; position: relative; padding: 62px 70px;
  display: flex; flex-direction: column; justify-content: center;
}}
.grid {{
  position:absolute; inset:0;
  background-image: linear-gradient(rgba(255,255,255,0.06) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(255,255,255,0.06) 1px, transparent 1px);
  background-size: 54px 54px;
}}
.badge {{
  position:absolute; top:48px; left:70px;
  background:{accent}; color:#090C14;
  padding:14px 28px; border-radius:14px;
  font-size:32px; font-weight:900; letter-spacing:0.08em;
  box-shadow:0 12px 32px rgba(0,0,0,0.45);
}}
.title {{
  position:relative; z-index:2;
  font-size:112px; font-weight:900; line-height:0.96;
  max-width:980px; letter-spacing:-0.03em;
  text-shadow: 0 12px 0 rgba(0,0,0,0.55), 0 22px 45px rgba(0,0,0,0.65);
  border-left: 16px solid {accent}; padding-left: 34px;
}}
.sub {{
  position:relative; z-index:2; margin-top:26px; margin-left:50px;
  font-size:34px; font-weight:800; color:{accent2};
  text-shadow:0 6px 20px rgba(0,0,0,0.7);
}}
.accent-ring {{
  position:absolute; right:-90px; bottom:-90px; width:460px; height:460px;
  border-radius:50%; border:28px solid {accent}; opacity:0.28;
}}
</style></head>
<body>
  <div class="grid"></div>
  <div class="accent-ring"></div>
  <div class="badge">{badge}</div>
  <div class="title">{thumb_text}</div>
  <div class="sub">{sub}</div>
</body></html>"""

    with sync_playwright() as p:
        exec_path = _chrome_executable()
        kwargs: Dict[str, Any] = {"headless": True, "args": ["--no-sandbox", "--disable-setuid-sandbox"]}
        if exec_path:
            kwargs["executable_path"] = exec_path
        browser = p.chromium.launch(**kwargs)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.set_content(html, wait_until="load")
        page.screenshot(path=str(out_png), type="png")
        browser.close()
    return out_png
