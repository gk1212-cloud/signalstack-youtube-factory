"""Optional Automated Visual Critic using free-tier Gemini Vision (GEMINI_API_KEY).

Inspired by make-short's fresh-critic rule: inspects the rendered contact sheet PNG
for readability, framing, overlaps, and brightness. Never blocks uploads if no key is
set or if Gemini returns 429/503.
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any, Dict

import requests


def run_visual_critic(contact_sheet_path: Path, title: str = "") -> Dict[str, Any]:
    """Send contact sheet PNG to free Gemini Vision and return JSON score/notes."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return {"ran": False, "reason": "no_gemini_api_key"}
    if not contact_sheet_path.exists():
        return {"ran": False, "reason": "missing_contact_sheet"}

    b64 = base64.b64encode(contact_sheet_path.read_bytes()).decode("ascii")
    prompt = (
        f"You are a harsh YouTube Shorts visual critic reviewing a contact sheet for '{title}'. "
        "Check: (1) readable text/captions with zero glued words, (2) faces big & clear, "
        "(3) no stamps/props overlapping character faces, (4) bright attractive colors (not dark muddy). "
        'Return ONLY JSON: {"score": 1-10, "passed": true/false, "issues": ["short note"]}'
    )

    for model in ("gemini-3.5-flash-lite", "gemini-3.8-flash"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inlineData": {"mimeType": "image/png", "data": b64}},
                    ]
                }
            ],
            "generationConfig": {"responseMimeType": "application/json"},
        }
        try:
            r = requests.post(url, json=payload, timeout=25)
            if r.status_code != 200:
                continue
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            parsed["ran"] = True
            parsed["model"] = model
            return parsed
        except Exception:
            continue

    return {"ran": False, "reason": "gemini_unavailable"}
