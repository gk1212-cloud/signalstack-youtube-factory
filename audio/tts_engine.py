"""Free neural voiceover engine using Edge-TTS with exact word timestamps + offline fallback."""

from __future__ import annotations

import asyncio
import math
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _ffprobe_duration(path: Path) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            text=True,
        ).strip()
        return max(0.5, float(out))
    except Exception:
        return 4.0


def _estimate_word_timings(text: str, duration: float) -> List[Dict[str, Any]]:
    words = [w for w in text.strip().split() if w]
    if not words:
        return []
    weights = [max(2, len(w)) for w in words]
    total_w = sum(weights)
    cursor = 0.08
    usable = max(0.5, duration - 0.16)
    timings = []
    for w, wt in zip(words, weights):
        seg = usable * (wt / total_w)
        timings.append({"word": w, "start": round(cursor, 3), "end": round(cursor + seg, 3)})
        cursor += seg
    return timings


async def _edge_tts_synth(text: str, voice: str, rate: str, out_mp3: Path) -> List[Dict[str, Any]]:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    word_events: List[Dict[str, Any]] = []
    with open(out_mp3, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = float(chunk["offset"]) / 10_000_000.0
                dur_s = float(chunk["duration"]) / 10_000_000.0
                word_events.append(
                    {
                        "word": str(chunk["text"]),
                        "start": round(start_s, 3),
                        "end": round(start_s + max(0.08, dur_s), 3),
                    }
                )
    return word_events


def _write_fallback_speech_bed(out_wav: Path, duration: float) -> None:
    """Create a gentle silent/soft-pulse WAV fallback if network TTS is unavailable."""
    sr = 24000
    n_samples = int(sr * duration)
    with wave.open(str(out_wav), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sr
            # Very subtle low-level silence with tiny fade marker so FFmpeg always gets valid audio
            val = int(120 * math.sin(2 * math.pi * 110 * t) * math.exp(-t * 3.0))
            frames += int(val).to_bytes(2, byteorder="little", signed=True)
        wf.writeframes(bytes(frames))


def synthesize_scene_audio(
    text: str,
    voice: str,
    rate: str,
    out_dir: Path,
    scene_id: str,
) -> Tuple[Path, float, List[Dict[str, Any]], str]:
    """
    Generate voiceover audio + word-level timestamps for one scene.
    Tries Edge-TTS first (free neural voice), gracefully falls back to timed audio if offline.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = out_dir / f"{scene_id}.mp3"
    wav_path = out_dir / f"{scene_id}.wav"

    try:
        word_events = asyncio.run(_edge_tts_synth(text, voice, rate, mp3_path))
        if mp3_path.exists() and mp3_path.stat().st_size > 800:
            dur = _ffprobe_duration(mp3_path)
            if not word_events:
                word_events = _estimate_word_timings(text, dur)
            return mp3_path, round(dur + 0.35, 3), word_events, "edge_tts"
    except Exception:
        pass

    # Fallback duration estimated at natural American narration pace (~2.6 words/sec)
    est_dur = max(3.6, min(14.0, len(text.split()) / 2.6 + 0.8))
    _write_fallback_speech_bed(wav_path, est_dur)
    return wav_path, round(est_dur, 3), _estimate_word_timings(text, est_dur - 0.3), "offline_timed_fallback"
