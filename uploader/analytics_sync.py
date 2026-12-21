"""Closed-loop YouTube stats sync: pulls real views/likes/comments and updates UCB1 bandit rewards."""

from __future__ import annotations

from typing import Dict

from brain.algo_brain import compute_video_reward, update_bandit_score
from brain.growth_agent import ANALYTICS_PATH, CONFIG_PATH, load_json, load_yaml, save_json
from uploader.youtube_uploader import _build_youtube_client


def sync_youtube_analytics() -> Dict[str, int]:
    """Pull latest stats for uploaded videos and feed rewards straight into the pure AI algorithm."""
    youtube = _build_youtube_client()
    if youtube is None:
        return {"synced": 0, "skipped_no_credentials": 1}

    cfg = load_yaml(CONFIG_PATH)
    lr = float(cfg.get("brain", {}).get("learning_rate", 0.25))
    analytics = load_json(ANALYTICS_PATH, {"niche_scores": {}, "style_scores": {}, "hook_scores": {}, "videos": []})
    tracked = [v for v in analytics.get("videos", []) if v.get("youtube_video_id")]
    if not tracked:
        return {"synced": 0}

    id_map = {v["youtube_video_id"]: v for v in tracked[-50:]}
    ids = list(id_map.keys())
    res = youtube.videos().list(part="statistics", id=",".join(ids)).execute()

    synced = 0
    for item in res.get("items", []):
        vid = item["id"]
        stats = item.get("statistics", {})
        rec = id_map.get(vid)
        if not rec:
            continue
        views = int(stats.get("viewCount", 0))
        likes = int(stats.get("likeCount", 0))
        comments = int(stats.get("commentCount", 0))
        rec["views"] = views
        rec["likes"] = likes
        rec["comments"] = comments
        reward = compute_video_reward(views, likes, comments)
        rec["reward"] = reward

        for bucket, key in [
            ("niche_scores", rec.get("niche")),
            ("style_scores", rec.get("style")),
            ("hook_scores", rec.get("hook_formula")),
        ]:
            if key:
                entry = analytics.setdefault(bucket, {}).setdefault(key, {"runs": 1, "score": 1.0})
                update_bandit_score(entry, reward, learning_rate=lr)
        synced += 1

    save_json(ANALYTICS_PATH, analytics)
    return {"synced": synced}
