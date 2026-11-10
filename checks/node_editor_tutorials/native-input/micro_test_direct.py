#!/usr/bin/env python3
"""PLAN-026 direct-call discriminator: broker console flash (Focused(false))
clears the app's internal keyboard_target; direct driver calls must not.

M1 click circle (direct) -> ring
M2 F (direct, separate call) -> focus? (blob area jump ~6.08x at zoom 1.0)
M3 Home (direct) -> reset? (already focused state -> no visible change; then
   pan first for a measurable Home in a later step)
"""
import ctypes
import ctypes.wintypes as wt
import json
import pathlib
import subprocess
import time

B = pathlib.Path(r"D:/autostack/plan-artifacts/plan-026/ag-examples/g04-native-session-v3")
D = pathlib.Path(__file__).resolve().parent
SUB = "g04-2d"
SH = B / SUB / "shots"
DRV = str(D / "input_driver.py")


def drv(args, timeout=90):
    # DIRECT call: no explorer/cmd console in between.
    r = subprocess.run(["python", DRV, "--bundle", str(B)] + args,
                       capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0 or "aborting" in r.stdout:
        raise SystemExit(f"DRIVER FAILED {args}: {(r.stdout or '')[:300]}\n{r.stderr[:300]}")
    return r.stdout.strip()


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


def shot(tag, stage):
    dst = SH / f"direct-{stage}-{tag}.png"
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


st = json.load(open(B / "driver-state.json"))
HWND = st["hwnd"]
_pt = wt.POINT(0, 0)
_u.ClientToScreen(HWND, ctypes.byref(_pt))
CX, CY = _pt.x, _pt.y
print("CX,CY:", CX, CY, "fg:", _u.GetForegroundWindow() == HWND)

s0 = shot("before", "d0")
p0 = redblobs(s0)[0]
print("d0 circle:", p0, "yellow", yellow(s0))

drv(["click", "--stage", "d1", "--x", str(CX + int(p0[0])), "--y", str(CY + int(p0[1]))])
time.sleep(0.5)
s1 = shot("sel", "d1")
print("d1 click:", "yellow", yellow(s1), "circle", redblobs(s1)[0])

drv(["key", "--stage", "d2", "--code", "f", "--x", str(CX + int(p0[0])), "--y", str(CY + int(p0[1]))])
time.sleep(0.8)
s2 = shot("f", "d2")
b2 = redblobs(s2)[0] if redblobs(s2) else None
print("d2 F:", b2, "ratio", round(b2[2] / p0[2], 2) if b2 else None, "yellow", yellow(s2))

# if F focused (zoom 6.08), the circle fills the view; Home should reset to
# the pristine view. Send Home with the mouse at the viewport center.
drv(["key", "--stage", "d3", "--code", "home", "--x", str(CX + 900), "--y", str(CY + 450)])
time.sleep(0.8)
s3 = shot("home", "d3")
b3 = redblobs(s3)[0] if redblobs(s3) else None
print("d3 Home:", b3, "~pristine", p0, "yellow", yellow(s3))
