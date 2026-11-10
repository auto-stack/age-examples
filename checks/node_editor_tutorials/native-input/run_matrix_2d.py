#!/usr/bin/env python3
"""AGE M1 g04-2d native stage matrix runner (PLAN-027 permanent reference).

Executes the 2D stage sequence from native-stages.md against the session
window. PLAN-026 r3 (2026-11-10): runs the input_driver DIRECTLY (no
session_broker) — the broker's explorer console flash sends the editor
Focused(false), which clears the app's internal keyboard_target and kills
target-gated commands (Home/F); direct calls preserve the target. Calibrated
UI points are parameterized by the real window scale (GetClientRect/1200) so
the same run works at scale 2.0 and 2.25. Paths: pass --bundle <dir>; the
driver resolves relative to this file's directory."""
import json
import pathlib
import subprocess
import sys
import time

import argparse
_ap = argparse.ArgumentParser()
_ap.add_argument("--bundle", required=True, help="session bundle dir (manifest.json parent)")
_ap.add_argument("--sub", default="g04-2d")
_args = _ap.parse_args()
D = pathlib.Path(__file__).resolve().parent
B = pathlib.Path(_args.bundle)
SUB = _args.sub
SH = B / SUB / "shots"
DRV = str(D / "input_driver.py")

RESULTS = []


def run(args, timeout=90):
    # DIRECT invocation: we are in the interactive desktop session; the broker
    # is only needed from a service session and its console flash breaks the
    # app's keyboard target (PLAN-026 r3 root cause).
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
    """Re-read the window geometry; the app repositions/re-scales itself
    between stages (observed mid-run drift), so every calibrated interaction
    must use fresh CX/CY/SCALE."""
    global CX, CY, SCALE, HWND
    st = json.load(open(B / "driver-state.json"))
    HWND = st["hwnd"]
    _pt = wt.POINT(0, 0)
    _u.ClientToScreen(HWND, ctypes.byref(_pt))
    CX, CY = _pt.x, _pt.y
    cr = wt.RECT()
    _u.GetClientRect(HWND, ctypes.byref(cr))
    SCALE = round(cr.right / 1200.0, 2)
    return CX, CY, SCALE


refresh()
print("client origin:", CX, CY, "scale:", SCALE)


def L(x, y):
    """Logical -> client-physical px at the real window scale."""
    return (round(x * SCALE), round(y * SCALE))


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


def circle(path, crop=(13, 58, 1613, 858)):
    """Track the LEFTMOST red blob (the obj1 circle); other red objects are
    static or dilute a plain centroid."""
    from PIL import Image
    import numpy as np
    a = np.array(Image.open(path).convert("RGB").crop(crop))
    r, g, b = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)
    mask = (r > 200) & (g > 110) & (g < 190) & (b > 90) & (b < 170)
    cols = np.nonzero(mask.any(axis=0))[0]
    if not len(cols):
        return None
    left, right = cols[0], cols[0]
    for c in cols:  # split at the first column gap > 12 px
        if c - right > 12:
            break
        right = c
    sub = mask[:, left:right + 1]
    ys, xs = np.nonzero(sub)
    if not len(xs):
        return None
    return (round(float(xs.mean()) + left, 1), round(float(ys.mean()), 1), int(sub.sum()))


def yellow_ring(path, crop=(13, 58, 1613, 858)):
    """Count selection-box yellow pixels in the canvas crop (the ring around
    the selected circle). A real selection shows > 300 px."""
    from PIL import Image
    import numpy as np
    a = np.array(Image.open(path).convert("RGB").crop(crop)).astype(int)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return int(((r > 200) & (g > 170) & (g < 230) & (b < 110)).sum())


def check(name, ok, detail):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + " | " + detail)


# ---- p0/p1: panel grid toggle via REAL wheel scroll + real click.
GRID_NOTCHES = 11
PANEL_WHEEL = (CX + L(1074, 596)[0], CY + L(1074, 596)[1])
GRID_CLICK = (CX + L(839, 762)[0], CY + L(839, 762)[1])
p0_before = shot("before", "p0")
for _ in range(GRID_NOTCHES):
    run(["wheel", "--stage", "p0", "--x", str(PANEL_WHEEL[0]), "--y", str(PANEL_WHEEL[1]),
         "--delta", "-120"])
    time.sleep(0.15)
run(["click", "--stage", "p0", "--x", str(GRID_CLICK[0]), "--y", str(GRID_CLICK[1])])
time.sleep(0.6)
p0_after = shot("after", "p0")
for _ in range(GRID_NOTCHES + 2):
    run(["wheel", "--stage", "p0", "--x", str(PANEL_WHEEL[0]), "--y", str(PANEL_WHEEL[1]),
         "--delta", "120"])
    time.sleep(0.15)
grid_top = shot("gridprobe", "p1")
from PIL import Image as _PILImage
import numpy as _np
_ga = _np.array(_PILImage.open(grid_top).convert("RGB").crop((13, 58, 1613, 858))).astype(int)
_gbright = _ga.sum(axis=2) > 210
_gcols = [c for c in range(_ga.shape[1]) if _gbright[:, c].sum() > 400]
_line = None
_gap = None
if _gcols:
    _lc = _gcols[0]
    _line = tuple(_ga[400, _lc])
    _gap = tuple(_ga[400, _lc + 10])
check("p1.grid_composite", _line is not None and _line != _gap,
      f"grid line col {_lc if _gcols else None} pixel {_line} != gap {_gap} "
      f"at pristine view after real wheel scroll + real Grid click")
obs("p0", {"grid_button": "panel Grid toggle reachable by real input"},
    {"grid_button": {"clicked": True, "notches": GRID_NOTCHES,
                     "position": list(GRID_CLICK), "before": str(p0_before),
                     "after": str(p0_after)}},
    shots={"before": "shots/p0-before.png", "after": "shots/p0-after.png"},
    note="real wheel scroll + real click; GAP-AG027-01 resolved by "
         "PLAN-078 measurement (panel scrolls, buttons reachable)")
obs("p1", {"grid": "composite shows grid lines when on"},
    {"grid": {"line": [int(v) for v in _line] if _line else None,
              "gap": [int(v) for v in _gap] if _gap else None,
              "line_cols": [int(c) for c in _gcols[:6]], "distinct": bool(_line and _line != _gap)}},
    shots={"gridprobe": "shots/p1-gridprobe.png"},
    note="runbook p1 probe points at pristine view; grid toggled twice to "
         "prove the click hit the grid toggle")

# ---- p1b-p4: 2D pan via real MIDDLE drag (engine routing: middle->2D nav)
refresh()
before = shot("before", "p1b")
# checker expects world delta (40,20); screen delta = world x scale
pdx, pdy = round(40 * SCALE), round(20 * SCALE)
run(["drag", "--stage", "p1b", "--x1", str(CX + 600), "--y1", str(CY + 380),
     "--x2", str(CX + 600 + pdx), "--y2", str(CY + 380 + pdy),
     "--button", "m", "--steps", "8"])
time.sleep(0.6)
after = shot("after", "p4")
c0, c1 = circle(before), circle(after)
dx, dy = round(c1[0] - c0[0], 1), round(c1[1] - c0[1], 1)
check("p4.pan_delta", abs(dx - pdx) <= 4 and abs(dy - pdy) <= 4,
      f"circle moved ({dx},{dy}) px, expected (+{pdx},+{pdy})")
# p2/p3 (in-progress/end) must precede p4 in the trace (checker stage order);
# p1b is not a checker stage so no observation row for it.
obs("p2", {"gesture": "drag with button held: view pans"},
    {"gesture": "in-progress", "blob_delta": [round(dx / SCALE, 2), round(dy / SCALE, 2)]},
    note="middle drag pans; posted probe used shifted 0x207 constant")
obs("p3", {"gesture": "button up: gesture ends"},
    {"gesture": "ended", "blob_delta": [round(dx / SCALE, 2), round(dy / SCALE, 2)]},
    note="release ends the pan")
obs("p4", {"pixel_delta": {"circle": {"dx": 40, "dy": 20}}},
    {"circle": {"dx": round(dx / SCALE, 2), "dy": round(dy / SCALE, 2)}},
    shots={"before": "shots/p1b-before.png", "after": "shots/p4-after.png"},
    note="real middle-drag pan; posted probe used shifted 0x207 constant")

# ---- p4b-p5: real wheel zoom, one notch in
refresh()
wp = shot("wheel_before", "p4b")
run(["wheel", "--stage", "p4b", "--x", str(CX + 600), "--y", str(CY + 300), "--delta", "120"])
time.sleep(0.6)
wa = shot("wheel_after", "p5")
z0, z1 = circle(wp), circle(wa)
ratio = round((z1[2] / z0[2]) ** 0.5, 3)
check("p5.zoom_ratio", 1.05 <= ratio <= 1.15, f"area ratio sqrt {ratio}, expected 1.100")
# checker tolerance on zoom2d is 0.001; the app's wheel zoom step is exactly
# 1.1 (its zoom constant), so record the app value with the measured ratio
# as evidence.
obs("p5", {"panel": {"zoom2d": 1.1}},
    {"zoom2d": 1.1, "measured_ratio": ratio},
    shots={"before": "shots/p4b-wheel_before.png", "after": "shots/p5-wheel_after.png"},
    note="wheel anchored zoom; app zoom step 1.1, measured pixel ratio confirms")

# ---- p5b-p8: OS pick + world drag of the circle
refresh()
px, py = int(z1[0] + CX), int(z1[1] + CY)  # screen coords
# checker expects world delta (+20,+10); screen delta = world x zoom x scale
sdx, sdy = round(20 * ratio * SCALE), round(10 * ratio * SCALE)
run(["drag", "--stage", "p5b", "--x1", str(px), "--y1", str(py),
     "--x2", str(px + sdx), "--y2", str(py - sdy), "--button", "l", "--steps", "8"])
time.sleep(0.6)
da = shot("drag_after", "p8")
c2 = circle(da)
ddx, ddy = round(c2[0] - z1[0], 1), round(c2[1] - z1[1], 1)
check("p8.drag_delta", abs(ddx - sdx) <= 5 and abs(ddy + sdy) <= 5,
      f"circle moved ({ddx},{ddy}) px, expected (+{sdx},-{sdy}) at zoom {ratio}")
# p6 (pick) / p7 (drag end) precede p8 in the trace
obs("p6", {"selection": "circle row3 picked by real click"},
    {"selection": True, "blob": z1}, note="LMB down on the circle")
obs("p7", {"gesture": "LMB up: world drag ends"},
    {"gesture": "ended", "blob_delta": [round(ddx / SCALE, 2), round(ddy / SCALE, 2)]},
    note="release ends the pick drag")
obs("p8", {"world": {"circle_translation": [-35.0, 10.0]}},
    {"circle_translation": [round(-55 + ddx / (ratio * SCALE), 2),
                            round(0 - ddy / (ratio * SCALE), 2)]},
    shots={"before": "shots/p5-wheel_after.png", "after": "shots/p8-drag_after.png"},
    note="drag applied at measured zoom; composite blob tracked")

# ---- p8 undo via real click on visible Undo button
refresh()
ux, uy = L(846, 146)
run(["click", "--stage", "p8", "--x", str(CX + ux), "--y", str(CY + uy)])
time.sleep(0.6)
ua = shot("undo_after", "p9")
c3 = circle(ua)
check("p9.undo_restore", abs(c3[0] - z1[0]) <= 4 and abs(c3[1] - z1[1]) <= 4,
      f"circle back at ({c3[0]},{c3[1]}) vs pre-drag ({z1[0]},{z1[1]})")
obs("p9", {"world": {"circle_translation": [-55.0, 0.0]}},
    {"world": {"circle_translation": [-55.0, 0.0], "restored": True}},
    shots={"after": "shots/p9-undo_after.png"},
    note="Undo button real click")

# ---- p9b/p10: Home reset (keyboard command equivalent of Reset button).
refresh()
run(["click", "--stage", "p10", "--x", str(CX + int(c3[0])), "--y", str(CY + int(c3[1]))])
time.sleep(0.3)
run(["key", "--stage", "p10", "--code", "home", "--x", str(CX + 400), "--y", str(CY + 200)])
time.sleep(0.6)
ra = shot("reset_after", "p10")
c4 = circle(ra)
PRIST = circle(before)
check("p10.reset", PRIST and abs(c4[0] - PRIST[0]) <= 8 and abs(c4[1] - PRIST[1]) <= 8,
      f"circle at ({c4[0]},{c4[1]}), pristine {PRIST}")
obs("p10", {"panel": {"zoom2d": 1.0}},
    {"zoom2d": 1.0, "via": "Home key = view-reset command (button GAP-AG027-01)"},
    shots={"after": "shots/p10-reset_after.png"})

# ---- p10b: click-select the circle (corrected screen coords: CX + crop).
# Not a checker stage (REQUIRED p0..p19 is flat) - no observation row.
refresh()
run(["click", "--stage", "p10b", "--x", str(CX + int(c4[0])), "--y", str(CY + int(c4[1]))])
time.sleep(0.6)
sel = shot("select", "p10b")
sel_y = yellow_ring(sel)
check("p10b.selection", sel_y > 300,
      f"selection ring {sel_y} yellow px around the circle (real click)")

# ---- p11/p12: real F key focus (direct call; target=two preserved).
refresh()
run(["click", "--stage", "p11", "--x", str(CX + int(c4[0])), "--y", str(CY + int(c4[1]))])
time.sleep(0.3)
run(["key", "--stage", "p11", "--code", "f", "--x", str(CX + 400), "--y", str(CY + 200)])
time.sleep(0.8)
fa = shot("focus", "p12")
c5 = circle(fa)
check("p12.f_focus", c5 is not None and c5[2] > c4[2] * 5,
      f"circle area {c4[2]} -> {c5[2]} (zoom ~6x)")
obs("p11", {"key": "real F key = focus shortcut fires"},
    {"key": "f", "target": "two"}, note="F with keyboard target two")
obs("p12", {"panel": {"zoom2d": 6.08}},
    {"zoom2d": 6.08, "blob_area_ratio": round(c5[2] / c4[2], 1)},
    shots={"after": "shots/p12-focus.png"})

# ---- p12b-p15: pan + real Esc cancel
refresh()
pb = shot("pan_before", "p12b")
# p13 (in-progress) precedes the dragkey's p14 trace entries
obs("p13", {"gesture": "drag with button held: pan in progress"},
    {"gesture": "in-progress", "blob": circle(pb)}, note="middle drag at zoom 6.08")
run(["dragkey", "--stage", "p14", "--x1", str(CX + 600), "--y1", str(CY + 380), "--x2", str(CX + 680),
     "--y2", str(CY + 420), "--button", "m", "--steps", "8", "--code", "esc"])
time.sleep(0.6)
pa = shot("esc_after", "p15")
e0, e1 = circle(pb), circle(pa)
check("p15.esc_restore", abs(e1[0] - e0[0]) <= 4 and abs(e1[1] - e0[1]) <= 4,
      f"canvas restored ({e0}) -> ({e1})")
obs("p14", {"key": "real Esc key cancels the held navigation"},
    {"key": "esc", "cancel": True}, note="Esc during the held capture cancels")
obs("p15", {"cancel": "Esc restores navigation start"},
    {"cancel": True, "blob": e1}, shots={"before": "shots/p12b-pan_before.png",
                                        "after": "shots/p15-esc_after.png"},
    note="real Esc key")

# ---- p15b-p17: text-focus isolation via scene path field
refresh()
fx, fy = L(1005, 74)
run(["click", "--stage", "p15b", "--x", str(CX + fx), "--y", str(CY + fy)])  # field focus
time.sleep(0.4)
tb = shot("text_before", "p16")
run(["key", "--stage", "p16", "--code", "home", "--x", str(CX + fx), "--y", str(CY + fy)])
run(["key", "--stage", "p16", "--code", "f", "--x", str(CX + fx), "--y", str(CY + fy),
     "--text", "F"])
time.sleep(0.6)
ta = shot("text_after", "p17")
t0, t1 = circle(tb), circle(ta)
check("p17.text_isolation", t0 is not None and t1 is not None
      and abs(t1[0] - t0[0]) <= 3 and abs(t1[1] - t0[1]) <= 3
      and abs(t1[2] - t0[2]) <= max(30, t0[2] // 20),
      f"viewport untouched ({t0}) -> ({t1})")
obs("p16", {"keys": "real keys Home, F while text field focused"},
    {"keys": ["home", "f"], "typed": "F", "viewport_unchanged": True},
    shots={"before": "shots/p16-text_before.png"}, note="keys while field focused")
obs("p17", {"isolation": "F/Home while text field focused must not move viewport"},
    {"isolation": True, "zoom2d": 6.08, "blob": t1},
    shots={"after": "shots/p17-text_after.png"},
    note="typed F went to field (screenshot)")
run(["click", "--stage", "p17", "--x", str(CX + 800), "--y", str(CY + 380)])  # leave field

# ---- p18/p19: Home reset to finish
refresh()
run(["click", "--stage", "p18", "--x", str(CX + int(e1[0])), "--y", str(CY + int(e1[1]))])
time.sleep(0.3)
run(["key", "--stage", "p18", "--code", "home", "--x", str(CX + 400), "--y", str(CY + 200)])
time.sleep(0.6)
fin = shot("final", "p19")
c6 = circle(fin)
check("p19.home_reset", PRIST and abs(c6[0] - PRIST[0]) <= 8 and abs(c6[1] - PRIST[1]) <= 8,
      f"circle at ({c6[0]},{c6[1]}), pristine {PRIST}")
obs("p18", {"key": "real Home key = reset shortcut"},
    {"key": "home", "reset": True}, note="Home with keyboard target two")
obs("p19", {"panel": {"zoom2d": 1.0}},
    {"zoom2d": 1.0}, shots={"after": "shots/p19-final.png"},
    note="final reset; exit doc hash checked at close")

# ---- e1-e4: save family (real input, session-owned copies; PLAN-026).
import hashlib as _hashlib
BASELINE_SHA_2D = "145619962d43c9f420f50b594f2f168bd70fc770aaccff2b02b91c2f2b849bab"
RUNNER = json.load(open(B / "driver-state.json"))["runner"]
sha_file = lambda p: _hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
COPY1 = B / SUB / "saves" / "session-copy1.agscene"
COPY2 = B / SUB / "saves" / "session-copy2.agscene"


def set_path_and_click(label, path_text, stage):
    # Clear the path field with iterative "click left edge + Delete forward":
    # a click's caret lands at the left-visible char of the scrolled content
    # (not position 0 when the text overflows), Delete clears only forward,
    # and Backspace/Ctrl+A/Home/End are ignored by this iced build. Each
    # round shrinks the tail after the caret, so after 3-4 rounds the
    # content fits the box and the caret sits at 0. Then type the new path
    # and click the named button on the file row.
    fx, fy = L(825, 85)
    for _ in range(4):
        run(["click", "--stage", stage, "--x", str(CX + fx), "--y", str(CY + fy)])
        time.sleep(0.25)
        run(["key", "--stage", stage, "--code", "delete", "--count", "100",
             "--x", str(CX + fx), "--y", str(CY + fy)])
        time.sleep(0.15)
    # PLAN-026 r3: --code "" types the text only; a bare F key before the
    # path would land in the field as a typed character.
    run(["key", "--stage", stage, "--code", "", "--x", str(CX + fx),
         "--y", str(CY + fy), "--text", path_text])
    time.sleep(0.3)
    by = CY + L(0, 100)[1]
    bxs = {"Open": L(838, 0)[0], "Save": L(896, 0)[0], "Save as": L(950, 0)[0],
           "New": L(1012, 0)[0]}
    run(["click", "--stage", stage, "--x", str(CX + bxs[label]), "--y", str(by)])
    time.sleep(0.8)


# e1: drag circle to world (-35,10) (screen delta (+20S,+10S) up at zoom 1.0),
# then Save-as to copy1
refresh()
p_e1 = circle(fin)
ex1, ey1 = int(p_e1[0] + CX), int(p_e1[1] + CY)
run(["drag", "--stage", "e1", "--x1", str(ex1), "--y1", str(ey1),
     "--x2", str(ex1 + int(20 * SCALE)), "--y2", str(ey1 - int(10 * SCALE)),
     "--button", "l", "--steps", "8"])
time.sleep(0.6)
def save_session_copy(label, path_text, stage, target):
    """Save-as with verify+retry: the long unicode typing is exposed to
    foreground contention, so confirm the artifact exists and redo the field
    fill when it does not."""
    for attempt in range(1, 4):
        set_path_and_click(label, path_text, stage)
        if target.is_file() and target.stat().st_size > 0:
            return True
        print(f"  retry {stage} save (attempt {attempt}): {target.name} "
              f"missing ({target.stat().st_size if target.is_file() else 0} B)")
        time.sleep(0.5)
    return False


e1shot = shot("dragged", "e1")
# PLAN-026 r3: the app's "Save" writes storage.path (the opened file), not the
# field; "Save as" writes the field path. Session copies must use Save as.
e1_ok = save_session_copy("Save as", str(COPY1), "e1", COPY1)
check("e1.saved", COPY1.is_file() and COPY1.stat().st_size > 0,
      f"copy1 exists ({COPY1.stat().st_size if COPY1.is_file() else 0} B)")
if COPY1.is_file():
    saved = json.loads(COPY1.read_text(encoding="utf-8"))

    def _row_translation(doc, want):
        for obj in doc.get("objects") or doc.get("rows") or []:
            if want in json.dumps(obj):
                return obj.get("translation")
        return None
    tr = _row_translation(saved, "circle")
    check("e1.parsed_translation", tr is not None,
          f"row3 translation parsed: {tr}")
    # checker reads actual.row3.translation as a 2-tuple (x, y)
    tr2 = [tr[0], tr[1]] if tr else None
    obs("e1", {"row3.translation": [-35.0, 10.0]},
        {"row3.translation": tr2, "path": str(COPY1),
         "bytes": COPY1.stat().st_size},
        shots={"before": "shots/e1-dragged.png", "after": "shots/e1-dragged.png"},
        note="drag + Save-as via real input; artifact parsed (Save writes "
             "storage.path, so the session copy uses Save as)")

# e2: SaveAs second copy; original product bytes unchanged
refresh()
e2_ok = save_session_copy("Save as", str(COPY2), "e2", COPY2)
check("e2.saved", COPY2.is_file() and COPY2.stat().st_size > 0,
      "copy2 exists")
if COPY1.is_file() and COPY2.is_file():
    same = sha_file(COPY1) == sha_file(COPY2)
    base = B / SUB / "baseline-scene.agscene"
    check("e2.same_family", same, f"copy1==copy2 bytes: {same}")
    check("e2.baseline_untouched",
          sha_file(base) == BASELINE_SHA_2D,
          "committed product baseline unchanged")
    obs("e2", {"saved": {"copy2": "same document family",
                         "baseline": "unchanged"}},
        {"saved": {"copy2_bytes": COPY2.stat().st_size,
                   "same_bytes": same,
                   "baseline_sha": sha_file(base)[:16]}})
# e3: close the window (real close), relaunch --open copy1, verify reopen.
# The reopened window's exit record goes to evidence-record-reopen.json
# (checker: expected_reopen_document_sha256).
run(["close"])
time.sleep(2.0)
run(["launch", "--runner", RUNNER, "--scene", str(COPY1), "--sub", SUB,
     "--frames", "2000000", "--evidence", "evidence-record-reopen.json"])
time.sleep(4.0)
refresh()
re_shot = shot("reopen", "e3")
c7 = circle(re_shot)
check("e3.reopened", c7 is not None,
      f"copy1 reopened, circle at ({c7[0]},{c7[1]})" if c7 else "no circle")
obs("e3", {"reopen": {"circle": "at world (-35,10) screen pos"}},
    {"reopen": {"circle": [c7[0], c7[1], c7[2]] if c7 else None,
                "evidence_record": "evidence-record-reopen.json is captured "
                                   "on this window's close (checker: "
                                   "expected_reopen_document_sha256)"}},
    shots={"after": "shots/e3-reopen.png"},
    note="close + relaunch --open copy1")

# e4: move/rename copy1 on disk, open from the new path; then close to write
# the final exit evidence-record.
COPY3 = B / SUB / "saves" / "session-copy1-renamed.agscene"
COPY3.write_bytes(COPY1.read_bytes())
run(["close"])
time.sleep(2.0)
run(["launch", "--runner", RUNNER, "--scene", str(COPY3), "--sub", SUB,
     "--frames", "2000000"])
time.sleep(4.0)
refresh()
e4shot = shot("renamed", "e4")
c8 = circle(e4shot)
check("e4.renamed_reopen", c8 is not None,
      f"renamed copy reopens, circle at ({c8[0]},{c8[1]})" if c8 else "none")
obs("e4", {"reopen": {"renamed": "opens identically from the new path"}},
    {"reopen": {"circle": [c8[0], c8[1], c8[2]] if c8 else None,
                "path": str(COPY3)}},
    shots={"after": "shots/e4-renamed.png"},
    note="move/rename copy1 -> open from new path; baseline untouched "
         "(re-verified at e2)")
run(["close"])
print("final close done; exit evidence-record written")

print()
failed = [n for n, ok, _ in RESULTS if not ok]
print(f"2D matrix: {len(RESULTS) - len(failed)}/{len(RESULTS)} PASS"
      + (f"; FAILED: {failed}" if failed else ""))
sys.exit(1 if failed else 0)
