"""Deterministic PCM WAV synthesizers for V8, V12, W16, and EV engine loops."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 24_000
DURATION_SEC = 1.0

ENGINE_AUDIO_FILES = {
    "v8": "assets/engine-v8.wav",
    "v12": "assets/engine-v12.wav",
    "w16": "assets/engine-w16.wav",
    "ev": "assets/engine-ev.wav",
}


def _v8_wave(t: float, _index: int) -> float:
    # Cross-plane V8: fundamental 44 Hz + uneven 4-pulse firing ripple at 22/44 Hz
    lope = 0.78 + 0.22 * math.sin(math.tau * 11.0 * t + 0.35 * math.sin(math.tau * 22.0 * t))
    sig = (
        0.44 * math.sin(math.tau * 44.0 * t)
        + 0.26 * math.sin(math.tau * 88.0 * t + 0.25)
        + 0.16 * math.sin(math.tau * 132.0 * t + 0.7)
        + 0.10 * math.sin(math.tau * 176.0 * t)
        + 0.05 * math.sin(math.tau * 264.0 * t + 0.5)
    )
    return sig * lope


def _v12_wave(t: float, _index: int) -> float:
    # Smooth high-rev V12: 6-pulse firing & rich 3rd/6th/9th upper harmonics
    pulse = 0.90 + 0.10 * math.sin(math.tau * 36.0 * t)
    sig = (
        0.34 * math.sin(math.tau * 60.0 * t)
        + 0.28 * math.sin(math.tau * 120.0 * t + 0.2)
        + 0.22 * math.sin(math.tau * 180.0 * t + 0.5)
        + 0.12 * math.sin(math.tau * 240.0 * t)
        + 0.08 * math.sin(math.tau * 360.0 * t + 0.3)
        + 0.04 * math.sin(math.tau * 540.0 * t)
    )
    return sig * pulse


def _w16_wave(t: float, _index: int) -> float:
    # Deep W16 quad-turbo: 36 Hz low growl + 8-pulse rumble + subtle high-freq turbo whistle
    rumble = 0.84 + 0.16 * math.sin(math.tau * 28.0 * t)
    low = (
        0.46 * math.sin(math.tau * 36.0 * t)
        + 0.26 * math.sin(math.tau * 72.0 * t + 0.15)
        + 0.14 * math.sin(math.tau * 144.0 * t)
        + 0.08 * math.sin(math.tau * 216.0 * t + 0.4)
    )
    turbo = 0.045 * math.sin(math.tau * 1140.0 * t) + 0.025 * math.sin(math.tau * 1440.0 * t)
    return low * rumble + turbo


def _ev_wave(t: float, _index: int) -> float:
    # Pure electric powertrain: smooth two-tone motor whine + inverter harmonic, zero firing pulses
    return (
        0.42 * math.sin(math.tau * 180.0 * t)
        + 0.26 * math.sin(math.tau * 360.0 * t + 0.2)
        + 0.14 * math.sin(math.tau * 720.0 * t + 0.5)
        + 0.07 * math.sin(math.tau * 1080.0 * t)
        + 0.035 * math.sin(math.tau * 1620.0 * t)
    )


_GENERATORS = {
    "v8": _v8_wave,
    "v12": _v12_wave,
    "w16": _w16_wave,
    "ev": _ev_wave,
}


def write_wav_loop(path: Path, waveform) -> None:
    total_frames = round(DURATION_SEC * SAMPLE_RATE)
    frames = b"".join(
        struct.pack("<h", max(-32767, min(32767, round(waveform(i / SAMPLE_RATE, i) * 30_000))))
        for i in range(total_frames)
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        stream.writeframes(frames)


def write_engine_wavs(assets_dir: Path) -> list[Path]:
    written = []
    for kind, fn in _GENERATORS.items():
        out_path = assets_dir / f"engine-{kind}.wav"
        write_wav_loop(out_path, fn)
        written.append(out_path)
    return written


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2] / "showcases" / "ai-3d-games" / "arcade_rally_3d" / "assets"
    paths = write_engine_wavs(root)
    print(f"Wrote {len(paths)} engine WAV loops to {root}")
