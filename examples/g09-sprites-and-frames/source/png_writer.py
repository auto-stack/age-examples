"""Small deterministic RGBA8 PNG writer used by the G09 source recipes."""

from __future__ import annotations

import struct
import zlib
from pathlib import Path


Color = tuple[int, int, int, int]


def canvas(width: int, height: int) -> bytearray:
    return bytearray(width * height * 4)


def pixel(buf: bytearray, width: int, height: int, x: int, y: int, color: Color) -> None:
    if 0 <= x < width and 0 <= y < height:
        at = (y * width + x) * 4
        buf[at : at + 4] = bytes(color)


def rect(
    buf: bytearray,
    width: int,
    height: int,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color: Color,
) -> None:
    for y in range(max(0, y0), min(height, y1)):
        start = (y * width + max(0, x0)) * 4
        end = (y * width + min(width, x1)) * 4
        if start < end:
            buf[start:end] = bytes(color) * ((end - start) // 4)


def polygon(
    buf: bytearray,
    width: int,
    height: int,
    points: list[tuple[int, int]],
    color: Color,
) -> None:
    """Fill an integer-pixel polygon using its pixel-center point test."""
    min_x = max(0, min(x for x, _ in points))
    max_x = min(width, max(x for x, _ in points) + 1)
    min_y = max(0, min(y for _, y in points))
    max_y = min(height, max(y for _, y in points) + 1)
    for y in range(min_y, max_y):
        py = y + 0.5
        for x in range(min_x, max_x):
            px = x + 0.5
            inside = False
            previous = points[-1]
            for current in points:
                x1, y1 = previous
                x2, y2 = current
                if (y1 > py) != (y2 > py):
                    cross = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
                    if px < cross:
                        inside = not inside
                previous = current
            if inside:
                pixel(buf, width, height, x, y, color)


def chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_png(path: Path, width: int, height: int, rgba: bytearray) -> None:
    if len(rgba) != width * height * 4:
        raise ValueError("buffer size does not match RGBA dimensions")
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = b"".join(b"\0" + rgba[y * width * 4 : (y + 1) * width * 4] for y in range(height))
    data = bytearray(b"\x89PNG\r\n\x1a\n")
    data.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
    data.extend(chunk(b"IDAT", zlib.compress(rows, 9)))
    data.extend(chunk(b"IEND", b""))
    path.write_bytes(data)
