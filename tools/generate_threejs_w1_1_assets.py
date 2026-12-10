#!/usr/bin/env python3
"""Deterministic offline CC0 UV calibration asset generator for PLAN-033 (W1-1).

Generates byte-exact RGBA PNG calibration textures and SHA-256 manifests using
Python standard library only (zero timestamps, zero external network assets).
"""
from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

WT_ROOT = Path(__file__).resolve().parents[1]
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
LICENSE_TEXT = (
    "CC0 1.0 Universal (Public Domain Dedication)\n\n"
    "These calibration textures are procedurally generated offline by\n"
    "tools/generate_threejs_w1_1_assets.py inside the age-examples repository.\n"
    "No external Three.js repository binary textures (crate.gif / uv_grid_opengl.jpg)\n"
    "are redistributed or fetched from the network.\n"
)


def encode_rgba_png(width: int, height: int, rgba_rows: list[bytes]) -> bytes:
    """Encode deterministic 8-bit RGBA PNG bytes from raw scanline pixel rows."""
    if len(rgba_rows) != height:
        raise ValueError(f"expected {height} rows, got {len(rgba_rows)}")
    raw = bytearray()
    for row in rgba_rows:
        if len(row) != width * 4:
            raise ValueError(f"expected row len {width * 4}, got {len(row)}")
        raw.append(0)  # filter type 0 (None)
        raw.extend(row)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    return PNG_SIGNATURE + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def render_quadrants_png(size: int = 256) -> bytes:
    """Generate 256x256 4-quadrant UV calibration pattern with orientation arrows."""
    half = size // 2
    rows: list[bytes] = []
    for y in range(size):
        row = bytearray()
        for x in range(size):
            # Crisp white outer border & center crosshairs
            if x < 4 or x >= size - 4 or y < 4 or y >= size - 4 or abs(x - half) < 2 or abs(y - half) < 2:
                r, g, b, a = 245, 245, 248, 255
            else:
                qx = x >= half
                qy = y >= half
                if not qx and not qy:
                    r, g, b = 230, 72, 48    # Top-left: red-orange
                elif qx and not qy:
                    r, g, b = 48, 196, 104   # Top-right: emerald
                elif not qx and qy:
                    r, g, b = 56, 128, 232   # Bottom-left: cobalt
                else:
                    r, g, b = 236, 196, 52   # Bottom-right: amber

                # Upward arrow in top-left quadrant (points toward V=0 / top)
                lx = x % half
                ly = y % half
                if not qx and not qy:
                    if (abs(lx - 64) <= 4 and 40 <= ly <= 96) or (20 <= ly < 48 and abs(lx - 64) <= (ly - 20) // 2 + 2):
                        r, g, b = 252, 252, 252
                # Rightward arrow in top-right quadrant (points toward U=1 / right)
                elif qx and not qy:
                    if (abs(ly - 64) <= 4 and 32 <= lx <= 88) or (84 <= lx < 112 and abs(ly - 64) <= (112 - lx) // 2 + 2):
                        r, g, b = 252, 252, 252
                a = 255
            row.extend((r, g, b, a))
        rows.append(bytes(row))
    return encode_rgba_png(size, size, rows)


def render_uv_grid_png(size: int = 256) -> bytes:
    """Generate 256x256 8x8 UV calibration checkerboard with UV gradient accent."""
    cell = size // 8
    rows: list[bytes] = []
    for y in range(size):
        row = bytearray()
        for x in range(size):
            cx = x // cell
            cy = y // cell
            lx = x % cell
            ly = y % cell
            if x < 3 or x >= size - 3 or y < 3 or y >= size - 3:
                r, g, b = 240, 240, 245
            elif lx == 0 or ly == 0:
                r, g, b = 28, 32, 42
            else:
                u = x / (size - 1)
                v = y / (size - 1)
                even = (cx + cy) % 2 == 0
                base = 215 if even else 72
                r = int(round(base * (0.45 + 0.55 * u)))
                g = int(round(base * (0.45 + 0.55 * (1.0 - v))))
                b = int(round(base * (0.45 + 0.55 * (1.0 - u * 0.5))))
            row.extend((max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), 255))
        rows.append(bytes(row))
    return encode_rgba_png(size, size, rows)


def write_asset_bundle(example_dir: Path, filename: str, png_bytes: bytes, description: str) -> dict:
    assets_dir = example_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    png_path = assets_dir / filename
    png_path.write_bytes(png_bytes)
    sha = hashlib.sha256(png_bytes).hexdigest()

    license_path = assets_dir / "LICENSE.txt"
    license_path.write_text(LICENSE_TEXT, encoding="utf-8", newline="\n")
    license_sha = hashlib.sha256(license_path.read_bytes()).hexdigest()

    manifest = {
        "schema": "ag-examples.assets-manifest/1",
        "license": "CC0-1.0",
        "generator": "tools/generate_threejs_w1_1_assets.py",
        "files": {
            filename: {
                "sha256": sha,
                "bytes": len(png_bytes),
                "width": 256,
                "height": 256,
                "format": "RGBA8",
                "license": "CC0-1.0",
                "description": description,
            },
            "LICENSE.txt": {
                "sha256": license_sha,
                "bytes": len(license_path.read_bytes()),
                "license": "CC0-1.0",
                "description": "Offline procedural asset license declaration",
            },
        },
    }
    manifest_path = assets_dir / "assets.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main() -> int:
    m_cube = write_asset_bundle(
        WT_ROOT / "examples" / "threejs" / "webgl_geometry_cube",
        "uv_calibration_quadrants.png",
        render_quadrants_png(256),
        "256x256 4-quadrant UV calibration texture for webgl_geometry_cube",
    )
    m_geoms = write_asset_bundle(
        WT_ROOT / "examples" / "threejs" / "webgl_geometries",
        "uv_grid_calibration.png",
        render_uv_grid_png(256),
        "256x256 8x8 UV grid calibration texture for webgl_geometries",
    )
    print(json.dumps({"cube": m_cube, "geometries": m_geoms}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
