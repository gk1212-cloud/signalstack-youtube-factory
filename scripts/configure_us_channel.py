#!/usr/bin/env python3
"""Configure connected YouTube channel metadata for the USA storytelling Shorts niche.

Uses YouTube Data API v3 channels.update (requires youtube.force-ssl scope, 50 quota units).
Preserves existing writable brandingSettings fields (unsubscribedTrailer, trackingAnalyticsAccountId)
before setting country='US', defaultLanguage='en-US', US-focused keywords, and description.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uploader.youtube_uploader import _build_youtube_client

TARGET_COUNTRY = "US"
TARGET_LANGUAGE = "en-US"
TARGET_KEYWORDS = (
    '"true stories" "us money stories" "hidden secrets" "psychology stories" '
    '"american business" "viral shorts" "plot twist" "did you know" '
    '"tech stories" "storytelling" "usa" "explained in 60 seconds"'
)
TARGET_DESCRIPTION = (
    "True stories, wild plot twists, and hidden money & psychology traps — told fast in under 60 seconds.\n\n"
    "New US-focused story Shorts drop twice daily:\n"
    "• 2:30 PM EST / 11:30 AM PST\n"
    "• 7:30 PM EST / 4:30 PM PST\n\n"
    "Subscribe for your daily dose of unbelievable real-world stories, business blunders, "
    "brain glitches, and survival dilemmas."
)


def main() -> int:
    yt = _build_youtube_client()
    if yt is None:
        print(json.dumps({"updated": False, "error": "missing_youtube_oauth_secrets"}))
        return 1

    res = yt.channels().list(part="id,snippet,brandingSettings", mine=True).execute()
    items = res.get("items") or []
    if not items:
        print(json.dumps({"updated": False, "error": "no_channel_found"}))
        return 1

    ch = items[0]
    ch_id = ch["id"]
    ch_title = ch.get("snippet", {}).get("title", "")
    existing_bs = (ch.get("brandingSettings") or {}).get("channel") or {}

    before = {
        "country": existing_bs.get("country"),
        "defaultLanguage": existing_bs.get("defaultLanguage"),
        "keywords": existing_bs.get("keywords"),
        "description": existing_bs.get("description", "")[:120],
    }

    # Preserve optional writable fields so channels.update never wipes them
    new_channel_bs = {
        "country": TARGET_COUNTRY,
        "defaultLanguage": TARGET_LANGUAGE,
        "keywords": TARGET_KEYWORDS,
        "description": TARGET_DESCRIPTION,
    }
    for keep_key in ("trackingAnalyticsAccountId", "unsubscribedTrailer"):
        if existing_bs.get(keep_key):
            new_channel_bs[keep_key] = existing_bs[keep_key]

    updated = yt.channels().update(
        part="brandingSettings",
        body={
            "id": ch_id,
            "brandingSettings": {
                "channel": new_channel_bs,
            },
        },
    ).execute()

    after_bs = (updated.get("brandingSettings") or {}).get("channel") or {}
    print(
        json.dumps(
            {
                "updated": True,
                "channel_id": ch_id,
                "channel_title": ch_title,
                "before": before,
                "after": {
                    "country": after_bs.get("country"),
                    "defaultLanguage": after_bs.get("defaultLanguage"),
                    "keywords": after_bs.get("keywords"),
                    "description": after_bs.get("description", "")[:120],
                },
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
