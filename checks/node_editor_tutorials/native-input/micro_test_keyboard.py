#!/usr/bin/env python3
"""PLAN-026 keyboard-routing discriminator micro-test (H1 vs H2).

H1: scan-code Home/F injection is unreliable in winit (VK injection fixes it).
H2: the engine re-targets the keyboard to the surface under the mouse on a
    plain hover MOVE (moving the mouse before the key kills the target).

The driver's `key` command always moves the mouse first (to --x/--y or the
window center), so the discriminator is WHERE the mouse is during the key:

  M1 click circle -> selection box appears?
  M2 Home with mouse ON the circle -> reset?   (H2: yes if target=circle)
  M3 click circle again
  M4 Home with mouse on EMPTY canvas          -> reset? (H2: no if hover kills)
  M5 click circle again
  M6 F with mouse ON the circle -> focus?     (scan-F proven to work over circle)
  M7 click circle (focused view)
  M8 F with mouse on EMPTY canvas -> focus?   (H2: no if hover kills)

Results:
  M2 reset + M4 no-reset            -> H2 confirmed (hover re-target)
  M2 no-reset + M4 no-reset         -> H1 (scan Home broken; VK needed)
  M6 focus + M8 no-focus            -> H2 confirmed for F
  M6 focus + M8 focus               -> hover irrelevant for F
"""
import ctypes
import ctypes.wintypes as wt
import json
import pathlib
import subprocess
import sys
import time

import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument("--bundle", required=True)
_ap.add_argument("--sub", default="g04-2d")
_ap.add_argument("--runner", required=True)
_ap.add_argument("--scene", required=True)
_args = _ap.parse_args()

D = pathlib.Path(__file__).resolve().parent
B = pathlib.Path(_args.bundle)
SUB = _args.sub
SH = B / SUB / "shots"


def run(args, timeout=90):
    r = subprocess.run(["python", str(D / "session_broker.py"), "--bundle", str(B)] + args,
                       capture_output=True, text=True, timeout=timeout)
    out = (r.stdout or "").strip()
    if r.returncode != 0 or "BROKER TIMEOUT" in out or "aborting" in out:
        raise SystemExit(f"DRIVER FAILED {args}: {out}\n{r.stderr}")
    return out


import numpy as np
from PIL import Image as _PIL

_u = ctypes.windll.user32
_g = ctypes.windll.gdi32
_u.SetProcessDPIAware()


def print_window(hwnd, path):
    r = wt.RECT()
    _u.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    hdc = _u.GetWindowDC(hwnd)
    mem = _g.CreateCompatibleDC(hdc)
    bmp = _g.CreateCompatibleBitmap(hdc, w, h)
    _g.SelectObject(mem, bmp)
    _u.PrintWindow(hwnd, mem, 2)
    class BI(ctypes.Structure):
        _fields_ = [(n, t) for n, t in [
            ("biSize", ctypes.c_uint), ("biWidth", ctypes.c_int),
            ("biHeight", ctypes.c_int), ("biPlanes", ctypes.c_ushort),
            ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_uint),
            ("biSizeImage", ctypes.c_uint), ("biXPels", ctypes.c_int),
            ("biYPels", ctypes.c_int), ("biClrUsed", ctypes.c_uint),
            ("biClrImportant", ctypes.c_uint)]]
    bi = BI(ctypes.sizeof(BI), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    _g.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
    _PIL.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB").save(path)
    _g.DeleteObject(bmp)
    _g.DeleteDC(mem)
    _u.ReleaseDC(hwnd, hdc)
    return (r.left, r.top, r.right, r.bottom)


def shot(tag, stage):
    dst = SH / f"mt-{stage}-{tag}.png"
    print_window(HWND, dst)
    return dst


def redblobs(path, crop=(13, 58, 1613, 858)):
    a = np.array(_PIL.open(path).convert("RGB").crop(crop)).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mask = (r > 200) & (g > 110) & (g < 190) & (b > 90) & (b < 170)
    cols = np.nonzero(mask.any(axis=0))[0]
    if not len(cols):
        return []
    groups = []
    start = prev = cols[0]
    for c in cols[1:]:
        if c - prev > 12:
            groups.append((start, prev))
            start = c
        prev = c
    groups.append((start, prev))
    out = []
    for (l, rr) in groups:
        sub = mask[:, l:rr + 1]
        ys, xs = np.nonzero(sub)
        out.append((round(float(xs.mean()) + l, 1), round(float(ys.mean()), 1), int(sub.sum())))
    return out


def yellow(path):
    a = np.array(_PIL.open(path).convert("RGB")).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return int(((r > 200) & (g > 170) & (g < 230) & (b < 110)).sum())


def circle_pos(path):
    bl = redblobs(path)
    return bl[0] if bl else None


run(["launch", "--runner", _args.runner, "--scene", _args.scene, "--sub", SUB, "--frames", "2000000"])
time.sleep(5.0)
st = json.load(open(B / "driver-state.json"))
HWND = st["hwnd"]
_pt = wt.POINT(0, 0)
_u.ClientToScreen(HWND, ctypes.byref(_pt))
CX, CY = _pt.x, _pt.y
print("client origin:", CX, CY, "rect:", st["rect"])

EMPTY = (CX + 400, CY + 200)  # empty canvas point (matrix p10/p12 pattern)

m0 = shot("before", "m0")
p0 = circle_pos(m0)
print("M0 before: circle", p0, "yellow", yellow(m0))

# M1: click the circle (corrected coords) -> selection
run(["click", "--stage", "m1", "--x", str(CX + int(p0[0])), "--y", str(CY + int(p0[1]))])
time.sleep(0.5)
m1 = shot("sel", "m1")
print("M1 click circle: yellow", yellow(m1), "circle", circle_pos(m1))

# M2: Home with mouse ON the circle
run(["key", "--stage", "m2", "--code", "home", "--x", str(CX + int(p0[0])), "--y", str(CY + int(p0[1]))])
time.sleep(0.6)
m2 = shot("home-oncircle", "m2")
print("M2 Home(mouse-on-circle):", circle_pos(m2), "yellow", yellow(m2))

# M3: click circle again (position may have changed if M2 reset)
p3 = circle_pos(m2)
run(["click", "--stage", "m3", "--x", str(CX + int(p3[0])), "--y", str(CY + int(p3[1]))])
time.sleep(0.5)
m3 = shot("sel", "m3")
print("M3 click circle: yellow", yellow(m3))

# M4: Home with mouse on EMPTY canvas
run(["key", "--stage", "m4", "--code", "home", "--x", str(EMPTY[0]), "--y", str(EMPTY[1])])
time.sleep(0.6)
m4 = shot("home-empty", "m4")
print("M4 Home(mouse-empty):", circle_pos(m4), "yellow", yellow(m4))

# M5: click circle again
p5 = circle_pos(m4)
run(["click", "--stage", "m5", "--x", str(CX + int(p5[0])), "--y", str(CY + int(p5[1]))])
time.sleep(0.5)
m5 = shot("sel", "m5")
print("M5 click circle: yellow", yellow(m5))

# M6: F with mouse ON the circle
run(["key", "--stage", "m6", "--code", "f", "--x", str(CX + int(p5[0])), "--y", str(CY + int(p5[1]))])
time.sleep(0.8)
m6 = shot("f-oncircle", "m6")
print("M6 F(mouse-on-circle):", circle_pos(m6), "yellow", yellow(m6))

# M7: click circle at focused view (circle fills center at zoom 6.08 if M6 worked)
p7 = circle_pos(m6)
run(["click", "--stage", "m7", "--x", str(CX + int(p7[0])), "--y", str(CY + int(p7[1]))])
time.sleep(0.5)
m7 = shot("sel", "m7")
print("M7 click circle: yellow", yellow(m7))

# M8: F with mouse on EMPTY canvas
run(["key", "--stage", "m8", "--code", "f", "--x", str(EMPTY[0]), "--y", str(EMPTY[1])])
time.sleep(0.8)
m8 = shot("f-empty", "m8")
print("M8 F(mouse-empty):", circle_pos(m8), "yellow", yellow(m8))

run(["close"])
print("closed; evidence-record written at close")
