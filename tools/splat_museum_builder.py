#!/usr/bin/env python3
"""Procedural CC0 SFX & 3-gallery Wave 3 3DGS Museum builder for Splat Museum Hybrid (Milestone F5)."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "splat_museum_hybrid"
ASSETS_DIR = GAME_DIR / "assets"
STAGES_DIR = GAME_DIR / "stages"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_audio(path: Path, duration: float, waveform) -> None:
    rate = 24_000
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        frames = bytearray()
        total = round(duration * rate)
        for index in range(total):
            sample = max(-1.0, min(1.0, float(waveform(index / rate, index))))
            frames.extend(struct.pack("<h", round(sample * 30_000)))
        stream.writeframes(bytes(frames))


def exhibit_stamp(t: float, _index: int) -> float:
    notes = (659.25, 880.00, 1174.66)
    step = min(2, int(t / 0.08))
    freq = notes[step]
    local_t = t - step * 0.08
    env = (1.0 - math.exp(-local_t * 360.0)) * math.exp(-t * 7.5)
    return env * (0.55 * math.sin(math.tau * freq * t) + 0.24 * math.sin(math.tau * freq * 1.5 * t))


def param_tick(t: float, _index: int) -> float:
    env = (1.0 - math.exp(-t * 900.0)) * math.exp(-t * 45.0)
    return env * 0.52 * math.sin(math.tau * 1046.5 * t)


def tour_complete(t: float, _index: int) -> float:
    if t < 0.13:
        freq, local_t = 523.25, t
    elif t < 0.26:
        freq, local_t = 659.25, t - 0.13
    elif t < 0.40:
        freq, local_t = 783.99, t - 0.26
    else:
        freq, local_t = 1046.50, t - 0.40
    env = (1.0 - math.exp(-local_t * 250.0)) * math.exp(-local_t * 4.2)
    return env * (0.52 * math.sin(math.tau * freq * t) + 0.26 * math.sin(math.tau * freq * 2.0 * t))


GALLERIES = [
    {
        "dir": "star_rotunda",
        "id": "star-rotunda",
        "node": "StarRotundaGallery",
        "name": "Star Rotunda",
        "difficulty": "Sculpture 3DGS",
        "splat_preset": "sculpture",
        "splat_seed": 42,
        "require_night": False,
        "keyframe_preset": "crystal",
        "sun_dir": "(0.35, 0.78, -0.45)",
        "sky_color": "(0.76, 0.84, 0.96)",
        "ground_color": "(0.24, 0.25, 0.29)",
        "plinth_color": "(0.28, 0.30, 0.35)",
        "column_color": "(0.82, 0.18, 0.16)",
        "light_energy": 1.8,
        "light_seed": 77,
        "exhibits": [
            {
                "id": "star_relic",
                "name": "STAR RELIC 3DGS",
                "subtitle": "32,768 GPU Radix-Sorted Gaussians (Sculpture)",
                "position": [0.0, 1.15, 0.0],
            },
            {
                "id": "vitrine",
                "name": "REFRACTIVE VITRINE",
                "subtitle": "Chromatic Dispersion Glass (IOR 1.52)",
                "position": [-2.1, 1.15, 0.0],
            },
            {
                "id": "crystal_statue",
                "name": "CRYSTAL RIG STATUE",
                "subtitle": "Keyframe Blend + Morph Target Synthesis",
                "position": [2.2, 1.15, 0.0],
            },
        ],
    },
    {
        "dir": "bonsai_atrium",
        "id": "bonsai-atrium",
        "node": "BonsaiAtriumGallery",
        "name": "Bonsai Atrium",
        "difficulty": "Botanical 3DGS",
        "splat_preset": "bonsai",
        "splat_seed": 108,
        "require_night": False,
        "keyframe_preset": "clockwork",
        "sun_dir": "(-0.42, 0.72, -0.48)",
        "sky_color": "(0.84, 0.88, 0.78)",
        "ground_color": "(0.22, 0.28, 0.24)",
        "plinth_color": "(0.32, 0.34, 0.30)",
        "column_color": "(0.16, 0.62, 0.48)",
        "light_energy": 2.1,
        "light_seed": 119,
        "exhibits": [
            {
                "id": "star_relic",
                "name": "VERDANT BONSAI 3DGS",
                "subtitle": "32,768 Organic Canopy Gaussian Splats",
                "position": [0.0, 1.15, 0.0],
            },
            {
                "id": "vitrine",
                "name": "DEW PRISM CASE",
                "subtitle": "Shared-Depth Refractive Showcase (IOR 1.52)",
                "position": [-2.2, 1.15, 0.0],
            },
            {
                "id": "crystal_statue",
                "name": "HARMONIC PENDULUM",
                "subtitle": "Smooth Keyframe Interpolation Rig",
                "position": [2.2, 1.15, 0.0],
            },
        ],
    },
    {
        "dir": "celestial_ring_vault",
        "id": "celestial-ring-vault",
        "node": "CelestialRingVaultGallery",
        "name": "Celestial Ring Vault",
        "difficulty": "Twilight Vault",
        "splat_preset": "ring",
        "splat_seed": 256,
        "require_night": True,
        "keyframe_preset": "diorama",
        "sun_dir": "(0.28, 0.54, -0.62)",
        "sky_color": "(0.58, 0.64, 0.88)",
        "ground_color": "(0.16, 0.18, 0.28)",
        "plinth_color": "(0.20, 0.22, 0.30)",
        "column_color": "(0.86, 0.54, 0.18)",
        "light_energy": 2.8,
        "light_seed": 211,
        "exhibits": [
            {
                "id": "star_relic",
                "name": "CELESTIAL RING 3DGS",
                "subtitle": "32,768 Orbital Splat Ring Under Twilight Bloom",
                "position": [0.0, 1.15, 0.0],
            },
            {
                "id": "vitrine",
                "name": "ASTRAL LENS VITRINE",
                "subtitle": "High-Dispersion Glass Occluder + Radix Depth",
                "position": [-2.2, 1.15, 0.0],
            },
            {
                "id": "crystal_statue",
                "name": "STARLIGHT OBELISK",
                "subtitle": "Vault Keyframe Morph Monument",
                "position": [2.2, 1.15, 0.0],
            },
        ],
    },
]


def render_gallery_main_at(gallery: dict) -> str:
    return f"""node {gallery["node"]} {{
    msg {{
        Restart
    }}
    model {{
        var clock int = 0
    }}
    on {{
        .Restart -> {{
            .clock = 0
        }}
    }}
    view-3d {{
        cameraController3d cam {{
            mode: "orbit"
            target: (0.0, 1.2, 0.0)
            distance: 6.8
            yaw: 0.35
            pitch: -0.24
            look_sensitivity: 0.0025
        }}
        sky3d museum_skylight {{
            sun_direction: {gallery["sun_dir"]}
            turbidity: 2.5
            exposure: 0.68
        }}
        hemisphereLight hall_fill {{
            sky_color: {gallery["sky_color"]}
            ground_color: {gallery["ground_color"]}
            energy: 1.05
        }}
        directionalLight key {{
            direction: (0.5, 0.85, 0.4)
            color: (1.0, 0.96, 0.90)
            energy: 1.45
        }}
        clusteredLights3d gallery_lights {{
            count: 32
            radius: 4.5
            energy: {gallery["light_energy"]:.1f}
            spread_x: 6.0
            spread_y: 3.5
            spread_z: 6.0
            seed: {gallery["light_seed"]}
        }}
        primitive3d marble_plinth {{
            kind: "cylinder"
            width: 5.8
            height: 0.35
            depth: 4.6
            position: (0.0, -0.18, 0.0)
            color: {gallery["plinth_color"]}
            roughness: 0.45
        }}
        primitive3d occlusion_column {{
            kind: "box"
            width: 0.65
            height: 2.1
            depth: 0.38
            position: (0.0, 1.05, 1.25)
            color: {gallery["column_color"]}
            roughness: 0.55
        }}
        transmissionMaterial3d vitrine {{
            kind: "box"
            position: (-2.1, 1.15, 0.0)
            scale: [1.3, 1.8, 1.3]
            ior: 1.52
            transmission: 0.92
            thickness: 1.1
            roughness: 0.05
            dispersion: 0.5
            color: [0.92, 0.98, 1.0]
        }}
        keyframeRig3d crystal_statue {{
            preset: "{gallery["keyframe_preset"]}"
            position: (2.2, 0.4, 0.0)
            scale: 0.85
            duration: 2.0
            morph_weight: 0.35
            playing: true
        }}
        splat3d star_relic {{
            preset: "{gallery["splat_preset"]}"
            count: 32768
            position: (0.0, 0.0, 0.0)
            splat_scale: 1.15
            opacity_scale: 1.0
            sort_mode: "gpu_radix"
            depth_test: true
            seed: {gallery["splat_seed"]}
        }}
        primitive3d exhibit_beacon {{
            kind: "sphere"
            position: (0.0, 2.75, 0.0)
            radius: 0.16
            color: (0.98, 0.84, 0.28)
            emissive: (1.8, 1.35, 0.32)
            opacity: 0.88
            transparent: true
        }}
    }}
}}
"""


def museum_entry(gallery: dict) -> dict:
    return {
        "splat_id": "star_relic",
        "beacon_node": "exhibit_beacon",
        "splat_scale": 1.15,
        "opacity_scale": 1.0,
        "require_night": gallery["require_night"],
        "hall_radius": 5.8,
        "exhibits": gallery["exhibits"],
    }


def emit_assets() -> dict[str, str]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    hashes: dict[str, str] = {}
    sfx = {
        "exhibit-stamp.wav": (0.28, exhibit_stamp),
        "param-tick.wav": (0.10, param_tick),
        "tour-complete.wav": (0.85, tour_complete),
    }
    for fname, (dur, fn) in sfx.items():
        path = ASSETS_DIR / fname
        write_audio(path, dur, fn)
        hashes[fname] = sha256_file(path)

    license_md = [
        "# CC0 Procedural Assets for Splat Museum Hybrid (Milestone F5)\n",
        "\nAll `.wav` sound effects in this directory were procedurally generated",
        "by `tools/splat_museum_builder.py` and are dedicated to the public domain (CC0 1.0).\n\n",
        "| Asset | SHA-256 |\n|---|---|\n",
    ]
    for fname, digest in sorted(hashes.items()):
        license_md.append(f"| `{fname}` | `{digest}` |\n")
    (ASSETS_DIR / "LICENSE.md").write_text("".join(license_md), encoding="utf-8")
    return hashes


def emit_scenes_and_manifest() -> None:
    STAGES_DIR.mkdir(parents=True, exist_ok=True)
    for gallery in GALLERIES:
        sdir = STAGES_DIR / gallery["dir"]
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / "main.at").write_text(render_gallery_main_at(gallery), encoding="utf-8")

    manifest = {
        "project": "stages/star_rotunda",
        "profile": "wave3",
        "backend": "av",
        "size": "1280x720",
        "title": "Splat Museum Hybrid — Interactive 3DGS Pavilion",
        "game": "none",
        "hud": "museum",
        "audio": {
            "pickup": "assets/exhibit-stamp.wav",
            "slot": "assets/param-tick.wav",
            "reload": "assets/param-tick.wav",
            "victory": "assets/tour-complete.wav",
        },
        "museum": museum_entry(GALLERIES[0]),
        "stages": [
            {
                "id": gallery["id"],
                "name": gallery["name"],
                "difficulty": gallery["difficulty"],
                "project": f"stages/{gallery['dir']}",
                "museum": museum_entry(gallery),
            }
            for gallery in GALLERIES
        ],
    }
    (GAME_DIR / "game.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-scene", action="store_true")
    args = parser.parse_args()
    hashes = emit_assets()
    if args.emit_scene:
        emit_scenes_and_manifest()
    print(f"Generated {len(hashes)} CC0 SFX assets in {ASSETS_DIR}")
    if args.emit_scene:
        print(f"Emitted 3 Wave 3 3DGS galleries and {GAME_DIR / 'game.json'}")


if __name__ == "__main__":
    main()
