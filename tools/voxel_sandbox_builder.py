#!/usr/bin/env python3
"""Procedural CC0 SFX & 3-island Wave 3 voxel builder for Voxel Sunlit Sandbox (Milestone F4)."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "voxel_sunlit_sandbox"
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


def mine_stone(t: float, index: int) -> float:
    noise = (((index * 71 ^ index * index * 113) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 950.0)) * math.exp(-t * 28.0)
    crisp = math.sin(math.tau * (420.0 * t - 680.0 * t * t))
    return env * (0.58 * crisp + 0.36 * noise * math.exp(-t * 36.0))


def place_block(t: float, index: int) -> float:
    noise = (((index * 53 ^ index * 37) % 251) - 125) / 125.0
    env = (1.0 - math.exp(-t * 820.0)) * math.exp(-t * 24.0)
    wood = math.sin(math.tau * (310.0 * t + 240.0 * t * t))
    return env * (0.64 * wood + 0.22 * noise)


def lantern_chime(t: float, _index: int) -> float:
    env = (1.0 - math.exp(-t * 340.0)) * math.exp(-t * 8.0)
    return env * (
        0.48 * math.sin(math.tau * 783.99 * t)
        + 0.30 * math.sin(math.tau * 1174.66 * t)
        + 0.18 * math.sin(math.tau * 1567.98 * t)
    )


def switch_slot(t: float, _index: int) -> float:
    env = (1.0 - math.exp(-t * 900.0)) * math.exp(-t * 42.0)
    return env * 0.55 * math.sin(math.tau * 980.0 * t)


def victory_chime(t: float, _index: int) -> float:
    if t < 0.12:
        freq, local_t = 523.25, t
    elif t < 0.24:
        freq, local_t = 659.25, t - 0.12
    elif t < 0.38:
        freq, local_t = 783.99, t - 0.24
    else:
        freq, local_t = 1046.50, t - 0.38
    env = (1.0 - math.exp(-local_t * 260.0)) * math.exp(-local_t * 4.4)
    return env * (0.54 * math.sin(math.tau * freq * t) + 0.24 * math.sin(math.tau * freq * 1.5 * t))


ISLANDS = [
    {
        "dir": "sunlit_isle",
        "id": "sunlit-isle",
        "node": "SunlitIsle",
        "name": "Sunlit Isle",
        "difficulty": "Creative",
        "preset": "hills",
        "seed": 404,
        "quest_mine": 6,
        "quest_place": 8,
        "quest_lanterns": 2,
        "require_night": False,
        "focus_start": [0.0, 2.2, 0.0],
        "sun_dir": "(0.42, 0.72, -0.48)",
        "fog_color": "(0.68, 0.80, 0.94)",
        "sky_color": "(0.76, 0.86, 1.00)",
        "ground_color": "(0.24, 0.22, 0.18)",
        "sun_color": "(1.00, 0.95, 0.86)",
        "lantern_count": 64,
        "lantern_energy": 2.2,
        "lantern_seed": 19,
        "water_color": "[0.16, 0.62, 0.88, 0.85]",
    },
    {
        "dir": "archway_canyon",
        "id": "archway-canyon",
        "node": "ArchwayCanyon",
        "name": "Archway Canyon",
        "difficulty": "Builder",
        "preset": "arch",
        "seed": 512,
        "quest_mine": 8,
        "quest_place": 10,
        "quest_lanterns": 3,
        "require_night": False,
        "focus_start": [0.0, 2.5, 0.0],
        "sun_dir": "(-0.46, 0.64, -0.44)",
        "fog_color": "(0.84, 0.76, 0.64)",
        "sky_color": "(0.88, 0.78, 0.62)",
        "ground_color": "(0.28, 0.20, 0.16)",
        "sun_color": "(1.00, 0.88, 0.72)",
        "lantern_count": 96,
        "lantern_energy": 2.6,
        "lantern_seed": 29,
        "water_color": "[0.20, 0.56, 0.82, 0.85]",
    },
    {
        "dir": "lantern_citadel",
        "id": "lantern-citadel",
        "node": "LanternCitadel",
        "name": "Lantern Citadel",
        "difficulty": "Twilight",
        "preset": "flat",
        "seed": 620,
        "quest_mine": 10,
        "quest_place": 12,
        "quest_lanterns": 4,
        "require_night": True,
        "focus_start": [0.0, 2.0, 0.0],
        "sun_dir": "(0.32, 0.56, -0.58)",
        "fog_color": "(0.52, 0.58, 0.76)",
        "sky_color": "(0.60, 0.68, 0.90)",
        "ground_color": "(0.16, 0.18, 0.26)",
        "sun_color": "(0.94, 0.88, 1.00)",
        "lantern_count": 128,
        "lantern_energy": 3.4,
        "lantern_seed": 37,
        "water_color": "[0.14, 0.46, 0.82, 0.88]",
    },
]


def render_island_main_at(island: dict) -> str:
    fx, fy, fz = island["focus_start"]
    return f"""node {island["node"]} {{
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
            target: ({fx:.2f}, {fy:.2f}, {fz:.2f})
            distance: 13.5
            yaw: 0.55
            pitch: -0.45
            look_sensitivity: 0.0025
        }}
        sky3d sunlit {{
            sun_direction: {island["sun_dir"]}
            turbidity: 3.0
            exposure: 0.68
        }}
        fog3d horizon {{
            mode: "exp2"
            color: {island["fog_color"]}
            density: 0.011
        }}
        hemisphereLight sky_fill {{
            sky_color: {island["sky_color"]}
            ground_color: {island["ground_color"]}
            energy: 1.0
        }}
        directionalLight sun {{
            direction: (0.45, 0.85, 0.35)
            color: {island["sun_color"]}
            energy: 1.5
        }}
        voxelChunk3d voxel_island {{
            dim_x: 16
            dim_y: 12
            dim_z: 16
            voxel_size: 0.55
            position: (-4.4, 0.0, -4.4)
            preset: "{island["preset"]}"
            greedy: true
            ao_strength: 0.6
            seed: {island["seed"]}
            pickable: true
        }}
        clusteredLights3d lanterns {{
            count: {island["lantern_count"]}
            radius: 5.5
            energy: {island["lantern_energy"]:.1f}
            spread_x: 9.0
            spread_y: 4.5
            spread_z: 9.0
            orbit_speed: 0.8
            seed: {island["lantern_seed"]}
        }}
        customMaterial3d moat_water {{
            kind: "plane"
            position: (0.0, 1.35, 0.0)
            scale: [18.0, 1.0, 18.0]
            preset: "water"
            color: {island["water_color"]}
            u0: [0.55, 0.90, 1.0, 1.0]
            transparent: true
        }}
        postfx3d hdr_bloom {{
            tonemapping: "aces"
            exposure: 1.05
            bloom_enabled: true
            bloom_threshold: 0.85
            bloom_strength: 0.36
            bloom_radius: 0.6
        }}
        primitive3d cursor_box {{
            kind: "box"
            position: (0.0, -40.0, 0.0)
            width: 0.58
            height: 0.58
            depth: 0.58
            color: (0.35, 0.98, 0.86)
            emissive: (0.45, 1.75, 1.45)
            opacity: 0.38
            transparent: true
        }}
    }}
}}
"""


def voxel_entry(island: dict) -> dict:
    return {
        "chunk_id": "voxel_island",
        "cursor_node": "cursor_box",
        "quest_mine": island["quest_mine"],
        "quest_place": island["quest_place"],
        "quest_lanterns": island["quest_lanterns"],
        "require_night": island["require_night"],
        "focus_start": island["focus_start"],
        "island_radius": 7.5,
    }


def emit_assets() -> dict[str, str]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    hashes: dict[str, str] = {}
    sfx = {
        "mine-stone.wav": (0.18, mine_stone),
        "place-block.wav": (0.16, place_block),
        "lantern-chime.wav": (0.42, lantern_chime),
        "switch-slot.wav": (0.10, switch_slot),
        "victory-chime.wav": (0.82, victory_chime),
    }
    for fname, (dur, fn) in sfx.items():
        path = ASSETS_DIR / fname
        write_audio(path, dur, fn)
        hashes[fname] = sha256_file(path)

    license_md = [
        "# CC0 Procedural Assets for Voxel Sunlit Sandbox (Milestone F4)\n",
        "\nAll `.wav` sound effects in this directory were procedurally generated",
        "by `tools/voxel_sandbox_builder.py` and are dedicated to the public domain (CC0 1.0).\n\n",
        "| Asset | SHA-256 |\n|---|---|\n",
    ]
    for fname, digest in sorted(hashes.items()):
        license_md.append(f"| `{fname}` | `{digest}` |\n")
    (ASSETS_DIR / "LICENSE.md").write_text("".join(license_md), encoding="utf-8")
    return hashes


def emit_scenes_and_manifest() -> None:
    STAGES_DIR.mkdir(parents=True, exist_ok=True)
    for island in ISLANDS:
        sdir = STAGES_DIR / island["dir"]
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / "main.at").write_text(render_island_main_at(island), encoding="utf-8")

    manifest = {
        "project": "stages/sunlit_isle",
        "profile": "wave3",
        "backend": "av",
        "size": "1280x720",
        "title": "Voxel Sunlit Sandbox — Greedy Meshing & Lantern Builder",
        "game": "none",
        "hud": "voxel",
        "audio": {
            "mine": "assets/mine-stone.wav",
            "hit": "assets/mine-stone.wav",
            "place": "assets/place-block.wav",
            "pickup": "assets/lantern-chime.wav",
            "slot": "assets/switch-slot.wav",
            "reload": "assets/switch-slot.wav",
            "victory": "assets/victory-chime.wav",
        },
        "voxel": voxel_entry(ISLANDS[0]),
        "stages": [
            {
                "id": island["id"],
                "name": island["name"],
                "difficulty": island["difficulty"],
                "project": f"stages/{island['dir']}",
                "voxel": voxel_entry(island),
            }
            for island in ISLANDS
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
        print(f"Emitted 3 Wave 3 voxel islands and {GAME_DIR / 'game.json'}")


if __name__ == "__main__":
    main()
