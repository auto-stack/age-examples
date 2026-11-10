#!/usr/bin/env python3
"""PLAN-026 micro-test 2: VK-injected F/Home vs selection (H1 resolution).

M1 click circle -> selection ring
M2 F via VK, mouse on circle      -> focus? (blob area jump ~6.08x)
M3 middle-drag pan                -> circle moved (so Home-reset is measurable)
M4 F via VK, mouse on EMPTY       -> focus? (hover-relevance probe, target=two)
M5 Home via VK, mouse on circle   -> reset to pristine?
Close; read report.json view2d center/zoom as app-side ground truth.
"""
import ctypes
import ctypes.wintypes as wt
import json
import pathlib
import subprocess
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


def shot(tag, stage):
    dst = SH / f"mt2-{stage}-{tag}.png"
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

EMPTY = (CX + 400, CY + 200)

s0 = shot("before", "m0")
p0 = circle_pos(s0)
print("M0 before:", p0, "yellow", yellow(s0))

run(["click", "--stage", "m1", "--x", str(CX + int(p0[0])), "--y", str(CY + int(p0[1]))])
time.sleep(0.5)
s1 = shot("sel", "m1")
print("M1 click:", "yellow", yellow(s1))

run(["key", "--stage", "m2", "--code", "f", "--x", str(CX + int(p0[0])), "--y", str(CY + int(p0[1]))])
time.sleep(0.8)
s2 = shot("f-vk-oncircle", "m2")
b2 = circle_pos(s2)
print("M2 F(VK,on-circle):", b2, "ratio", round(b2[2] / p0[2], 2) if b2 else None, "yellow", yellow(s2))

run(["drag", "--stage", "m3", "--button", "m", "--x1", str(CX + 600), "--y1", str(CY + 380),
     "--x2", str(CX + 680), "--y2", str(CY + 420), "--steps", "8"])
time.sleep(0.6)
s3 = shot("panned", "m3")
b3 = circle_pos(s3)
print("M3 pan:", b3, "yellow", yellow(s3))

run(["key", "--stage", "m4", "--code", "f", "--x", str(EMPTY[0]), "--y", str(EMPTY[1])])
time.sleep(0.8)
s4 = shot("f-vk-empty", "m4")
b4 = circle_pos(s4)
print("M4 F(VK,empty):", b4, "ratio", round(b4[2] / b3[2], 2) if b4 and b3 else None, "yellow", yellow(s4))

p5 = circle_pos(s4)
run(["key", "--stage", "m5", "--code", "home", "--x", str(CX + int(p5[0])), "--y", str(CY + int(p5[1]))])
time.sleep(0.6)
s5 = shot("home-vk", "m5")
b5 = circle_pos(s5)
print("M5 Home(VK):", b5, "~pristine", p0, "yellow", yellow(s5))

run(["close"])
print("closed")
