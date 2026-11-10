#!/usr/bin/env python3
"""capture_session_shots — PLAN-026 T-04/T-05 session capture aid.

Watches for the mixed-regions manual window and captures its client image
via PrintWindow (ToDesk-safe per AG027 F-04) into <out>/, deduplicating
identical frames and logging an index for later N1..N6 shot mapping:

    python checks/m1-native/capture_session_shots.py --out <session-dir>/shots

Stops when the window closes. Read-only over the target window; records no
input and writes no conclusions.
"""

from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import pathlib
import time

SUBSTRING = "mixed-regions"
PW_RENDERFULLCONTENT = 0x2
SRCCOPY = 0x00CC0020
BI_RGB = 0


def find_window(substring: str) -> int:
    hits: list[int] = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, _l):
        buf = ctypes.create_unicode_buffer(256)
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, 256)
        if substring in buf.value and ctypes.windll.user32.IsWindowVisible(hwnd):
            hits.append(hwnd)
        return True

    ctypes.windll.user32.EnumWindows(cb, 0)
    return hits[0] if hits else 0


def capture(hwnd: int) -> bytes | None:
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    if user32.IsIconic(hwnd):
        return None
    rc = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rc)):
        return None
    w, h = rc.right - rc.left, rc.bottom - rc.top
    if w <= 0 or h <= 0:
        return None
    hdc = user32.GetWindowDC(hwnd)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    old = gdi32.SelectObject(mem, bmp)
    ok = user32.PrintWindow(hwnd, mem, PW_RENDERFULLCONTENT)

    class BMPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                    ("biPlanes", wt.WORD), ("biBitCount", wt.WORD),
                    ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                    ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                    ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]

    class BMPFILEHEADER(ctypes.Structure):
        _pack_ = 1
        _fields_ = [("bfType", wt.WORD), ("bfSize", wt.DWORD), ("bfReserved1", wt.WORD),
                    ("bfReserved2", wt.WORD), ("bfOffBits", wt.DWORD)]

    info = BMPINFOHEADER(ctypes.sizeof(BMPINFOHEADER), w, -h, 1, 32, BI_RGB, 0, 0, 0, 0, 0)
    row = w * 4
    pixel_bytes = row * h
    buf = ctypes.create_string_buffer(pixel_bytes)
    gdi32.SelectObject(mem, old)  # GetDIBits requires the bitmap not selected
    lines = gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(info), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(hwnd, hdc)
    if not ok or lines != h:
        return None
    file_header = BMPFILEHEADER(0x4D42, 14 + 40 + pixel_bytes, 0, 0, 14 + 40)
    data = bytes(file_header) + bytes(info) + buf.raw
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--interval", type=float, default=2.0)
    ap.add_argument("--max-wait", type=float, default=3600.0,
                    help="seconds to wait for the window to first appear")
    ap.add_argument("--title-substring", default=SUBSTRING)
    args = ap.parse_args()
    substring = args.title_substring
    args.out.mkdir(parents=True, exist_ok=True)
    index_path = args.out / "capture-index.jsonl"
    seen: set[str] = set()
    seq = 0
    hwnd = 0
    first_seen_deadline = time.time() + args.max_wait
    print(f"capture_session_shots: watching for {substring!r} window -> {args.out}")
    while True:
        hwnd = hwnd if (hwnd and ctypes.windll.user32.IsWindow(hwnd)) else find_window(substring)
        if not hwnd:
            if seq and not find_window(substring):
                break  # had captures; window now gone -> session ended
            if not seq and time.time() > first_seen_deadline:
                print("capture_session_shots: window never appeared; exit 2")
                return 2
            time.sleep(1.0)
            continue
        data = capture(hwnd)
        if data:
            digest = hashlib.sha256(data).hexdigest()
            if digest not in seen:
                seen.add(digest)
                seq += 1
                name = f"auto-{seq:03d}-{digest[:8]}.bmp"
                (args.out / name).write_bytes(data)
                with index_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"ts": time.time(), "shot": name,
                                         "sha256": digest}) + "\n")
        time.sleep(args.interval)
    print(f"capture_session_shots: window closed; {seq} distinct frames -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
