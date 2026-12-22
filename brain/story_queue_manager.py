"""Hand-crafted Story Queue Manager (Option 3 priority layer).

Release priority:
  1. Unplayed hand-crafted stories in story_queue/<track>/*.json
  2. Free no-card LLM generation (Gemini -> Groq) when queue is empty
  3. Pure algorithmic channel agent fallback (zero downtime)

Consumed story IDs are tracked safely in state/story_queue_state.json ONLY after
a job finishes rendering/uploading (so failed runs never drop a story).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
QUEUE_DIR = ROOT / "story_queue"
QUEUE_STATE_PATH = ROOT / "state" / "story_queue_state.json"

DEFAULT_QUEUE_STATE: Dict[str, Any] = {
    "consumed_ids": [],
    "history": [],
    "updated_utc": None,
}


def load_queue_state() -> Dict[str, Any]:
    if not QUEUE_STATE_PATH.exists():
        return dict(DEFAULT_QUEUE_STATE)
    try:
        data = json.loads(QUEUE_STATE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("consumed_ids", [])
            data.setdefault("history", [])
            return data
    except Exception:
        pass
    return dict(DEFAULT_QUEUE_STATE)


def save_queue_state(state: Dict[str, Any]) -> None:
    QUEUE_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    state["updated_utc"] = datetime.now(timezone.utc).isoformat()
    QUEUE_STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def _load_track_items(track: str) -> List[Dict[str, Any]]:
    track_dir = QUEUE_DIR / track
    if not track_dir.exists():
        return []
    items: List[Dict[str, Any]] = []
    for path in sorted(track_dir.glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[StoryQueue] Skipping invalid JSON {path.name}: {exc}")
            continue
        batch = raw if isinstance(raw, list) else raw.get("stories", [raw])
        for entry in batch:
            if not isinstance(entry, dict):
                continue
            if not entry.get("topic_id") or not entry.get("parts"):
                continue
            item = dict(entry)
            item["_queue_file"] = str(path.relative_to(ROOT))
            items.append(item)
    return items


def queue_status() -> Dict[str, Dict[str, int]]:
    state = load_queue_state()
    consumed = set(state.get("consumed_ids", []))
    out: Dict[str, Dict[str, int]] = {}
    for track in ("shorts", "longform"):
        items = _load_track_items(track)
        rem = sum(1 for it in items if it["topic_id"] not in consumed)
        out[track] = {"total": len(items), "remaining": rem, "consumed": len(items) - rem}
    return out


def pop_next_queued_story(track: str, excluded_ids: Optional[set] = None) -> Optional[Dict[str, Any]]:
    """Return the next unplayed hand-crafted story for `track` without marking it consumed yet."""
    state = load_queue_state()
    consumed = set(state.get("consumed_ids", []))
    excluded = set(excluded_ids or set())
    for item in _load_track_items(track):
        tid = item["topic_id"]
        if tid in consumed or tid in excluded:
            continue
        plan = dict(item)
        plan["track"] = track
        plan["total_parts"] = len(plan["parts"])
        plan["source"] = "handcrafted_story_queue"
        plan["research_source"] = "handcrafted_batch"
        plan["agent_critique"] = {"quality_score": 98, "critique_notes": [], "passed": True}
        plan["research_candidates_checked"] = 0
        plan["top_research_picks"] = []
        return plan
    return None


def mark_story_consumed(topic_id: str, track: str, title: str = "") -> None:
    """Persist a queued story ID as consumed once its series completes."""
    state = load_queue_state()
    consumed = state.setdefault("consumed_ids", [])
    if topic_id not in consumed:
        consumed.append(topic_id)
    history = state.setdefault("history", [])
    history.append(
        {
            "topic_id": topic_id,
            "track": track,
            "title": title,
            "consumed_utc": datetime.now(timezone.utc).isoformat(),
        }
    )
    state["history"] = history[-100:]
    save_queue_state(state)
