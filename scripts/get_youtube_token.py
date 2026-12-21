#!/usr/bin/env python3
"""
One-time helper to generate YOUTUBE_REFRESH_TOKEN for free GitHub Actions uploads.

Steps:
1. Go to Google Cloud Console (free, no billing needed for YouTube Data API v3).
2. Enable "YouTube Data API v3".
3. Create an OAuth 2.0 Client ID (Desktop app) and download client_secret.json.
4. Put client_secret.json next to this script's parent folder and run:
     python3 scripts/get_youtube_token.py
5. Copy the printed CLIENT_ID, CLIENT_SECRET, and REFRESH_TOKEN into GitHub Repo Secrets.
"""

from __future__ import annotations

import json
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def main() -> None:
    secret_file = Path("client_secret.json")
    if not secret_file.exists():
        raise SystemExit("Place your downloaded client_secret.json in the repo root and re-run.")

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    raw = json.loads(secret_file.read_text(encoding="utf-8"))
    info = raw.get("installed") or raw.get("web") or {}

    print("\n=== SAVE THESE 3 VALUES AS GITHUB REPOSITORY SECRETS ===")
    print("Go to: https://github.com/gk1212-cloud/signalstack-youtube-factory/settings/secrets/actions")
    print(f"YOUTUBE_CLIENT_ID={info.get('client_id', '')}")
    print(f"YOUTUBE_CLIENT_SECRET={info.get('client_secret', '')}")
    print(f"YOUTUBE_REFRESH_TOKEN={creds.refresh_token}")
    print("Optional Variable (Settings -> Variables): YOUTUBE_PRIVACY = private (or public after audit)")
    print("========================================================\n")


if __name__ == "__main__":
    main()
