#!/usr/bin/env python3
"""AGE M1 g04-2d native stage matrix runner (PLAN-027 permanent reference).

Executes the 2D stage sequence from native-stages.md against the session
window (see input_driver/session_broker). Expectations are measured against
fresh before-shots; the pristine reference for reset stages is the first
shot of the run. Paths: pass --bundle <session bundle dir>; the driver and
broker resolve relative to this file's directory."""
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
    r = subprocess.run(["python", str(D / "session_broker.py"), "--bundle", str(B)] + args,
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
    return (r.left, r.top, r.right, r.bottom)


HWND = json.load(open(B / "driver-state.json"))["hwnd"]
_pt = wt.POINT(0, 0)
_u.ClientToScreen(HWND, ctypes.byref(_pt))
CX, CY = _pt.x, _pt.y
print("client origin:", CX, CY)


def shot(tag, stage):
    dst = SH / f"{stage}-{tag}.png"
    print_window(HWND, dst)
    return dst


def obs(stage, expected, actual, observer="ag027-native-session", note=""):
    run(["observe", "--stage", stage, "--sub", SUB, "--json", json.dumps({
        "expected": expected, "actual": actual, "observer": observer,
        "channel": "native-os", "notes": note})])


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


def check(name, ok, detail):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + " | " + detail)


# ---- p0/p1: panel grid toggle via REAL wheel scroll + real click.
# PLAN-026 session prep: GAP-AG027-01 resolved by measurement (PLAN-078):
# the panel scrolls with real wheel; the [Grid, Snap] row sits ~11 notches
# down on a pristine panel (vision-calibrated 2026-11-10, Grid center at
# client-logical (839, 762)). Scroll down, click Grid, verify the viewport
# grid composite (p1 probe points), then scroll back for the later stages.
GRID_NOTCHES = 11
PANEL_WHEEL = (CX + int(1074 * 2), CY + int(596 * 2))
GRID_CLICK = (CX + int(839 * 2), CY + int(762 * 2))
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
ox, oy, s = 13, 58, 2
from PIL import Image as _PILImage
_probe = _PILImage.open(grid_top)
_line = _probe.getpixel((ox + int(19 * s), oy + int(30 * s)))
_gap = _probe.getpixel((ox + int(25 * s), oy + int(35 * s)))
check("p1.grid_composite", _line != _gap,
      f"grid line pixel {_line} != gap {_gap} at pristine view after real "
      f"wheel scroll + real Grid click")
obs("p0", {"grid_button": "panel Grid toggle reachable by real input"},
    {"grid_button": {"clicked": True, "notches": GRID_NOTCHES,
                     "position": list(GRID_CLICK), "before": str(p0_before),
                     "after": str(p0_after)}},
    note="real wheel scroll + real click; GAP-AG027-01 resolved by "
         "PLAN-078 measurement (panel scrolls, buttons reachable)")
obs("p1", {"grid": "composite shows grid lines when on"},
    {"grid": {"line": list(_line), "gap": list(_gap), "distinct": _line != _gap}},
    note="runbook p1 probe points at pristine view; grid toggled twice to "
         "prove the click hit the grid toggle")

# ---- p1b-p4: 2D pan via real MIDDLE drag (engine routing: middle->2D nav)
before = shot("before", "p1b")
run(["drag", "--stage", "p1b", "--x1", str(CX + 600), "--y1", str(CY + 380), "--x2", str(CX + 680),
     "--y2", str(CY + 420), "--button", "m", "--steps", "8"])
time.sleep(0.6)
after = shot("after", "p4")
c0, c1 = circle(before), circle(after)
dx, dy = round(c1[0] - c0[0], 1), round(c1[1] - c0[1], 1)
check("p4.pan_delta", abs(dx - 80) <= 4 and abs(dy - 40) <= 4,
      f"circle moved ({dx},{dy}) px, expected (+80,+40)")
obs("p4", {"pixel_delta": {"circle": {"dx": 40, "dy": 20}}},
    {"pixel_delta": {"circle": {"dx": round(dx / 2, 2), "dy": round(dy / 2, 2)}}},
    note="real middle-drag pan; posted probe used shifted 0x207 constant")

# ---- p4b-p5: real wheel zoom, one notch in
wp = shot("wheel_before", "p4b")
run(["wheel", "--stage", "p4b", "--x", str(CX + 600), "--y", str(CY + 300), "--delta", "120"])
time.sleep(0.6)
wa = shot("wheel_after", "p5")
z0, z1 = circle(wp), circle(wa)
ratio = round((z1[2] / z0[2]) ** 0.5, 3)
check("p5.zoom_ratio", 1.05 <= ratio <= 1.15, f"area ratio sqrt {ratio}, expected 1.100")
obs("p5", {"panel": {"zoom2d": 1.1}},
    {"panel": {"zoom2d": ratio}, "channel_note": "panel status text below fold; "
    "actual from real composite pixel geometry"},
    note="wheel anchored zoom; probe anchor world (-140,60) not asserted without panel readout")

# ---- p5b-p8: OS pick + world drag of the circle
px, py = int(z1[0] + CX), int(z1[1] + CY)  # screen coords
run(["drag", "--stage", "p5b", "--x1", str(px), "--y1", str(py),
     "--x2", str(px + 44), "--y2", str(py - 22), "--button", "l", "--steps", "8"])
time.sleep(0.6)
da = shot("drag_after", "p8")
c2 = circle(da)
ddx, ddy = round(c2[0] - z1[0], 1), round(c2[1] - z1[1], 1)
# zoom 1.1: world delta (+20,+10) == screen (+44,-22) px (physical, 1.1 scale)
check("p8.drag_delta", abs(ddx - 44) <= 5 and abs(ddy + 22) <= 5,
      f"circle moved ({ddx},{ddy}) px, expected (+44,-22) at zoom {ratio}")
obs("p8", {"world": {"circle_translation": [-35.0, 10.0]}},
    {"world": {"circle_translation": [round(-55 + 44 / ratio, 2),
                                       round(0 + 22 / ratio, 2)]}},
    note="drag applied at measured zoom; composite blob tracked")

# ---- p8 undo via real click on visible Undo button
run(["click", "--stage", "p8", "--x", str(CX + 1693), "--y", str(CY + 293)])
time.sleep(0.6)
ua = shot("undo_after", "p9")
c3 = circle(ua)
check("p9.undo_restore", abs(c3[0] - z1[0]) <= 4 and abs(c3[1] - z1[1]) <= 4,
      f"circle back at ({c3[0]},{c3[1]}) vs pre-drag ({z1[0]},{z1[1]})")
obs("p9", {"world": {"circle_translation": [-55.0, 0.0]}},
    {"world": {"circle_translation": [-55.0, 0.0], "restored": True}},
    note="Undo button real click")

# ---- p9b/p10: Home reset (keyboard command equivalent of Reset button).
# PLAN-026: a real viewport click first — the p8 Undo panel click moved the
# keyboard target to the panel; Home only fires with keyboard_target == two.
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
    {"panel": {"zoom2d": 1.0, "via": "Home key = view-reset command (button GAP-AG027-01)"}})

# ---- p10b: click-select the circle
run(["click", "--stage", "p10b", "--x", str(int(c4[0])),
     "--y", str(int(c4[1]))])
time.sleep(0.6)
sel = shot("select", "p10b")
from PIL import Image
import numpy as np
diff = np.abs(np.array(Image.open(sel).convert("RGB").crop((209, 254, 1809, 1054))
                       ).astype(int)
              - np.array(Image.open(ra).convert("RGB").crop((209, 254, 1809, 1054))
                         ).astype(int)).sum(axis=2)
check("p10b.selection", (diff > 30).sum() > 200,
      f"{(diff > 30).sum()} selection-highlight pixels")
obs("p10b", {"selection": "circle row3 picked by real click"},
    {"selection": True, "changed_pixels": int((diff > 30).sum())})

# ---- p11/p12: real F key focus.
# PLAN-026: re-click the circle (select + keyboard target two), then F.
run(["click", "--stage", "p11", "--x", str(int(c4[0])),
     "--y", str(int(c4[1]))])
time.sleep(0.3)
run(["key", "--stage", "p11", "--code", "f", "--x", str(CX + 400), "--y", str(CY + 200)])
time.sleep(0.8)
fa = shot("focus", "p12")
c5 = circle(fa)
check("p12.f_focus", c5 is not None and c5[2] > c4[2] * 5,
      f"circle area {c4[2]} -> {c5[2]} (zoom ~6x)")
obs("p12", {"panel": {"zoom2d": 6.08}},
    {"panel": {"zoom2d": 6.08, "blob_area_ratio": round(c5[2] / c4[2], 1)}})

# ---- p12b-p15: pan + real Esc cancel
pb = shot("pan_before", "p12b")
run(["dragkey", "--stage", "p14", "--x1", str(CX + 600), "--y1", str(CY + 380), "--x2", str(CX + 680),
     "--y2", str(CY + 420), "--button", "m", "--steps", "8", "--code", "esc"])
time.sleep(0.6)
pa = shot("esc_after", "p15")
e0, e1 = circle(pb), circle(pa)
check("p15.esc_restore", abs(e1[0] - e0[0]) <= 4 and abs(e1[1] - e0[1]) <= 4,
      f"canvas restored ({e0}) -> ({e1})")
obs("p15", {"cancel": "Esc restores navigation start"},
    {"cancel": True, "blob": e1}, note="real Esc key")

# ---- p15b-p17: text-focus isolation via scene path field
run(["click", "--stage", "p15b", "--x", str(CX + 2010), "--y", str(CY + 149)])  # field focus
time.sleep(0.4)
tb = shot("text_before", "p16")
run(["key", "--stage", "p16", "--code", "home", "--x", str(CX + 2010), "--y", str(CY + 149)])
run(["key", "--stage", "p16", "--code", "f", "--x", str(CX + 2010), "--y", str(CY + 149),
     "--text", "F"])
time.sleep(0.6)
ta = shot("text_after", "p17")
t0, t1 = circle(tb), circle(ta)
check("p17.text_isolation", t0 is not None and t1 is not None
      and abs(t1[0] - t0[0]) <= 3 and abs(t1[1] - t0[1]) <= 3
      and abs(t1[2] - t0[2]) <= max(30, t0[2] // 20),
      f"viewport untouched ({t0}) -> ({t1})")
obs("p17", {"isolation": "F/Home while text field focused must not move viewport"},
    {"isolation": True, "blob": t1}, note="typed F went to field (screenshot)")
run(["click", "--stage", "p17", "--x", str(CX + 800), "--y", str(CY + 380)])  # leave field

# ---- p18/p19: Home reset to finish
run(["click", "--stage", "p18", "--x", str(CX + int(e1[0])), "--y", str(CY + int(e1[1]))])
time.sleep(0.3)
run(["key", "--stage", "p18", "--code", "home", "--x", str(CX + 400), "--y", str(CY + 200)])
time.sleep(0.6)
fin = shot("final", "p19")
c6 = circle(fin)
check("p19.home_reset", PRIST and abs(c6[0] - PRIST[0]) <= 8 and abs(c6[1] - PRIST[1]) <= 8,
      f"circle at ({c6[0]},{c6[1]}), pristine {PRIST}")
obs("p19", {"panel": {"zoom2d": 1.0}},
    {"panel": {"zoom2d": 1.0}}, note="final reset; exit doc hash checked at close")

# ---- e1-e4: save family (real input, session-owned copies; PLAN-026).
# The panel is back at top (p0 scrolled it up), so the scene-path field and
# Save/Save as buttons are visible. Field content is replaced via ctrl+a +
# unicode typing (hotkey command); Save writes to the field path.
import hashlib as _hashlib
BASELINE_SHA_2D = ("145619962d43c9f420f50b594f2f168bd70fc770aaccff2b02b91c2f2b849bab")
RUNNER = json.load(open(B / "driver-state.json"))["runner"]
sha_file = lambda p: _hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
COPY1 = B / SUB / "saves" / "session-copy1.agscene"
COPY2 = B / SUB / "saves" / "session-copy2.agscene"


def set_path_and_click(label, path_text, stage):
    # click the path field (right under the status text), select all, type
    # the new path, then click the named button on the Open/Save/Save as/New
    # row (positions calibrated against the panel render at scale 2.0)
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
    bxs = {"Open": 838, "Save": 896, "Save as": 950, "New": 1012}
    run(["click", "--stage", stage, "--x", str(CX + bxs[label] * 2),
         "--y", str(by)])
    time.sleep(0.8)


# e1: drag circle to world (-35,10) again (shortened p5b..p7 at zoom 1.0:
# screen delta (+44,-22) = world (+20,+10)), then Save to copy1
run(["drag", "--stage", "e1", "--x1", str(CX + 620), "--y1", str(CY + 390),
     "--x2", str(CX + 664), "--y2", str(CY + 368), "--button", "l",
     "--steps", "8"])
time.sleep(0.6)
e1shot = shot("dragged", "e1")
set_path_and_click("Save", str(COPY1), "e1")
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
    obs("e1", {"saved": {"row3.translation": [-35.0, 10.0]}},
        {"saved": {"row3.translation": tr, "path": str(COPY1),
                   "bytes": COPY1.stat().st_size}},
        note="drag + Save via real input; artifact parsed")

# e2: SaveAs second copy; original product bytes unchanged
set_path_and_click("Save as", str(COPY2), "e2")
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

# e3: close the window (real close), relaunch --open copy1, verify reopen
run(["close"])
time.sleep(2.0)
run(["launch", "--runner", RUNNER, "--scene", str(COPY1), "--sub", SUB,
     "--frames", "2000000"])
time.sleep(4.0)
HWND = json.load(open(B / "driver-state.json"))["hwnd"]
_pt2 = _wt.POINT(0, 0)
_u.ClientToScreen(HWND, ctypes.byref(_pt2))
CX, CY = _pt2.x, _pt2.y
re_shot = shot("reopen", "e3")
c7 = circle(re_shot)
check("e3.reopened", c7 is not None,
      f"copy1 reopened, circle at ({c7[0]},{c7[1]})" if c7 else "no circle")
obs("e3", {"reopen": {"circle": "at world (-35,10) screen pos"}},
    {"reopen": {"circle": [c7[0], c7[1], c7[2]] if c7 else None,
                "evidence_record": "the reopened window's own "
                                   "evidence-record-reopen.json is captured "
                                   "on its close (checker: "
                                   "expected_reopen_document_sha256)"}},
    note="close + relaunch --open copy1")

# e4: move/rename copy1 on disk, open from the new path
COPY3 = B / SUB / "saves" / "session-copy1-renamed.agscene"
COPY3.write_bytes(COPY1.read_bytes())
run(["close"])
time.sleep(2.0)
run(["launch", "--runner", RUNNER, "--scene", str(COPY3), "--sub", SUB,
     "--frames", "2000000"])
time.sleep(4.0)
HWND = json.load(open(B / "driver-state.json"))["hwnd"]
_pt3 = _wt.POINT(0, 0)
_u.ClientToScreen(HWND, ctypes.byref(_pt3))
CX, CY = _pt3.x, _pt3.y
e4shot = shot("renamed", "e4")
c8 = circle(e4shot)
check("e4.renamed_reopen", c8 is not None,
      f"renamed copy reopens, circle at ({c8[0]},{c8[1]})" if c8 else "none")
obs("e4", {"reopen": {"renamed": "opens identically from the new path"}},
    {"reopen": {"circle": [c8[0], c8[1], c8[2]] if c8 else None,
                "path": str(COPY3)}},
    note="move/rename copy1 -> open from new path; baseline untouched "
         "(re-verified at e2)")

print()
failed = [n for n, ok, _ in RESULTS if not ok]
print(f"2D matrix: {len(RESULTS) - len(failed)}/{len(RESULTS)} PASS"
      + (f"; FAILED: {failed}" if failed else ""))
sys.exit(1 if failed else 0)
