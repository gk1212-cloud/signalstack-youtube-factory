"""
Shared Turn Controller (Baton) enforcing the exact alternating release cadence:

    Full Shorts Story (Part 1 -> Part 2 -> Part 3 Complete)
      --> 1 Long-Form Video (Ep. 1/5)
      --> Next Full Shorts Story (Part 1 -> Part 2 -> Part 3 Complete)
      --> 1 Long-Form Video (Ep. 2/5)
      --> ...repeats forever!

Both workflows remain 100% separate (`shorts_factory.yml` & `longform_video_factory.yml`).
Each checks `state/turn_controller.json` before rendering and skips cleanly if it is not its turn.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

from brain.growth_agent import load_json, save_json

ROOT = Path(__file__).resolve().parent.parent
TURN_STATE_PATH = ROOT / "state" / "turn_controller.json"

DEFAULT_TURN_STATE: Dict[str, Any] = {
    "next_turn": "shorts",
    "last_completed_turn": None,
    "shorts_stories_completed": 0,
    "longform_videos_generated": 0,
    "turn_history": [],
    "updated_utc": None,
}


def load_turn_state() -> Dict[str, Any]:
    return load_json(TURN_STATE_PATH, dict(DEFAULT_TURN_STATE))


def _is_shorts_only() -> bool:
    try:
        import yaml
        cfg = yaml.safe_load((ROOT / "config" / "factory_config.yaml").read_text(encoding="utf-8")) or {}
        return bool((cfg.get("tracks") or {}).get("shorts_only", False))
    except Exception:
        return False


def check_turn_allowed(track: str, force: bool = False) -> Tuple[bool, str, Dict[str, Any]]:
    """Return (allowed, reason, turn_state) for the requested workflow track."""
    state = load_turn_state()
    if _is_shorts_only():
        if track == "shorts" or force:
            return True, "shorts_only_mode_enabled", state
        return False, "longform_retired (shorts_only_mode_enabled)", state
    expected = state.get("next_turn", "shorts")
    if force:
        return True, f"force_override (baton is currently '{expected}')", state
    if expected == track:
        return True, f"baton_granted ('{track}' turn active)", state
    if track == "longform":
        return False, f"waiting_for_shorts_story_to_complete (next_turn='{expected}')", state
    return False, f"waiting_for_longform_video_turn (next_turn='{expected}')", state


def advance_turn_after_job(
    job: Dict[str, Any],
    series_completed: bool,
    force_used: bool = False,
) -> Dict[str, Any]:
    """Update the baton after a successful render/upload."""
    state = load_turn_state()
    track = job.get("track", "longform")
    part_num = job.get("part_number")
    total_parts = job.get("total_parts")
    now = datetime.now(timezone.utc).isoformat()
    shorts_only = _is_shorts_only()
    was_my_turn = state.get("next_turn", "shorts") == track

    event = "part_done"
    if track == "shorts":
        if series_completed:
            event = "shorts_story_completed"
            state["shorts_stories_completed"] = int(state.get("shorts_stories_completed", 0)) + 1
            if shorts_only:
                state["next_turn"] = "shorts"
            elif was_my_turn or not force_used:
                state["next_turn"] = "longform"
        else:
            event = "shorts_part_done"
            if shorts_only or was_my_turn or not force_used:
                state["next_turn"] = "shorts"
    else:
        event = "longform_series_completed" if series_completed else "longform_video_done"
        state["longform_videos_generated"] = int(state.get("longform_videos_generated", 0)) + 1
        # Immediately hand the baton back to Shorts after 1 Long-Form video!
        if shorts_only or was_my_turn or not force_used:
            state["next_turn"] = "shorts"

    state["last_completed_turn"] = track
    state["updated_utc"] = now
    history = state.setdefault("turn_history", [])
    history.append(
        {
            "track": track,
            "event": event,
            "job_id": job.get("job_id"),
            "topic_id": job.get("topic_id"),
            "part": f"{part_num}/{total_parts}" if part_num and total_parts else "oneshot",
            "next_turn_after": state["next_turn"],
            "utc": now,
        }
    )
    state["turn_history"] = history[-50:]
    save_json(TURN_STATE_PATH, state)
    return state
