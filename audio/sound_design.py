"""Procedural, 100% copyright-free background music + SFX synthesizer (numpy + FFmpeg)."""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path
from typing import Dict, List

import numpy as np

SR = 44100

MOOD_CHORDS: Dict[str, List[float]] = {
    "wonder": [130.81, 164.81, 196.00, 246.94],       # Cmaj7
    "punchy": [110.00, 130.81, 164.81, 220.00],       # Am
    "investigative": [146.83, 174.61, 220.00, 261.63],# Dm7
    "analytical": [123.47, 146.83, 185.00, 220.00],   # Bm7
    "technical": [98.00, 146.83, 196.00, 246.94],     # Gsus/G
    "hype": [146.83, 185.00, 220.00, 293.66],         # D drive
    "cinematic": [110.00, 164.81, 196.00, 261.63],    # Am7 open
    "tense": [92.50, 138.59, 146.83, 220.00],         # dark suspense
    "urgent": [103.83, 130.81, 155.56, 207.65],       # pulsing minor
}


def _save_wav(path: Path, samples: np.ndarray) -> None:
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def generate_sfx_wave(kind: str, duration: float = 0.55) -> np.ndarray:
    n = int(SR * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    rng = np.random.default_rng(42)

    if kind == "whoosh":
        noise = rng.normal(0, 0.4, n)
        env = np.sin(np.pi * t / duration) ** 2
        sweep = np.sin(2 * np.pi * (120 + 680 * t / duration) * t) * 0.25
        return (noise * 0.45 + sweep) * env
    if kind == "pop":
        freq = 520 * np.exp(-t * 14) + 120
        env = np.exp(-t * 18)
        return np.sin(2 * np.pi * freq * t) * env * 0.65
    if kind == "riser":
        freq = 140 + 420 * (t / duration) ** 2
        env = (t / duration) ** 1.5 * np.exp(-np.maximum(0, t - duration * 0.85) * 30)
        return np.sin(2 * np.pi * freq * t) * env * 0.45
    if kind == "boom":
        freq = 115 * np.exp(-t * 6.0) + 38
        env = np.exp(-t * 5.0)
        return np.sin(2 * np.pi * freq * t) * env * 0.85
    if kind == "tick":
        pulse = np.zeros(n)
        for pos in [0.0, 0.28]:
            idx = int(pos * SR)
            if idx < n:
                span = min(int(0.06 * SR), n - idx)
                lt = np.linspace(0, 0.06, span)
                pulse[idx : idx + span] += np.sin(2 * np.pi * 1100 * lt) * np.exp(-lt * 45) * 0.5
        return pulse
    # chime
    env = np.exp(-t * 5.5)
    return (np.sin(2 * np.pi * 523.25 * t) + 0.5 * np.sin(2 * np.pi * 783.99 * t)) * env * 0.4


def generate_background_bed(duration: float, mood: str, out_wav: Path, sfx_events: List[Dict]) -> Path:
    """Synthesize ambient synth bed + placed SFX cues matching exact scene start times."""
    n = max(SR, int(SR * (duration + 0.3)))
    t = np.linspace(0, n / SR, n, endpoint=False)
    chord = MOOD_CHORDS.get(mood, MOOD_CHORDS["cinematic"])

    bed = np.zeros(n, dtype=np.float32)
    # Slow breathing pad chord
    for i, freq in enumerate(chord):
        lfo = 0.72 + 0.28 * np.sin(2 * np.pi * (0.09 + i * 0.03) * t)
        bed += (np.sin(2 * np.pi * freq * t) * 0.14 + np.sin(2 * np.pi * freq * 2 * t) * 0.03) * lfo

    # Subtle pulsing sub rhythm for YouTube pacing energy
    bpm = 112 if mood in {"hype", "punchy", "urgent"} else 90
    beat_hz = bpm / 60.0
    beat_phase = (t * beat_hz) % 1.0
    pulse = np.exp(-beat_phase * 11.0) * np.sin(2 * np.pi * 58 * t) * 0.18
    bed += pulse

    # Smooth fade in/out
    fade_n = min(int(SR * 0.9), n // 6)
    bed[:fade_n] *= np.linspace(0, 1, fade_n)
    bed[-fade_n:] *= np.linspace(1, 0, fade_n)

    # Layer SFX hits at exact scene transitions
    for ev in sfx_events:
        kind = str(ev.get("sfx", "pop"))
        start_idx = int(max(0.0, float(ev.get("start", 0.0))) * SR)
        wave_data = generate_sfx_wave(kind, duration=0.55 if kind != "riser" else 0.95)
        end_idx = min(n, start_idx + len(wave_data))
        if start_idx < n:
            bed[start_idx:end_idx] += wave_data[: end_idx - start_idx] * 0.85

    _save_wav(out_wav, bed)
    return out_wav


def mix_master_audio(
    scene_audio_files: List[Path],
    scene_durations: List[float],
    mood: str,
    sfx_events: List[Dict],
    out_path: Path,
    music_volume: float = 0.16,
) -> Path:
    """Concatenate padded scene narration clips and mix under procedural music+SFX bed via FFmpeg."""
    total_dur = sum(scene_durations)
    bed_wav = out_path.parent / "bg_sfx_bed.wav"
    generate_background_bed(total_dur, mood, bed_wav, sfx_events)

    # Convert & pad each scene narration to exact scene duration WAV (44.1kHz mono)
    padded_wavs: List[Path] = []
    for idx, (src, dur) in enumerate(zip(scene_audio_files, scene_durations)):
        pw = out_path.parent / f"vo_pad_{idx}.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(src),
                "-af",
                f"aresample={SR},apad=whole_dur={dur:.3f}",
                "-t",
                f"{dur:.3f}",
                "-ac",
                "1",
                str(pw),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        padded_wavs.append(pw)

    concat_list = out_path.parent / "vo_concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for pw in padded_wavs:
            f.write(f"file '{pw.resolve()}'\n")

    vo_master = out_path.parent / "vo_master.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(vo_master)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Mix voiceover (loud & crisp) over ducked music+SFX bed
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(vo_master),
            "-i",
            str(bed_wav),
            "-filter_complex",
            f"[0:a]volume=1.15[vo];[1:a]volume={music_volume:.2f}[bg];[vo][bg]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[out]",
            "-map",
            "[out]",
            "-ar",
            str(SR),
            "-ac",
            "2",
            str(out_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_path
