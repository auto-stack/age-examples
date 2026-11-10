#!/usr/bin/env python3
"""Reproduce the e1+e2 save flow with screenshots between steps."""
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
RUNNER = "D:/autostack/.wt/ag-026/auto-ui/experimental/autographics-auto-driver/target/debug/autographics-authoring.exe"
SCENE = str(B / SUB / "baseline-scene.agscene")
COPY1 = B / SUB / "saves" / "session-copy1.agscene"
COPY2 = B / SUB / "saves" / "session-copy2.agscene"


def drv(args, timeout=90):
    r = subprocess.run(["python", DRV, "--bundle", str(B)] + args,
                       capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0 or "aborting" in r.stdout:
        raise SystemExit(f"DRIVER FAILED {args}: {(r.stdout or '')[:200]}\n{r.stderr[:200]}")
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


def shot(tag):
    dst = SH / f"repro2-{tag}.png"
    print_window(HWND, dst)
    return dst


def refresh():
    global CX, CY, SCALE, HWND
    st = json.load(open(B / "driver-state.json"))
    HWND = st["hwnd"]
    _pt = wt.POINT(0, 0)
    _u.ClientToScreen(HWND, ctypes.byref(_pt))
    CX, CY = _pt.x, _pt.y
    cr = wt.RECT()
    _u.GetClientRect(HWND, ctypes.byref(cr))
    SCALE = round(cr.right / 1200.0, 2)


def L(x, y):
    return (round(x * SCALE), round(y * SCALE))


def set_path_and_click(label, path_text, tag):
    fx, fy = L(825, 85)
    for _ in range(4):
        drv(["click", "--stage", tag, "--x", str(CX + fx), "--y", str(CY + fy)])
        time.sleep(0.25)
        drv(["key", "--stage", tag, "--code", "delete", "--count", "100",
             "--x", str(CX + fx), "--y", str(CY + fy)])
        time.sleep(0.15)
    shot(f"{tag}-after-clear")
    drv(["key", "--stage", tag, "--code", "", "--x", str(CX + fx),
         "--y", str(CY + fy), "--text", path_text])
    time.sleep(0.3)
    shot(f"{tag}-after-type")
    by = CY + L(0, 100)[1]
    bxs = {"Save": L(896, 0)[0], "Save as": L(950, 0)[0]}
    drv(["click", "--stage", tag, "--x", str(CX + bxs[label]), "--y", str(by)])
    time.sleep(1.5)
    shot(f"{tag}-after-button")


drv(["launch", "--runner", RUNNER, "--scene", SCENE, "--sub", SUB, "--frames", "2000000"])
time.sleep(4.0)
refresh()
print("CX,CY,SCALE:", CX, CY, SCALE)

# realistic e1: drag the circle first (dirty doc), like the matrix
import numpy as np
from PIL import Image as _PIL
import ctypes.wintypes as _wt


def redblobs(path, crop=(13, 58, 1613, 858)):
    a = np.array(_PIL.open(path).convert("RGB").crop(crop)).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mask = (r > 200) & (g > 110) & (g < 190) & (b > 90) & (b < 170)
    cols = np.nonzero(mask.any(axis=0))[0]
    if not len(cols):
        return None
    l = rgt = cols[0]
    for c in cols:
        if c - rgt > 12:
            break
        rgt = c
    sub = mask[:, l:rgt + 1]
    ys, xs = np.nonzero(sub)
    return (round(float(xs.mean()) + l, 1), round(float(ys.mean()), 1), int(sub.sum()))


fin = SH / "p19-final.png"
p = redblobs(fin)
ex1, ey1 = int(p[0] + CX), int(p[1] + CY)
drv(["drag", "--stage", "e1d", "--x1", str(ex1), "--y1", str(ey1),
     "--x2", str(ex1 + int(20 * SCALE)), "--y2", str(ey1 - int(10 * SCALE)),
     "--button", "l", "--steps", "8"])
time.sleep(0.6)

set_path_and_click("Save as", str(COPY1), "e1")
print("copy1 exists:", COPY1.is_file(), COPY1.stat().st_size if COPY1.is_file() else 0)
refresh()
print("after e1 CX,CY:", CX, CY)

set_path_and_click("Save as", str(COPY2), "e2")
print("copy2 exists:", COPY2.is_file(), COPY2.stat().st_size if COPY2.is_file() else 0)
drv(["close"])
print("done")
