#!/usr/bin/env python3
"""Procedural Jiangnan pentatonic BGM & action/surface SFX synthesizer for 《风栖桃源》."""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SR = 22050
AUDIO_DIR = Path(__file__).resolve().parents[1] / "assets" / "audio"

# D-major pentatonic scale (Hz): warm Jiangnan village palette
NOTES = {
    "G2": 98.00,
    "A2": 110.00,
    "B2": 123.47,
    "D3": 146.83,
    "E3": 164.81,
    "Fs3": 185.00,
    "G3": 196.00,
    "A3": 220.00,
    "B3": 246.94,
    "D4": 293.66,
    "E4": 329.63,
    "Fs4": 369.99,
    "G4": 392.00,
    "A4": 440.00,
    "B4": 493.88,
    "D5": 587.33,
    "E5": 659.25,
    "Fs5": 739.99,
    "A5": 880.00,
    "B5": 987.77,
}


def write_wav(path: Path, samples: np.ndarray, stereo: bool = False) -> None:
    if stereo:
        arr = np.asarray(samples, dtype=np.float32)
        if arr.ndim == 1:
            arr = np.stack([arr, arr], axis=-1)
    else:
        arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    arr = np.nan_to_num(arr, nan=0.0, posinf=1.0, neginf=-1.0)
    pcm = np.clip(arr * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2 if stereo else 1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def guzheng_pluck(freq: float, dur: float, amp: float = 0.25) -> np.ndarray:
    """Warm plucked silk-string guzheng tone with fast attack & natural harmonic rolloff."""
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(t / 0.008, 1.0)
    wave_sig = np.zeros(n, dtype=np.float32)
    harmonics = [(1.0, 1.0, 1.35), (2.0, 0.42, 2.2), (3.0, 0.18, 3.6), (4.0, 0.08, 5.2)]
    for mult, weight, decay in harmonics:
        wave_sig += weight * np.sin(2.0 * np.pi * freq * mult * t) * np.exp(-decay * t)
    # Soft fingernail transient (tiny band-limited burst)
    rng = np.random.default_rng(int(freq * 100))
    burst = rng.normal(0.0, 0.04, n).astype(np.float32) * np.exp(-85.0 * t)
    out = (wave_sig + burst) * atk * amp
    fade_out = min(int(0.04 * SR), n // 4)
    if fade_out > 0:
        out[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
    return out


def dizi_note(freq: float, dur: float, amp: float = 0.14) -> np.ndarray:
    """Bright playful bamboo flute (Dizi) note with crisp spring articulation."""
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(t / 0.032, 1.0)
    rel = np.minimum((dur - t) / 0.06, 1.0)
    env = np.clip(atk * rel, 0.0, 1.0)
    vib = 0.005 * np.sin(2.0 * np.pi * 5.6 * t) * np.clip((t - 0.08) / 0.14, 0.0, 1.0)
    phase = 2.0 * np.pi * np.cumsum(freq * (1.0 + vib)) / SR
    tone = 0.78 * np.sin(phase) + 0.18 * np.sin(2.0 * phase) + 0.05 * np.sin(3.0 * phase)
    rng = np.random.default_rng(int(freq * 37))
    breath = rng.normal(0.0, 0.022, n).astype(np.float32)
    breath = np.convolve(breath, np.ones(5, dtype=np.float32) / 5.0, mode="same")
    return (tone + breath) * env * amp


def yangqin_pluck(freq: float, dur: float, amp: float = 0.18) -> np.ndarray:
    """Sparkling hammered dulcimer (Yangqin / Pipa) rhythmic bounce."""
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(t / 0.004, 1.0)
    sig = (
        0.72 * np.sin(2.0 * np.pi * freq * t) * np.exp(-3.8 * t)
        + 0.35 * np.sin(2.0 * np.pi * freq * 2.0 * t) * np.exp(-6.5 * t)
        + 0.14 * np.sin(2.0 * np.pi * freq * 3.0 * t) * np.exp(-10.0 * t)
    )
    fade = min(int(0.025 * SR), n // 4)
    if fade > 0:
        sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return sig * atk * amp


def ruan_bass(freq: float, dur: float, amp: float = 0.22) -> np.ndarray:
    """Warm bouncy mid-low plucked Zhongruan bass pulse."""
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(t / 0.005, 1.0)
    sig = (
        0.85 * np.sin(2.0 * np.pi * freq * t) * np.exp(-4.2 * t)
        + 0.30 * np.sin(2.0 * np.pi * freq * 2.0 * t) * np.exp(-7.5 * t)
    )
    fade = min(int(0.03 * SR), n // 4)
    if fade > 0:
        sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return sig * atk * amp


def woodblock_tap(pitch_hz: float = 860.0, amp: float = 0.075) -> np.ndarray:
    """Crisp Chinese Bangzi/Muyu wooden percussion tap."""
    n = int(round(0.065 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(t / 0.002, 1.0)
    sig = (np.sin(2.0 * np.pi * pitch_hz * t) + 0.35 * np.sin(2.0 * np.pi * pitch_hz * 1.92 * t)) * np.exp(-65.0 * t)
    return sig * atk * amp


def folk_drum(amp: float = 0.10) -> np.ndarray:
    """Soft springy Xiaotanggu folk drum thump."""
    n = int(round(0.11 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(t / 0.003, 1.0)
    f = 155.0 - 70.0 * np.minimum(t / 0.08, 1.0)
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    return np.sin(phase) * np.exp(-28.0 * t) * atk * amp


def shaker_hit(seed: int = 7, amp: float = 0.028) -> np.ndarray:
    n = int(round(0.045 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    h = rng.normal(0.0, 1.0, n).astype(np.float32)
    h = np.convolve(h, np.array([-0.5, 1.0, -0.5], dtype=np.float32), mode="same")
    return h * np.exp(-75.0 * t) * amp


def mix_into(buf: np.ndarray, start_sec: float, sig: np.ndarray, pan: float = 0.5) -> None:
    s0 = int(round(start_sec * SR))
    s1 = min(buf.shape[0], s0 + len(sig))
    if s1 <= s0 or s0 < 0:
        return
    chunk = sig[: s1 - s0]
    l_gain = np.cos(pan * np.pi * 0.5)
    r_gain = np.sin(pan * np.pi * 0.5)
    buf[s0:s1, 0] += chunk * l_gain
    buf[s0:s1, 1] += chunk * r_gain


def build_bgm_village() -> np.ndarray:
    """23.04s cheerful 125 BPM Jiangnan Silk-and-Bamboo (江南丝竹) spring loop."""
    beat = 0.48  # 125 BPM
    eighth = beat * 0.5  # 0.24s
    bar_len = beat * 4.0  # 1.92s
    num_bars = 12
    total_sec = num_bars * bar_len  # 23.04s
    fade_sec = 0.60
    raw_len = int(round((total_sec + fade_sec) * SR))
    buf = np.zeros((raw_len, 2), dtype=np.float32)

    # Bouncy 12-bar D-major pentatonic harmony progression (8 eighth-notes per bar)
    prog = [
        ("D3", ["D4", "Fs4", "A4", "D5"]),
        ("G3", ["G4", "B4", "D5", "A4"]),
        ("B2", ["B3", "Fs4", "B4", "D5"]),
        ("A2", ["A3", "E4", "A4", "E5"]),
        ("D3", ["D4", "Fs4", "A4", "Fs5"]),
        ("G3", ["G4", "B4", "D5", "E5"]),
        ("E3", ["E4", "A4", "B4", "E5"]),
        ("A2", ["A3", "E4", "A4", "Fs4"]),
        ("D3", ["D4", "A4", "D5", "Fs5"]),
        ("B2", ["B3", "D4", "Fs4", "B4"]),
        ("G3", ["G4", "B4", "D5", "A5"]),
        ("A2", ["A3", "E4", "A4", "D5"]),
    ]

    for bar in range(num_bars):
        t0 = bar * bar_len
        bass_root, arp = prog[bar]
        # Ruan bass boom-chuck groove (beats 1, 2-and, 3, 4-and)
        mix_into(buf, t0 + 0 * beat, ruan_bass(NOTES[bass_root], 0.44, 0.23), pan=0.48)
        mix_into(buf, t0 + 1.5 * beat, ruan_bass(NOTES[bass_root], 0.26, 0.14), pan=0.48)
        mix_into(buf, t0 + 2 * beat, ruan_bass(NOTES[arp[0]], 0.42, 0.19), pan=0.46)
        mix_into(buf, t0 + 3.5 * beat, ruan_bass(NOTES[bass_root], 0.24, 0.15), pan=0.52)

        # Light joyful percussion: drum on 1 & 3, woodblock on 2 & 4, shaker on 8ths
        mix_into(buf, t0 + 0 * beat, folk_drum(0.11), pan=0.50)
        mix_into(buf, t0 + 2 * beat, folk_drum(0.08), pan=0.50)
        mix_into(buf, t0 + 1 * beat, woodblock_tap(880.0, 0.065), pan=0.62)
        mix_into(buf, t0 + 3 * beat, woodblock_tap(1020.0, 0.070), pan=0.38)
        for e_idx in range(8):
            mix_into(buf, t0 + e_idx * eighth, shaker_hit(bar * 10 + e_idx, 0.022 if e_idx % 2 == 1 else 0.012), pan=0.58)
            # Sparkling Yangqin 8th-note dance
            n_arp = arp[(e_idx + bar) % 4]
            amp_y = 0.15 if e_idx % 2 == 0 else 0.10
            mix_into(buf, t0 + e_idx * eighth, yangqin_pluck(NOTES[n_arp], 0.34, amp_y), pan=0.34 if e_idx % 2 == 0 else 0.66)

    # Playful, singable Jiangnan Dizi & Guzheng lead melody in eighth-note steps
    # Tuple: (bar, step_eighth, note, dur_eighths, inst)
    lead = [
        # Bars 0-3: Bright jumping Guzheng theme
        (0, 0.0, "Fs5", 1.5, "gz"), (0, 1.5, "A5", 1.0, "gz"), (0, 2.5, "Fs5", 1.0, "gz"), (0, 3.5, "E5", 1.0, "gz"), (0, 4.5, "D5", 2.0, "gz"), (0, 6.5, "E5", 1.2, "gz"),
        (1, 0.0, "G4", 1.5, "gz"), (1, 1.5, "B4", 1.0, "gz"), (1, 2.5, "D5", 1.5, "gz"), (1, 4.0, "E5", 1.5, "gz"), (1, 5.5, "D5", 1.0, "gz"), (1, 6.5, "B4", 1.2, "gz"),
        (2, 0.0, "D5", 1.5, "gz"), (2, 1.5, "Fs5", 1.0, "gz"), (2, 2.5, "E5", 1.0, "gz"), (2, 3.5, "D5", 1.0, "gz"), (2, 4.5, "B4", 2.0, "gz"), (2, 6.5, "D5", 1.2, "gz"),
        (3, 0.0, "E5", 2.0, "gz"), (3, 2.0, "Fs5", 1.5, "gz"), (3, 3.5, "E5", 1.0, "gz"), (3, 4.5, "A4", 2.5, "gz"),
        # Bars 4-7: Cheerful Dizi bamboo flute variation with playful grace-note skips
        (4, 0.0, "A5", 0.5, "dz"), (4, 0.5, "B5", 1.5, "dz"), (4, 2.0, "A5", 1.5, "dz"), (4, 3.5, "Fs5", 1.5, "dz"), (4, 5.0, "E5", 1.5, "dz"), (4, 6.5, "D5", 1.5, "dz"),
        (5, 0.0, "D5", 1.0, "dz"), (5, 1.0, "E5", 1.0, "dz"), (5, 2.0, "G4", 1.5, "dz"), (5, 3.5, "B4", 1.5, "dz"), (5, 5.0, "D5", 2.5, "dz"),
        (6, 0.0, "E5", 1.5, "dz"), (6, 1.5, "Fs5", 1.0, "dz"), (6, 2.5, "A5", 1.5, "dz"), (6, 4.0, "Fs5", 1.5, "dz"), (6, 5.5, "E5", 1.5, "dz"), (6, 7.0, "D5", 1.0, "dz"),
        (7, 0.0, "E5", 3.0, "dz"), (7, 4.0, "D5", 1.5, "gz"), (7, 5.5, "E5", 1.2, "gz"), (7, 6.7, "Fs5", 1.2, "gz"),
        # Bars 8-11: Uplifting unison chorus (Dizi + Guzheng sparkle) -> cheerful turnaround to D5
        (8, 0.0, "A5", 1.5, "dz"), (8, 1.5, "Fs5", 1.0, "dz"), (8, 2.5, "D5", 1.5, "dz"), (8, 4.0, "E5", 1.5, "dz"), (8, 5.5, "Fs5", 1.5, "dz"), (8, 7.0, "A5", 1.0, "dz"),
        (9, 0.0, "B4", 1.5, "gz"), (9, 1.5, "D5", 1.5, "gz"), (9, 3.0, "Fs5", 1.5, "gz"), (9, 4.5, "E5", 1.5, "gz"), (9, 6.0, "D5", 1.5, "gz"),
        (10, 0.0, "B4", 1.0, "dz"), (10, 1.0, "D5", 1.0, "dz"), (10, 2.0, "E5", 1.5, "dz"), (10, 3.5, "Fs5", 1.5, "dz"), (10, 5.0, "A5", 1.5, "dz"), (10, 6.5, "Fs5", 1.5, "dz"),
        (11, 0.0, "E5", 1.5, "dz"), (11, 1.5, "D5", 1.0, "dz"), (11, 2.5, "E5", 1.5, "dz"), (11, 4.0, "D5", 3.5, "dz"),
        (11, 6.0, "A4", 1.0, "gz"), (11, 7.0, "E5", 1.0, "gz"),
    ]
    for bar, step, nname, d_eighths, inst in lead:
        when = bar * bar_len + step * eighth
        dur = d_eighths * eighth + 0.08
        if inst == "gz":
            mix_into(buf, when, guzheng_pluck(NOTES[nname], dur + 0.25, 0.25), pan=0.45)
        else:
            mix_into(buf, when, dizi_note(NOTES[nname], dur, 0.16), pan=0.55)

    # Seamless crossfade tail
    loop_n = int(round(total_sec * SR))
    fade_n = int(round(fade_sec * SR))
    out = buf[:loop_n].copy()
    tail = buf[loop_n : loop_n + fade_n]
    w = np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    out[:fade_n] = out[:fade_n] * (1.0 - w) + tail * w
    peak = float(np.max(np.abs(out))) + 1e-6
    if peak > 0.67:
        out *= 0.67 / peak
    return out


def build_step_grass() -> np.ndarray:
    n = int(round(0.12 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(101)
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    rustle = np.convolve(noise, np.array([0.25, -0.5, 0.25], dtype=np.float32), mode="same")
    thud = 0.35 * np.sin(2.0 * np.pi * (145.0 - 60.0 * t / 0.12) * t) * np.exp(-38.0 * t)
    env = np.maximum(0.0, np.sin(np.pi * np.clip(t / 0.12, 0.0, 1.0))) ** 1.2
    sig = (rustle * 0.28 + thud) * env
    return sig / (float(np.max(np.abs(sig))) + 1e-6) * 0.48


def build_step_stone() -> np.ndarray:
    n = int(round(0.09 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    click = (
        0.55 * np.sin(2.0 * np.pi * 680.0 * t)
        + 0.35 * np.sin(2.0 * np.pi * 1340.0 * t)
        + 0.25 * np.sin(2.0 * np.pi * 310.0 * t)
    ) * np.exp(-72.0 * t)
    atk = np.minimum(t / 0.002, 1.0)
    sig = click * atk
    return sig / (float(np.max(np.abs(sig))) + 1e-6) * 0.52


def build_step_wood() -> np.ndarray:
    n = int(round(0.11 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    wood = (
        0.65 * np.sin(2.0 * np.pi * 235.0 * t)
        + 0.35 * np.sin(2.0 * np.pi * 510.0 * t)
    ) * np.exp(-46.0 * t)
    atk = np.minimum(t / 0.003, 1.0)
    sig = wood * atk
    return sig / (float(np.max(np.abs(sig))) + 1e-6) * 0.58


def build_plant() -> np.ndarray:
    n = int(round(0.34 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(202)
    soil = rng.normal(0.0, 0.25, n).astype(np.float32)
    soil = np.convolve(soil, np.hanning(11).astype(np.float32) / 5.5, mode="same")
    soil *= np.sin(np.pi * np.clip(t / 0.28, 0.0, 1.0))
    out = soil.copy()
    # 5 crisp golden seed taps
    for k, ts in enumerate([0.05, 0.10, 0.145, 0.19, 0.24]):
        idx = int(ts * SR)
        m = min(int(0.035 * SR), n - idx)
        if m > 0:
            lt = np.arange(m, dtype=np.float32) / SR
            freq = 920.0 + k * 140.0
            out[idx : idx + m] += 0.40 * np.sin(2.0 * np.pi * freq * lt) * np.exp(-120.0 * lt)
    return out / (float(np.max(np.abs(out))) + 1e-6) * 0.60


def build_water() -> np.ndarray:
    n = int(round(0.52 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(303)
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    pour = np.convolve(noise, np.hanning(9).astype(np.float32) / 4.5, mode="same")
    pour *= np.maximum(0.0, np.sin(np.pi * np.clip(t / 0.45, 0.0, 1.0))) ** 0.8 * 0.22
    out = pour.copy()
    # Sparkling upward/downward water droplet blips
    for k, (ts, f0, f1) in enumerate([
        (0.07, 520.0, 980.0),
        (0.14, 640.0, 1180.0),
        (0.21, 580.0, 1080.0),
        (0.29, 720.0, 1320.0),
        (0.37, 660.0, 1140.0),
    ]):
        idx = int(ts * SR)
        m = min(int(0.07 * SR), n - idx)
        if m > 0:
            lt = np.arange(m, dtype=np.float32) / SR
            f_inst = f0 + (f1 - f0) * (lt / 0.07)
            phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
            out[idx : idx + m] += 0.34 * np.sin(phase) * np.exp(-52.0 * lt)
    return out / (float(np.max(np.abs(out))) + 1e-6) * 0.65


def build_harvest() -> np.ndarray:
    n = int(round(0.55 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(404)
    # Sickle crisp swish in first 0.15s
    swish = rng.normal(0.0, 0.35, n).astype(np.float32)
    swish = np.convolve(swish, np.array([0.2, 0.3, -0.5], dtype=np.float32), mode="same")
    swish *= np.exp(-26.0 * t) * np.minimum(t / 0.02, 1.0)
    out = swish.copy()
    # Joyful bright pentatonic harvest chime (D5 -> Fs5 -> A5)
    for ts, nname in [(0.12, "D5"), (0.20, "Fs5"), (0.28, "A5")]:
        idx = int(ts * SR)
        sig = guzheng_pluck(NOTES[nname], 0.30, 0.32)
        m = min(len(sig), n - idx)
        out[idx : idx + m] += sig[:m]
    return out / (float(np.max(np.abs(out))) + 1e-6) * 0.68


def build_talk_open() -> np.ndarray:
    n = int(round(0.16 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    chime = (
        0.55 * np.sin(2.0 * np.pi * 523.25 * t) * np.exp(-24.0 * t)
        + 0.35 * np.sin(2.0 * np.pi * 783.99 * np.maximum(t - 0.035, 0.0)) * np.exp(-28.0 * np.maximum(t - 0.035, 0.0)) * (t >= 0.035)
    )
    atk = np.minimum(t / 0.004, 1.0)
    sig = chime * atk
    return sig / (float(np.max(np.abs(sig))) + 1e-6) * 0.50


def build_dusk() -> np.ndarray:
    n = int(round(0.45 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    bell = (
        0.55 * np.sin(2.0 * np.pi * NOTES["A4"] * t)
        + 0.35 * np.sin(2.0 * np.pi * NOTES["D5"] * t)
        + 0.18 * np.sin(2.0 * np.pi * NOTES["A5"] * t) * np.exp(-6.0 * t)
    ) * np.exp(-5.5 * t) * np.minimum(t / 0.015, 1.0)
    return bell / (float(np.max(np.abs(bell))) + 1e-6) * 0.55


def build_fish_cast() -> np.ndarray:
    n = int(round(0.32 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(701)
    whoosh = rng.normal(0.0, 0.3, n).astype(np.float32)
    whoosh = np.convolve(whoosh, np.hanning(7).astype(np.float32) / 3.5, mode="same")
    whoosh *= np.exp(-14.0 * t) * np.minimum(t / 0.015, 1.0)
    plop_t = np.maximum(t - 0.16, 0.0)
    plop = np.sin(2.0 * np.pi * (380.0 + 320.0 * plop_t) * plop_t) * np.exp(-32.0 * plop_t) * (t >= 0.16)
    out = whoosh * 0.55 + plop * 0.65
    return out / (float(np.max(np.abs(out))) + 1e-6) * 0.62


def build_fish_catch() -> np.ndarray:
    n = int(round(0.55 * SR))
    out = np.zeros(n, dtype=np.float32)
    for ts, nname in [(0.0, "D4"), (0.09, "Fs4"), (0.18, "A4"), (0.27, "D5")]:
        idx = int(ts * SR)
        sig = guzheng_pluck(NOTES[nname], 0.28, 0.35)
        m = min(len(sig), n - idx)
        out[idx : idx + m] += sig[:m]
    return out / (float(np.max(np.abs(out))) + 1e-6) * 0.72


def build_gift() -> np.ndarray:
    n = int(round(0.42 * SR))
    out = np.zeros(n, dtype=np.float32)
    for ts, nname in [(0.0, "G4"), (0.10, "B4"), (0.20, "D5")]:
        idx = int(ts * SR)
        sig = guzheng_pluck(NOTES[nname], 0.24, 0.32)
        m = min(len(sig), n - idx)
        out[idx : idx + m] += sig[:m]
    return out / (float(np.max(np.abs(out))) + 1e-6) * 0.62


def build_ui_move() -> np.ndarray:
    n = int(round(0.08 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    sig = np.sin(2.0 * np.pi * 660.0 * t) * np.exp(-42.0 * t) * np.minimum(t / 0.003, 1.0)
    return sig / (float(np.max(np.abs(sig))) + 1e-6) * 0.42


def main() -> int:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    write_wav(AUDIO_DIR / "bgm_village.wav", build_bgm_village(), stereo=True)
    write_wav(AUDIO_DIR / "sfx_step_grass.wav", build_step_grass())
    write_wav(AUDIO_DIR / "sfx_step_stone.wav", build_step_stone())
    write_wav(AUDIO_DIR / "sfx_step_wood.wav", build_step_wood())
    write_wav(AUDIO_DIR / "sfx_plant.wav", build_plant())
    write_wav(AUDIO_DIR / "sfx_water.wav", build_water())
    write_wav(AUDIO_DIR / "sfx_harvest.wav", build_harvest())
    write_wav(AUDIO_DIR / "sfx_talk_open.wav", build_talk_open())
    write_wav(AUDIO_DIR / "sfx_dusk.wav", build_dusk())
    write_wav(AUDIO_DIR / "sfx_fish_cast.wav", build_fish_cast())
    write_wav(AUDIO_DIR / "sfx_fish_catch.wav", build_fish_catch())
    write_wav(AUDIO_DIR / "sfx_gift.wav", build_gift())
    write_wav(AUDIO_DIR / "sfx_ui_move.wav", build_ui_move())
    for p in sorted(AUDIO_DIR.iterdir()):
        print(f"{p.name:24s} {p.stat().st_size:9d} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
