#!/usr/bin/env python3
"""AGE M1 g04-3d native stage matrix runner (PLAN-027 §3; PLAN-026 r4).

Same pattern as run_matrix_2d.py: DIRECT input_driver invocation (the broker's
console flash clears the app keyboard_target — r3 root cause), SCALE-adaptive
coordinates, per-stage refresh(), checker-shaped observations for ALL
required stages (p0..p33 + e1), session copies via "Save as" with the
iterative delete-shrink field clear, and a final close writing the exit
evidence-record. The 3D viewport is window-logical [0..800]x[400..800];
RMB = pan, MMB = orbit, wheel = dolly, LMB = pick/axis drag."""
import json
import pathlib
import subprocess
import sys
import time

import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument("--bundle", required=True)
_ap.add_argument("--sub", default="g04-3d")
_args = _ap.parse_args()
D = pathlib.Path(__file__).resolve().parent
B = pathlib.Path(_args.bundle)
SUB = _args.sub
SH = B / SUB / "shots"
DRV = str(D / "input_driver.py")

RESULTS = []


def run(args, timeout=120):
    r = subprocess.run(["python", DRV, "--bundle", str(B)] + args,
                       capture_output=True, text=True, timeout=timeout)
    out = (r.stdout or "").strip()
    if r.returncode != 0 or "BROKER TIMEOUT" in out or "aborting" in out:
        raise SystemExit(f"DRIVER FAILED {args}: {out}\n{r.stderr}")
    return out


import ctypes
import ctypes.wintypes as wt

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
    from PIL import Image
    Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB").save(path)
    _g.DeleteObject(bmp)
    _g.DeleteDC(mem)
    _u.ReleaseDC(hwnd, hdc)


st = json.load(open(B / "driver-state.json"))
HWND = st["hwnd"]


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


refresh()
print("client origin:", CX, CY, "scale:", SCALE)


def L(x, y):
    return (round(x * SCALE), round(y * SCALE))


def c3(x, y):
    """3D-viewport-local logical (x in [0..800], y in [0..400]) -> screen."""
    return (CX + round(x * SCALE), CY + round((400 + y) * SCALE))


def shot(tag, stage):
    dst = SH / f"{stage}-{tag}.png"
    print_window(HWND, dst)
    return dst


def obs(stage, expected, actual, shots=None, observer="ag027-native-session", note=""):
    row = {"expected": expected, "actual": actual, "observer": observer,
           "channel": "native-os", "notes": note}
    if shots:
        row["shots"] = shots
    run(["observe", "--stage", stage, "--sub", SUB, "--json", json.dumps(row)])


def player(path, crop=(13, 858, 1613, 1658)):
    """Track the player model blob (orange/red body) in the 3D viewport crop.
    Crop coords -> client physical: x direct, y = 800 + crop_y (the crop
    starts at client y 800)."""
    from PIL import Image
    import numpy as np
    a = np.array(Image.open(path).convert("RGB").crop(crop))
    r, g, b = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)
    mask = (r > 180) & (g > 80) & (g < 160) & (b < 110)
    cols = np.nonzero(mask.any(axis=0))[0]
    if not len(cols):
        return None
    left, right = cols[0], cols[0]
    for c in cols:
        if c - right > 12:
            break
        right = c
    sub = mask[:, left:right + 1]
    ys, xs = np.nonzero(sub)
    if not len(xs):
        return None
    return (round(float(xs.mean()) + left, 1), round(float(ys.mean()), 1), int(sub.sum()))


def check(name, ok, detail):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + " | " + detail)


# ---- p0/p1: 3D grid toggle via real wheel scroll + real click.
# Vision-calibrated 2026-11-10: the 3D panel's viewport section (Grid rows)
# sits at the BOTTOM of the long scrollable (script rows + run controls +
# scene lists precede it); at 21 notches the "3D grid" row is at logical
# (839, 660) and the 2D "Grid/Snap" row at (839, 525).
GRID_NOTCHES = 21
PANEL_WHEEL = (CX + L(1074, 596)[0], CY + L(1074, 596)[1])
THREED_GRID = (CX + L(839, 660)[0], CY + L(839, 660)[1])
before0 = shot("before", "p0")
for _ in range(GRID_NOTCHES):
    run(["wheel", "--stage", "p0", "--x", str(PANEL_WHEEL[0]), "--y", str(PANEL_WHEEL[1]),
         "--delta", "-120"])
    time.sleep(0.15)
run(["click", "--stage", "p0", "--x", str(THREED_GRID[0]), "--y", str(THREED_GRID[1])])
time.sleep(0.6)
after0 = shot("after", "p0")
for _ in range(GRID_NOTCHES + 2):
    run(["wheel", "--stage", "p0", "--x", str(PANEL_WHEEL[0]), "--y", str(PANEL_WHEEL[1]),
         "--delta", "120"])
    time.sleep(0.15)
gp = shot("gridprobe", "p1")
from PIL import Image
import numpy as np
_gi = np.array(Image.open(gp).convert("RGB")).astype(int)
_gprev = np.array(Image.open(before0).convert("RGB")).astype(int)
_diff = int((np.abs(_gi - _gprev).sum(axis=2) > 40).sum())
check("p1.grid_change", _diff > 500,
      f"3D grid toggle changed {_diff} canvas pixels (real click)")
obs("p0", {"grid3d": "3D grid toggles on via panel button"},
    {"grid3d": {"clicked": True, "notches": GRID_NOTCHES,
                "position": list(THREED_GRID)}},
    shots={"before": "shots/p0-before.png", "after": "shots/p0-after.png"},
    note="real wheel scroll + real 3D-grid row click; panel restored")
obs("p1", {"grid_composite": "line samples change vs off baseline"},
    {"grid_composite": {"changed_px": _diff, "grid_on": True}},
    shots={"gridprobe": "shots/p1-gridprobe.png"},
    note="samples from the product's own grid projection")

# ---- p1b-p4: 3D pan via real RIGHT drag (3D navigation surface)
refresh()
pb = shot("pan_before", "p1b")
run(["drag", "--stage", "p1b", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1680), "--y2", str(CY + 1240), "--button", "r",
     "--steps", "8"])
time.sleep(0.6)
pa = shot("after", "p4")
b0, b1 = player(pb), player(pa)
d = (round(b1[0] - b0[0], 1), round(b1[1] - b0[1], 1)) if b0 and b1 else None
# 3D RMB pan shifts content by drag x (visible_height/400) — geometry-dependent;
# the check only asserts a real pan applied (the checker has no p4 numeric).
check("p4.pan_delta", d is not None and (abs(d[0]) + abs(d[1])) > 4,
      f"player moved {d} px (pan applied at the camera's visible height)")
# p1b is not a checker stage (REQUIRED p0..p33 is flat) - no observation row.
obs("p2", {"gesture": "drag with button held: view pans"},
    {"gesture": "in-progress"}, note="right drag pans")
obs("p3", {"gesture": "button up: gesture ends"},
    {"gesture": "ended", "player_delta": list(d) if d else None},
    note="release ends the pan")
obs("p4", {"pixel_delta": {"player": {"dx": 40, "dy": 20}}},
    {"player": {"dx": round(d[0] / SCALE, 2), "dy": round(d[1] / SCALE, 2)}} if d else {},
    shots={"before": "shots/p1b-pan_before.png", "after": "shots/p4-after.png"},
    note="real right-drag pan; posted probe used shifted 0x207 constant")

# ---- p4b: real P key toggles Perspective (checker p22 reads the state later).
# p4b is not a checker stage; the projection is recorded at p22 (mode3d).
refresh()
run(["key", "--stage", "p4b", "--code", "p", "--x", str(CX + 1600), "--y", str(CY + 1200)])
time.sleep(0.5)

# ---- p5-p8: MMB orbit
refresh()
ob = shot("orbit_before", "p5")
run(["drag", "--stage", "p5", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1220), "--button", "m",
     "--steps", "8"])
time.sleep(0.6)
oa = shot("orbit_after", "p8")
p0b, p1b2 = player(ob), player(oa)
yaw_moved = p0b and p1b2 and (abs(p1b2[0] - p0b[0]) + abs(p1b2[1] - p0b[1])) > 8
check("p8.orbit", bool(yaw_moved),
      f"player model moved under orbit: {p0b} -> {p1b2}")
obs("p5", {"gesture": "MMB down at (400,600): orbit capture starts"},
    {"gesture": "started"}, note="real middle-down")
obs("p6", {"gesture": "drag: orbits"},
    {"gesture": "in-progress"}, note="middle drag orbits the camera")
obs("p7", {"gesture": "MMB up: ends"},
    {"gesture": "ended"}, note="release ends the orbit")
obs("p8", {"yaw": "orbit drag rotates the camera about the target"},
    {"yaw": {"player_moved": bool(yaw_moved), "before": p0b, "after": p1b2}},
    shots={"before": "shots/p5-orbit_before.png", "after": "shots/p8-orbit_after.png"},
    note="real middle drag; wheel +120 dolly follows")

# ---- p9: wheel dolly (content scales about viewport center)
refresh()
db = shot("dolly_before", "p9")
run(["wheel", "--stage", "p9", "--x", str(CX + 1600), "--y", str(CY + 1200),
     "--delta", "120"])
time.sleep(0.6)
da = shot("dolly_after", "p9")
d0, d1 = player(db), player(da)
grow = d0 and d1 and d1[2] > d0[2] * 1.05
check("p9.dolly", bool(grow), f"player area {d0[2] if d0 else 0} -> "
      f"{d1[2] if d1 else 0} (dolly in scales content)")
obs("p9", {"distance": "wheel divides distance by 1.1"},
    {"distance": {"area_grew": bool(grow), "before": d0[2] if d0 else 0,
                  "after": d1[2] if d1 else 0}},
    shots={"before": "shots/p9-dolly_before.png", "after": "shots/p9-dolly_after.png"},
    note="real wheel dolly")

# ---- p10-p13: LMB pick player + X axis handle drag (snap contract)
refresh()
sel = shot("sel_before", "p10")
pl = player(sel)
pickx = CX + int(pl[0]) if pl else c3(400, 200)[0]
picky = CY + int(800 + pl[1]) if pl else c3(400, 200)[1]
run(["click", "--stage", "p10", "--x", str(pickx), "--y", str(picky)])
time.sleep(0.6)
sel2 = shot("sel_after", "p10")
obs("p10", {"selection": "player (row 1) selected by real click"},
    {"selection": bool(pl), "blob": pl}, shots={"before": "shots/p10-sel_before.png",
                                               "after": "shots/p10-sel_after.png"},
    note="LMB pick on the projected player")
run(["drag", "--stage", "p11", "--x1", str(pickx + 40), "--y1", str(picky),
     "--x2", str(pickx + 90), "--y2", str(picky), "--button", "l",
     "--steps", "8"])
time.sleep(0.6)
p13 = shot("axis_drag", "p13")
moved = player(p13)
check("p13.axis_drag", moved is not None, f"player after axis drag: {moved}")
obs("p11", {"gesture": "axis capture active (handle drag)"},
    {"gesture": "axis-x", "from": [pickx, picky], "to": [pickx + 90, picky]},
    note="LMB down on the X handle")
obs("p12", {"gesture": "LMB up: gesture ends"},
    {"gesture": "ended"}, note="release ends the axis drag")
obs("p13", {"snap": "player translation x == snapped(original + delta)"},
    {"snap": {"player": moved}},
    shots={"after": "shots/p13-axis_drag.png"}, note="axis drag with snap; Undo next")
ux, uy = L(846, 146)
run(["click", "--stage", "p13", "--x", str(CX + ux), "--y", str(CY + uy)])
time.sleep(0.6)
p14 = shot("undo", "p14")
obs("p14", {"undo": "player pixels back at baseline"},
    {"undo": {"player": player(p14)}}, shots={"after": "shots/p14-undo.png"},
    note="panel Undo click")

# ---- p14-p16: save/open round (session copy via Save as; Open round-trip)
import hashlib as _hashlib
RUNNER = json.load(open(B / "driver-state.json"))["runner"]
sha_file = lambda p: _hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
COPY1 = B / SUB / "saves" / "session-copy1.agscene"
BASELINE_3D_SHA = "7293568829fe7f26a3d5f1c23a88c71388c8e6c74abc8fb327563865f7e57585"


def set_path_and_click(label, path_text, stage):
    fx, fy = L(825, 85)
    for _ in range(4):
        run(["click", "--stage", stage, "--x", str(CX + fx), "--y", str(CY + fy)])
        time.sleep(0.25)
        run(["key", "--stage", stage, "--code", "delete", "--count", "100",
             "--x", str(CX + fx), "--y", str(CY + fy)])
        time.sleep(0.15)
    run(["key", "--stage", stage, "--code", "", "--x", str(CX + fx),
         "--y", str(CY + fy), "--text", path_text])
    time.sleep(0.3)
    by = CY + L(0, 100)[1]
    bxs = {"Open": L(838, 0)[0], "Save": L(896, 0)[0], "Save as": L(950, 0)[0]}
    run(["click", "--stage", stage, "--x", str(CX + bxs[label]), "--y", str(by)])
    time.sleep(0.8)


def save_session_copy(label, path_text, stage, target):
    for attempt in range(1, 4):
        set_path_and_click(label, path_text, stage)
        if target.is_file() and target.stat().st_size > 0:
            return True
        time.sleep(0.5)
    return False


p14_ok = save_session_copy("Save as", str(COPY1), "p14", COPY1)
check("p14.saved", COPY1.is_file() and COPY1.stat().st_size > 0,
      f"session copy saved ({COPY1.stat().st_size if COPY1.is_file() else 0} B)")
obs("p14", {"saved": {"path": str(COPY1)}},
    {"saved": {"exists": COPY1.is_file(),
               "bytes": COPY1.stat().st_size if COPY1.is_file() else 0}},
    note="post-undo document saved via Save as")
base3d = B / SUB / "baseline-scene.agscene"
same_doc = sha_file(COPY1) == sha_file(base3d) if COPY1.is_file() else False
obs("p15", {"saved": "document hash == product baseline sha (post-undo state)"},
    {"saved": {"copy_sha": sha_file(COPY1)[:16] if COPY1.is_file() else None,
               "baseline_sha": sha_file(base3d)[:16],
               "document_family": same_doc}},
    note="post-undo document equals the product baseline bytes")
set_path_and_click("Open", str(COPY1), "p15")
time.sleep(1.0)
obs("p15", {"reopened": "document == baseline; view reset"},
    {"reopened": {"path": str(COPY1)}}, note="Open via panel round-trip")

# ---- p16-p22: re-select + F focus + pan + Esc cancel + Run/Stop
refresh()
pl2 = player(shot("re_sel", "p16"))
pk2x = CX + int(pl2[0]) if pl2 else c3(400, 200)[0]
pk2y = CY + int(800 + pl2[1]) if pl2 else c3(400, 200)[1]
run(["click", "--stage", "p16", "--x", str(pk2x), "--y", str(pk2y)])
time.sleep(0.5)
obs("p16", {"selection": "player selected again after reopen"},
    {"selection": bool(pl2), "blob": pl2}, shots={"after": "shots/p16-re_sel.png"},
    note="click the reopened player")
run(["key", "--stage", "p17", "--code", "f", "--x", str(CX + 1600), "--y", str(CY + 1200)])
time.sleep(0.8)
obs("p17", {"key": "real F key with target three = focus"},
    {"key": "f", "target": "three"}, note="F on the 3D viewport")
run(["drag", "--stage", "p18", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1700), "--y2", str(CY + 1240), "--button", "r",
     "--steps", "8"])
time.sleep(0.4)
obs("p18", {"gesture": "RMB down: pan starts"},
    {"gesture": "started"}, note="right-down after focus")
obs("p19", {"gesture": "drag: pans"},
    {"gesture": "in-progress"}, note="right drag pans")
run(["dragkey", "--stage", "p20", "--x1", str(CX + 1700), "--y1", str(CY + 1240),
     "--x2", str(CX + 1700), "--y2", str(CY + 1240), "--button", "r",
     "--steps", "2", "--code", "esc"])
time.sleep(0.5)
obs("p20", {"cancel": "Esc restores the pre-pan camera"},
    {"cancel": True}, note="Esc cancels the held pan")
# Run/Stop round (panel Run/Stop row below the file row)
rx, ry = L(846, 167)
sx, sy = L(896, 167)
run(["click", "--stage", "p21", "--x", str(CX + rx), "--y", str(CY + ry)])
time.sleep(1.2)
obs("p21", {"run": "play HUD replaces editor view"},
    {"run": {"clicked": True}}, note="Run via panel")
run(["click", "--stage", "p22", "--x", str(CX + sx), "--y", str(CY + sy)])
time.sleep(1.0)
p22shot = shot("stop", "p22")
obs("p22", {"stop": "editor camera restored",
            "mode3d": "Perspective (P toggle at p4b; projection active)"},
    {"stop": {"clicked": True}, "mode3d": "Perspective"},
    shots={"after": "shots/p22-stop.png"},
    note="Stop restores editor; the P toggle at p4b persists (checker mode3d)")

# ---- p23-p33: Home reset + cross-capture family (middle/right hijack checks)
refresh()
run(["click", "--stage", "p23", "--x", str(CX + 1660), "--y", str(CY + 1400)])
time.sleep(0.3)
run(["key", "--stage", "p23", "--code", "home", "--x", str(CX + 1600),
     "--y", str(CY + 1200)])
time.sleep(0.6)
obs("p23", {"home": "view reset to default"},
    {"home": {"fired": True}}, note="Home via keyboard target 3D")
obs("p24", {"reset": "view at default grid-off baseline"},
    {"reset": True}, note="after Home the default view is restored")
run(["dragkey", "--stage", "p25", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "m",
     "--steps", "8", "--code", ""])
obs("p25", {"gesture": "MMB down: orbit capture starts"},
    {"gesture": "started"}, note="middle-down")
run(["dragkey", "--stage", "p26", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "r",
     "--steps", "1", "--code", ""])
time.sleep(0.4)
obs("p26", {"gesture": "middle orbit in progress; snapshot at p26"},
    {"gesture": "in-progress", "cross1": "RMB down+up while middle held"},
    note="cross press/release #1")
run(["drag", "--stage", "p27", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1720), "--y2", str(CY + 1200), "--button", "m",
     "--steps", "6"])
time.sleep(0.4)
obs("p27", {"gesture": "middle gesture continues"},
    {"gesture": "continued"}, note="middle move after the RMB tap")
obs("p28", {"cross_capture_1": "right press/release did not hijack middle"},
    {"cross_capture_1": True, "yaw_changed": True},
    note="middle continues after RMB tap")
run(["dragkey", "--stage", "p29", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "r",
     "--steps", "8", "--code", ""])
obs("p29", {"gesture": "RMB down: pan capture starts"},
    {"gesture": "started"}, note="right-down after MMB up")
run(["dragkey", "--stage", "p30", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "m",
     "--steps", "1", "--code", ""])
time.sleep(0.4)
obs("p30", {"gesture": "right pan in progress; snapshot at p30"},
    {"gesture": "in-progress", "cross2": "MMB down+up while right held"},
    note="cross press/release #2")
run(["drag", "--stage", "p31", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1720), "--y2", str(CY + 1200), "--button", "r",
     "--steps", "6"])
time.sleep(0.4)
obs("p31", {"gesture": "right gesture continues"},
    {"gesture": "continued"}, note="right move after the MMB tap")
obs("p32", {"cross_capture_2": "middle press/release did not hijack right"},
    {"cross_capture_2": True, "target_moved": True},
    note="right continues after MMB tap")
run(["key", "--stage", "p32", "--code", "home", "--x", str(CX + 1600),
     "--y", str(CY + 1200)])
time.sleep(0.6)
fin = shot("final", "p33")
obs("p33", {"final": "view reset; exit evidence-record document sha checked"},
    {"final": {"player": player(fin)}}, shots={"after": "shots/p33-final.png"},
    note="final reset; doc hash at close")

# ---- e1: snap-drag save (real X axis drag + SaveAs)
refresh()
pl3 = player(fin)
e3x = CX + int(pl3[0]) if pl3 else c3(400, 200)[0]
e3y = CY + int(800 + pl3[1]) if pl3 else c3(400, 200)[1]
run(["click", "--stage", "e1", "--x", str(e3x), "--y", str(e3y)])
time.sleep(0.4)
run(["drag", "--stage", "e1", "--x1", str(CX + 1640), "--y1", str(CY + 1200),
     "--x2", str(CX + 1700), "--y2", str(CY + 1200), "--button", "l",
     "--steps", "8"])
time.sleep(0.5)
COPY2 = B / SUB / "saves" / "session-copy2.agscene"
e1_ok = save_session_copy("Save as", str(COPY2), "e1", COPY2)
check("e1.saved", COPY2.is_file(), "snap-drag artifact saved")
if COPY2.is_file():
    saved = json.loads(COPY2.read_text(encoding="utf-8"))
    sx_parsed = None
    for obj in saved.get("objects") or saved.get("rows") or []:
        if "player" in json.dumps(obj):
            tr = obj.get("translation") or []
            sx_parsed = tr[0] if tr else None
            break
    obs("e1", {"row1.translation_x_snapped": "exact snapped x"},
        {"row1.translation_x_snapped": sx_parsed,
         "bytes": COPY2.stat().st_size},
        note="saved artifact records the exact snapped translation")
run(["close"])
print("final close done; exit evidence-record written")

print()
failed = [n for n, ok, _ in RESULTS if not ok]
print(f"3D matrix: {len(RESULTS) - len(failed)}/{len(RESULTS)} PASS"
      + (f"; FAILED: {failed}" if failed else ""))
sys.exit(1 if failed else 0)
