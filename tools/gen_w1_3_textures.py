#!/usr/bin/env python3
"""Generate deterministic CC0-1.0 offline procedural RGBA8 PNG textures for PLAN-035 (W1-3 Track A).

Python standard library only (struct + zlib + math + hashlib). Re-running is bit-identical.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "examples" / "threejs"
SIZE = 128


def encode_rgba_png(width: int, height: int, pixels: list[tuple[int, int, int, int]]) -> bytes:
    assert len(pixels) == width * height
    raw = bytearray()
    idx = 0
    for _ in range(height):
        raw.append(0)  # filter type 0 (None)
        for _ in range(width):
            r, g, b, a = pixels[idx]
            raw.extend((r & 0xFF, g & 0xFF, b & 0xFF, a & 0xFF))
            idx += 1

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def clamp_u8(v: float) -> int:
    return max(0, min(255, int(round(v))))


def write_tex(rel_path: str, pixels: list[tuple[int, int, int, int]]) -> str:
    path = ROOT / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    data = encode_rgba_png(SIZE, SIZE, pixels)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def gen_normalmap_set() -> dict[str, str]:
    albedo_px: list[tuple[int, int, int, int]] = []
    normal_px: list[tuple[int, int, int, int]] = []
    rough_px: list[tuple[int, int, int, int]] = []

    for y in range(SIZE):
        v = (y + 0.5) / SIZE
        for x in range(SIZE):
            u = (x + 0.5) / SIZE
            # Subtle architectural stone tile checker + warm grain
            tile = ((x // 32) ^ (y // 32)) & 1
            wave = 0.5 + 0.5 * math.sin(2.0 * math.pi * 2.0 * u)
            base = 175.0 + (26.0 if tile else -12.0) + 18.0 * wave
            albedo_px.append((
                clamp_u8(base * 1.04),
                clamp_u8(base * 0.92),
                clamp_u8(base * 0.78),
                255,
            ))

            # Strong fluted +X / -X tangent normal waves (2 full cycles across width)
            nx = 0.86 * math.sin(2.0 * math.pi * 2.0 * u)
            ny = 0.35 * math.sin(2.0 * math.pi * 2.0 * v)
            nz = math.sqrt(max(0.08, 1.0 - min(0.92, nx * nx + ny * ny)))
            normal_px.append((
                clamp_u8((nx * 0.5 + 0.5) * 255.0),
                clamp_u8((ny * 0.5 + 0.5) * 255.0),
                clamp_u8((nz * 0.5 + 0.5) * 255.0),
                255,
            ))

            # Polished ridges vs matte valleys
            rough_val = 0.24 + 0.56 * (0.5 - 0.5 * math.cos(2.0 * math.pi * 2.0 * u))
            ru8 = clamp_u8(rough_val * 255.0)
            rough_px.append((ru8, ru8, ru8, 255))

    return {
        "textures/albedo.png": write_tex("webgl_materials_normalmap/textures/albedo.png", albedo_px),
        "textures/normal.png": write_tex("webgl_materials_normalmap/textures/normal.png", normal_px),
        "textures/roughness.png": write_tex("webgl_materials_normalmap/textures/roughness.png", rough_px),
    }


def gen_blending_set() -> dict[str, str]:
    badge_px: list[tuple[int, int, int, int]] = []
    for y in range(SIZE):
        vy = (y + 0.5) / SIZE * 2.0 - 1.0
        for x in range(SIZE):
            ux = (x + 0.5) / SIZE * 2.0 - 1.0
            r = math.hypot(ux, vy)
            # Soft radial falloff with vibrant concentric emblem inside r < 0.78
            alpha_f = max(0.0, min(1.0, (0.94 - r) / 0.24))
            ring = 0.5 + 0.5 * math.cos(r * 14.0)
            cr = clamp_u8(150.0 + 90.0 * (1.0 - r * 0.6))
            cg = clamp_u8(165.0 + 75.0 * ring)
            cb = clamp_u8(180.0 + 70.0 * (1.0 - ring))
            badge_px.append((cr, cg, cb, clamp_u8(alpha_f * 235.0)))
    return {
        "textures/badge_alpha.png": write_tex("webgl_materials_blending/textures/badge_alpha.png", badge_px),
    }


def gen_bloom_emissive_set() -> dict[str, str]:
    albedo_px: list[tuple[int, int, int, int]] = []
    rough_px: list[tuple[int, int, int, int]] = []
    emissive_px: list[tuple[int, int, int, int]] = []

    for y in range(SIZE):
        v = (y + 0.5) / SIZE
        ny = v * 2.0 - 1.0
        for x in range(SIZE):
            u = (x + 0.5) / SIZE
            nx = u * 2.0 - 1.0
            dist = math.hypot(nx, ny)
            grid = (x % 32 < 2) or (y % 32 < 2)
            base = 46 if grid else 62
            albedo_px.append((base, base + 4, base + 10, 255))
            ru8 = 95 if grid else 165
            rough_px.append((ru8, ru8, ru8, 255))

            # Selective neon frame border + glowing ring + cross
            border = (u < 0.14 or u > 0.86 or v < 0.14 or v > 0.86)
            ring = abs(dist - 0.52) < 0.10
            core = dist < 0.18
            if border or ring:
                emissive_px.append((255, 195, 85, 255))
            elif core:
                emissive_px.append((95, 225, 255, 255))
            else:
                emissive_px.append((0, 0, 0, 255))

    return {
        "textures/albedo_panel.png": write_tex("webgpu_postprocessing_bloom_emissive/textures/albedo_panel.png", albedo_px),
        "textures/roughness_panel.png": write_tex("webgpu_postprocessing_bloom_emissive/textures/roughness_panel.png", rough_px),
        "textures/emissive_circuit.png": write_tex("webgpu_postprocessing_bloom_emissive/textures/emissive_circuit.png", emissive_px),
    }


def main() -> int:
    manifest = {
        "webgl_materials_normalmap": gen_normalmap_set(),
        "webgl_materials_blending": gen_blending_set(),
        "webgpu_postprocessing_bloom_emissive": gen_bloom_emissive_set(),
    }
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
