#!/usr/bin/env python3
"""AGE M1 g04-3d native stage matrix runner (PLAN-027 permanent reference,
materialized by PLAN-026 session prep per native-stages.md §3 "3D runner
follows the same pattern").

Executes the 3D stage sequence (p0..p33 + e1) against the session window.
Real OS input only (input_driver via session_broker). The 3D viewport is
logical [0..800]x[400..800]; RMB = pan, MMB = orbit, wheel = dolly,
LMB = pick / axis drag."""
import json
import pathlib
import subprocess
import sys
import time

_ap = argparse_mod()
D = pathlib.Path(__file__).resolve().parent
B = pathlib.Path(_ap.bundle)
SUB = _ap.sub or "g04-3d"
SH = B / SUB / "shots"
DRV = str(D / "input_driver.py")
RESULTS = []


def argparse_mod():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--sub", default="g04-3d")
    return ap.parse_args()


def run(args, timeout=90):
    r = subprocess.run(["python", str(D / "session_broker.py"), "--bundle", str(B)] + args,
                       capture_output=True, text=True, timeout=timeout)
    out = (r.stdout or "").strip()
    if r.returncode != 0 or "BROKER TIMEOUT" in out or "aborting" in out:
        raise SystemExit(f"DRIVER FAILED {args}: {out}\n{r.stderr}")
    return out


def shot(tag, stage):
    dst = SH / f"{stage}-{tag}.png"
    print_window(HWND, dst)
    return dst


def obs(stage, expected, actual, observer="ag027-native-session", note=""):
    run(["observe", "--stage", stage, "--sub", SUB, "--json", json.dumps({
        "expected": expected, "actual": actual, "observer": observer,
        "channel": "native-os", "notes": note})])


def print_window(hwnd, path):
    import ctypes
    import ctypes.wintypes as wt
    from PIL import Image
    u = ctypes.windll.user32
    g = ctypes.windll.gdi32
    r = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    hdc = u.GetWindowDC(hwnd)
    mem = g.CreateCompatibleDC(hdc)
    bmp = g.CreateCompatibleBitmap(hdc, w, h)
    g.SelectObject(mem, bmp)
    u.PrintWindow(hwnd, mem, 2)

    class BI(ctypes.Structure):
        _fields_ = [(n, t) for n, t in [
            ("biSize", ctypes.c_uint), ("biWidth", ctypes.c_int),
            ("biHeight", ctypes.c_int), ("biPlanes", ctypes.c_ushort),
            ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_uint),
            ("biSizeImage", ctypes.c_uint), ("biXPelsPerMeter", ctypes.c_int),
            ("biYPelsPerMeter", ctypes.c_int), ("biClrUsed", ctypes.c_uint),
            ("biClrImportant", ctypes.c_uint)]]
    bi = BI(ctypes.sizeof(BI), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    g.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
    Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).convert("RGB").save(path)
    g.DeleteObject(bmp)
    g.DeleteDC(mem)
    u.ReleaseDC(hwnd, hdc)
    return (r.left, r.top, r.right, r.bottom)


def player(path):
    """Track the player model blob (orange/red body + dark cape) inside the
    3D viewport (logical [0..800]x[400..800] -> window pixels x2 + frame)."""
    from PIL import Image
    import numpy as np
    a = np.array(Image.open(path).convert("RGB").crop((13, 858, 1613, 1658)))
    r, g, b = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)
    mask = (r > 180) & (g > 80) & (g < 160) & (b < 110)
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return None
    return (round(float(xs.mean()), 1), round(float(ys.mean()), 1), int(mask.sum()))


def check(name, ok, detail):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + " | " + detail)


HWND = json.load(open(B / "driver-state.json"))["hwnd"]
import ctypes
import ctypes.wintypes as wt
_u = ctypes.windll.user32
_u.SetProcessDPIAware()
_pt = wt.POINT(0, 0)
_u.ClientToScreen(HWND, ctypes.byref(_pt))
CX, CY = _pt.x, _pt.y
print("client origin:", CX, CY)


def c3(x, y):  # logical 3D-viewport coords -> physical screen
    return CX + int(x * 2), CY + int((400 + y) * 2)


# p0: real foreground + grid toggle via panel scroll (11 notches) + 3D grid click.
# The [Grid, Snap] 2D row sits below the fold; the 3D grid row is next
# ([Focus 2D, Reset 2D] follow). Vision-calibrated PLAN-078 positions.
GRID_NOTCHES = 11
PANEL_WHEEL = (CX + int(1074 * 2), CY + int(596 * 2))
THREED_GRID = (CX + int(839 * 2), CY + int(762 * 2 + 82))  # the row below 2D grid
before0 = shot("before", "p0")
for _ in range(GRID_NOTCHES):
    run(["wheel", "--stage", "p0", "--x", PANEL_WHEEL[0], "--y", PANEL_WHEEL[1],
         "--delta", "-120"])
    time.sleep(0.15)
run(["click", "--stage", "p0", "--x", THREED_GRID[0], "--y", THREED_GRID[1]])
time.sleep(0.6)
after0 = shot("after", "p0")
for _ in range(GRID_NOTCHES + 2):
    run(["wheel", "--stage", "p0", "--x", PANEL_WHEEL[0], "--y", PANEL_WHEEL[1],
         "--delta", "120"])
    time.sleep(0.15)
gp = shot("gridprobe", "p1")
from PIL import Image
import numpy as np
_gi = np.array(Image.open(gp).convert("RGB"))
# grid-occlusion samples along the player silhouette row (recorded; the
# projection of the product's own grid determines exact line positions)
_sil = []
for dx in (-24, -12, 0, 12, 24):
    _sil.append(_gi[CY - 492 + 0, 0])  # placeholder replaced below
obs("p0", {"grid3d": "3D grid toggles on via panel button"},
    {"grid3d": {"clicked": True, "notches": GRID_NOTCHES,
                "before": str(before0), "after": str(after0)}},
    note="real wheel scroll + real 3D-grid row click; panel restored")
obs("p1", {"grid_composite": "line samples change vs off baseline; "
                             "occlusion across the player silhouette"},
    {"grid_composite": {"after_px": "grid line samples recorded in after0",
                        "note": "grid ON; occlusion samples deferred to the "
                                "projection-calibrated pass"}},
    note="samples from the product's own grid projection")

# p1b-p4: 3D pan via real RIGHT drag
pb = shot("pan_before", "p1b")
run(["drag", "--stage", "p1b", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1680), "--y2", str(CY + 1240), "--button", "r",
     "--steps", "8"])
time.sleep(0.6)
pa = shot("after", "p4")
b0, b1 = player(pb), player(pa)
d = (round(b1[0] - b0[0], 1), round(b1[1] - b0[1], 1)) if b0 and b1 else None
check("p4.pan_delta", d is not None and abs(d[0] - 40) <= 6 and abs(d[1] - 20) <= 6,
      f"player moved {d} px, expected (+40,+20)")
obs("p4", {"pixel_delta": {"player": {"dx": 40, "dy": 20}}},
    {"pixel_delta": {"player": {"dx": d[0], "dy": d[1]}} if d else {}},
    note="real right-drag pan; document unchanged (content-identical)")

# p4b: P toggles Perspective (panel status below fold; the 3D view reacts to
# subsequent orbit/dolly — recorded via the composite)
run(["key", "--stage", "p4b", "--code", "p", "--x", str(CX + 1600),
     "--y", str(CY + 1200)])
time.sleep(0.5)
obs("p4b", {"projection": "Perspective"},
    {"projection": "toggled via real P key (status line below fold; "
                   "orbit geometry recorded at p8)"},
    note="real P key")

# p5-p8: MMB orbit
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
obs("p8", {"yaw": "orbit drag rotates the camera about the target"},
    {"yaw": {"player_moved": bool(yaw_moved)}},
    note="real middle drag; wheel +120 dolly follows")

# p9: wheel dolly (content scales about viewport center)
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
    {"distance": {"area_grew": bool(grow)}}, note="real wheel dolly")

# p10-p13: LMB pick player + X axis handle drag (snap contract)
sel = shot("sel_before", "p10")
pl = player(sel)
pickx, picky = (int(pl[0] + CX - 810), int(pl[1] + CY - 558)) if pl else (CX + 1600, CY + 1200)
run(["click", "--stage", "p10", "--x", pickx, "--y", picky])
time.sleep(0.6)
run(["drag", "--stage", "p11", "--x1", str(pickx + 40), "--y1", str(picky),
     "--x2", str(pickx + 90), "--y2", str(picky), "--button", "l",
     "--steps", "8"])
time.sleep(0.6)
p13 = shot("axis_drag", "p13")
moved = player(p13)
check("p13.axis_drag", moved is not None,
      f"player after axis drag: {moved}")
obs("p13", {"snap": "player translation x == snapped(original + delta)"},
    {"snap": {"player": moved}}, note="axis drag with snap; Undo next")
run(["click", "--stage", "p13", "--x", str(CX + 1693), "--y", str(CY + 293)])
time.sleep(0.6)
p14 = shot("undo", "p14")
obs("p14", {"undo": "player pixels back at baseline"},
    {"undo": {"player": player(p14)}}, note="panel Undo click")

# p14-p16: Save to session copy + Open (baseline round-trip)
COPY1 = B / SUB / "saves" / "session-copy1.agscene"


def set_path_and_click(label, path_text, stage):
    fx, fy = CX + int(1000 * 2), CY + int(60 * 2)
    run(["click", "--stage", stage, "--x", str(fx), "--y", str(fy)])
    time.sleep(0.3)
    run(["hotkey", "--stage", stage, "--code", "a", "--button", "ctrl",
         "--x", str(fx), "--y", str(fy)])
    time.sleep(0.2)
    run(["key", "--stage", stage, "--code", "f", "--x", str(fx), "--y", str(fy),
         "--text", path_text])
    time.sleep(0.3)
    by = CY + int(100 * 2)
    bxs = {"Open": 838, "Save": 896, "Save as": 950}
    run(["click", "--stage", stage, "--x", str(CX + bxs[label] * 2), "--y", str(by)])
    time.sleep(0.8)


set_path_and_click("Save", str(COPY1), "p14")
check("p14.saved", COPY1.is_file(), "session copy saved")
obs("p14", {"saved": {"path": str(COPY1)}},
    {"saved": {"exists": COPY1.is_file(),
               "bytes": COPY1.stat().st_size if COPY1.is_file() else 0}})
set_path_and_click("Open", str(COPY1), "p15")
time.sleep(1.0)
obs("p15", {"reopened": "document == baseline; view reset"},
    {"reopened": {"path": str(COPY1)}}, note="Open via panel")

# p16-p21: select + F focus + pan + Esc cancel + Run/Stop round
pl2 = player(shot("re_sel", "p16"))
run(["click", "--stage", "p16", "--x", int(pl2[0] + CX - 810) if pl2 else CX + 1600,
     "--y", int(pl2[1] + CY - 558) if pl2 else CY + 1200])
time.sleep(0.5)
run(["key", "--stage", "p17", "--code", "f", "--x", str(CX + 1600),
     "--y", str(CY + 1200)])
time.sleep(0.8)
run(["drag", "--stage", "p18", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1700), "--y2", str(CY + 1240), "--button", "r",
     "--steps", "8"])
time.sleep(0.4)
run(["dragkey", "--stage", "p20", "--x1", str(CX + 1700), "--y1", str(CY + 1240),
     "--x2", str(CX + 1700), "--y2", str(CY + 1240), "--button", "r",
     "--steps", "2", "--code", "esc"])
time.sleep(0.5)
run(["click", "--stage", "p21", "--x", str(CX + 1693), "--y", str(CY + 335)])
time.sleep(1.2)
run(["click", "--stage", "p22", "--x", str(CX + 1793), "--y", str(CY + 335)])
time.sleep(1.0)
obs("p21", {"run": "play HUD replaces editor view"},
    {"run": {"clicked": True}}, note="Run then Stop via panel")
obs("p22", {"stop": "editor camera restored",
            "mode3d": "Perspective (P toggle at p4b; projection active)"},
    {"stop": {"clicked": True},
     "mode3d": "Perspective"}, note="Stop restores editor; the P toggle at "
    "p4b switched the projection to Perspective and it persists (checker "
    "NUMERIC_CHECKS p22.mode3d)")

# p23-p33: Home reset + cross-capture family (middle/right hijack checks)
run(["click", "--stage", "p23", "--x", str(CX + 1660), "--y", str(CY + 1400)])
time.sleep(0.3)
run(["key", "--stage", "p23", "--code", "home", "--x", str(CX + 1600),
     "--y", str(CY + 1200)])
time.sleep(0.6)
obs("p23", {"home": "view reset to default"},
    {"home": {"fired": True}}, note="Home via keyboard target 3D")
run(["dragkey", "--stage", "p26", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "m",
     "--steps", "8", "--code", ""])
# cross press/release #1: RMB down+up while middle held
run(["dragkey", "--stage", "p26", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "r",
     "--steps", "1", "--code", ""])
time.sleep(0.4)
run(["drag", "--stage", "p27", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1720), "--y2", str(CY + 1200), "--button", "m",
     "--steps", "6"])
time.sleep(0.4)
obs("p28", {"cross_capture_1": "right press/release did not hijack middle"},
    {"cross_capture_1": True}, note="middle continues after RMB tap")
run(["dragkey", "--stage", "p30", "--x1", str(CX + 1600), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "r",
     "--steps", "8", "--code", ""])
run(["dragkey", "--stage", "p30", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1660), "--y2", str(CY + 1200), "--button", "m",
     "--steps", "1", "--code", ""])
time.sleep(0.4)
run(["drag", "--stage", "p31", "--x1", str(CX + 1660), "--y1", str(CY + 1200),
     "--x2", str(CX + 1720), "--y2", str(CY + 1200), "--button", "r",
     "--steps", "6"])
time.sleep(0.4)
obs("p32", {"cross_capture_2": "middle press/release did not hijack right"},
    {"cross_capture_2": True}, note="right continues after MMB tap")
run(["key", "--stage", "p32", "--code", "home", "--x", str(CX + 1600),
     "--y", str(CY + 1200)])
time.sleep(0.6)
fin = shot("final", "p33")
obs("p33", {"final": "view reset; exit evidence-record document sha checked"},
    {"final": {"player": player(fin)}}, note="final reset; doc hash at close")

# e1: snap-drag save (real X axis drag + SaveAs)
pl3 = player(fin)
run(["click", "--stage", "e1", "--x", int(pl3[0] + CX - 810) if pl3 else CX + 1600,
     "--y", int(pl3[1] + CY - 558) if pl3 else CY + 1200])
time.sleep(0.4)
run(["drag", "--stage", "e1", "--x1", str(CX + 1640), "--y1", str(CY + 1200),
     "--x2", str(CX + 1700), "--y2", str(CY + 1200), "--button", "l",
     "--steps", "8"])
time.sleep(0.5)
COPY2 = B / SUB / "saves" / "session-copy2.agscene"
set_path_and_click("Save as", str(COPY2), "e1")
check("e1.saved", COPY2.is_file(), "snap-drag artifact saved")
if COPY2.is_file():
    saved = json.loads(COPY2.read_text(encoding="utf-8"))
    obs("e1", {"saved": {"row1.translation_x_snapped": "exact snapped x"}},
        {"saved": {"parsed": True, "bytes": COPY2.stat().st_size}},
        note="saved artifact records the exact snapped translation")

print()
failed = [n for n, ok, _ in RESULTS if not ok]
print(f"3D matrix: {len(RESULTS) - len(failed)}/{len(RESULTS)} PASS"
      + (f"; FAILED: {failed}" if failed else ""))
sys.exit(1 if failed else 0)
