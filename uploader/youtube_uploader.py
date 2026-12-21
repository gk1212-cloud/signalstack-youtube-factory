"""Direct YouTube Data API v3 uploader: MP4, custom thumbnail, Series Playlist, debate comment."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from brain.jarvis import ESTIMATED_UNITS_PER_UPLOAD, enqueue_pending_upload, record_quota_usage


def _build_youtube_client():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    client_id = os.getenv("YOUTUBE_CLIENT_ID", "").strip()
    client_secret = os.getenv("YOUTUBE_CLIENT_SECRET", "").strip()
    refresh_token = os.getenv("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (client_id and client_secret and refresh_token):
        return None

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=[
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.force-ssl",
            "https://www.googleapis.com/auth/youtube.readonly",
        ],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def _get_or_create_playlist(youtube, title: str, privacy: str) -> Optional[str]:
    try:
        res = youtube.playlists().list(part="snippet", mine=True, maxResults=50).execute()
        for item in res.get("items", []):
            if item.get("snippet", {}).get("title") == title:
                return item["id"]
        created = youtube.playlists().insert(
            part="snippet,status",
            body={
                "snippet": {"title": title, "description": f"Automated series playlist: {title}"},
                "status": {"privacyStatus": privacy},
            },
        ).execute()
        return created.get("id")
    except Exception:
        return None


def upload_video_bundle(
    job: Dict[str, Any],
    mp4_path: Path,
    thumb_path: Path,
    yt_config: Dict[str, Any],
    quota_remaining: int,
) -> Dict[str, Any]:
    """
    Upload MP4 directly to YouTube + set custom thumbnail + attach to Series Playlist + post debate comment.
    Gracefully queues to state/upload_queue.json if OAuth secrets aren't set or quota is low.
    """
    if quota_remaining < ESTIMATED_UNITS_PER_UPLOAD:
        enqueue_pending_upload(job, mp4_path, thumb_path, "quota_limit")
        return {"status": "queued_quota_limit", "video_id": None}

    youtube = _build_youtube_client()
    if youtube is None:
        enqueue_pending_upload(job, mp4_path, thumb_path, "missing_youtube_oauth_secrets")
        return {"status": "queued_no_credentials", "video_id": None}

    from googleapiclient.http import MediaFileUpload

    seo = job["seo"]
    privacy = os.getenv("YOUTUBE_PRIVACY", yt_config.get("default_privacy", "private"))
    body = {
        "snippet": {
            "title": seo["title"],
            "description": seo["description"],
            "tags": seo["tags"],
            "categoryId": str(yt_config.get("category_id", "28")),
            "defaultLanguage": "en-US",
            "defaultAudioLanguage": "en-US",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": bool(yt_config.get("made_for_kids", False)),
            "containsSyntheticMedia": bool(yt_config.get("contains_synthetic_media", True)),
        },
    }

    media = MediaFileUpload(str(mp4_path), mimetype="video/mp4", resumable=True, chunksize=5 * 1024 * 1024)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response["id"]
    units_used = 1600

    # Custom thumbnail (landscape 1280x720 — skip for vertical 9:16 Shorts)
    if thumb_path.exists() and job.get("aspect_ratio") == "16:9":
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumb_path), mimetype="image/png"),
            ).execute()
            units_used += 50
        except Exception:
            pass

    # Attach to Series Playlist so Part 1 auto-plays straight into Part 2 -> Part 3+!
    if yt_config.get("auto_create_playlist", True):
        pl_id = _get_or_create_playlist(youtube, seo.get("playlist_title", job["series_title"]), privacy)
        if pl_id:
            try:
                youtube.playlistItems().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "playlistId": pl_id,
                            "resourceId": {"kind": "youtube#video", "videoId": video_id},
                        }
                    },
                ).execute()
                units_used += 50
            except Exception:
                pass

    # Post engagement debate comment
    if yt_config.get("auto_post_debate_comment", True) and seo.get("pinned_comment"):
        try:
            youtube.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {"snippet": {"textOriginal": seo["pinned_comment"]}},
                    }
                },
            ).execute()
            units_used += 50
        except Exception:
            pass

    record_quota_usage(units_used)
    return {
        "status": f"uploaded_{privacy}",
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "quota_used": units_used,
    }


def verify_youtube_connection() -> Dict[str, Any]:
    """Verify OAuth secrets against the real YouTube channel (costs only 1 API quota unit)."""
    youtube = _build_youtube_client()
    if youtube is None:
        return {"connected": False, "reason": "Missing YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN secrets."}
    res = youtube.channels().list(part="snippet,statistics", mine=True).execute()
    items = res.get("items", [])
    if not items:
        return {"connected": False, "reason": "Authenticated Google account has no YouTube channel yet."}
    ch = items[0]
    record_quota_usage(1)
    return {
        "connected": True,
        "channel_id": ch["id"],
        "channel_title": ch.get("snippet", {}).get("title", ""),
        "subscribers": ch.get("statistics", {}).get("subscriberCount", "0"),
    }
