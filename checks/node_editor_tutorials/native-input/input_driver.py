#!/usr/bin/env python3
"""AGE M1 editor native-stage real-OS input driver (PLAN-027 permanent tool).

Real input channel for the native-stages.md recipe: every action goes
through user32 SendInput (the OS input stack), never window-message
posting. Requires an interactive desktop session without input-hook hosts
(ToDesk and similar remote clients filter third-party injection); run it
from the interactive session via session_broker.py.

Real OS input only: every action goes through user32 SendInput (the OS input
stack), never window-message posting. Every action appends one trace.jsonl
entry {ts, stage, action, kind, detail, channel:"native-os"} and can capture
physical-pixel screenshots. State persists in <bundle>/driver-state.json.

Usage (one action per invocation, coordinates in physical screen pixels):
  native_driver.py launch --runner EXE --scene PATH --bundle DIR [--frames N]
  native_driver.py rect                          # refresh window rect
  native_driver.py shot  --stage S --tag T [--full]
  native_driver.py click --stage S --x X --y Y [--button l|m|r] [--count N]
  native_driver.py drag  --stage S --x1 X --y1 Y --x2 X --y2 Y
                         [--button l|m|r] [--steps N]
  native_driver.py wheel --stage S --x X --y Y --delta +-120
  native_driver.py key   --stage S --code f|esc|home|p [--text chars]
  native_driver.py observe --stage S --json '{"actual":...,"observer":...}'
  native_driver.py close                          # WM_CLOSE, wait exit
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import json
import pathlib
import subprocess
import sys
import time

u = ctypes.windll.user32
u.SetProcessDPIAware()
SCREEN_W, SCREEN_H = u.GetSystemMetrics(0), u.GetSystemMetrics(1)

MOUSEEVENTF = {"move": 0x0001, "abs": 0x8000, "ldown": 0x0002, "lup": 0x0004,
               "rdown": 0x0008, "rup": 0x0010, "mdown": 0x0020, "mup": 0x0040,
               "wheel": 0x0800}
BTN = {"l": ("ldown", "lup"), "m": ("mdown", "mup"), "r": ("rdown", "rup")}
SCAN = {"f": 0x21, "esc": 0x01, "home": 0x47, "p": 0x19, "backspace": 0x0E}
VK = {"f": 0x46, "esc": 0x1B, "home": 0x24, "p": 0x50, "a": 0x41,
      "backspace": 0x08, "delete": 0x2E, "end": 0x23}
INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
KEYEVENTF_SCANCODE, KEYEVENTF_KEYUP = 0x0008, 0x0002


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.POINTER(wt.ULONG))]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.POINTER(wt.ULONG))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]


def send_mouse(flags: int, x: int | None = None, y: int | None = None,
               data: int = 0) -> None:
    inp = INPUT(type=INPUT_MOUSE)
    inp.mi.dwFlags = flags | (MOUSEEVENTF["abs"] if x is not None else 0)
    if x is not None:
        inp.mi.dx = int(x * 65536 / SCREEN_W)
        inp.mi.dy = int(y * 65536 / SCREEN_H)
    inp.mi.mouseData = data
    if not u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)):
        raise SystemExit("SendInput(mouse) failed")


KEYEVENTF_EXTENDEDKEY = 0x0001
EXTENDED_SCANS = {"home": 0x47}


def send_vk(vk: int, up: bool = False) -> None:
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki.wVk = vk
    inp.ki.dwFlags = KEYEVENTF_KEYUP if up else 0
    if not u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)):
        raise SystemExit("SendInput(vk) failed")


def send_key(scan: int, up: bool = False, ext: bool = False) -> None:
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki.wScan = scan
    inp.ki.dwFlags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0)
    if ext or scan in (0x47,) and not up:
        pass
    if ext:
        inp.ki.dwFlags |= KEYEVENTF_EXTENDEDKEY
    if not u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)):
        raise SystemExit("SendInput(key) failed")



def ensure_foreground(st: dict) -> bool:
    """Real-input precondition: our window must own the keyboard focus.

    Returns True if focus was already correct; re-foregrounds (Alt-tap +
    AttachThreadInput + SetForegroundWindow, the same window-management tier
    as the original probe's focus_window) with up to 3 attempts.
    """
    hwnd = st["hwnd"]
    for _ in range(3):
        if u.GetForegroundWindow() == hwnd:
            return True
        fg = u.GetForegroundWindow()
        fg_thread = wt.DWORD(0)
        u.GetWindowThreadProcessId(fg, ctypes.byref(fg_thread))
        my_thread = ctypes.windll.kernel32.GetCurrentThreadId()
        u.keybd_event(0x12, 0, 0, 0)
        time.sleep(0.04)
        attached = False
        if fg_thread.value and fg_thread.value != my_thread:
            attached = bool(u.AttachThreadInput(my_thread, fg_thread.value, True))
        u.SetForegroundWindow(hwnd)
        if attached:
            u.AttachThreadInput(my_thread, fg_thread.value, False)
        u.keybd_event(0x12, 0, 2, 0)
        time.sleep(0.7)
        if u.GetForegroundWindow() == hwnd:
            return False
    raise SystemExit("could not bring editor window to foreground; aborting action")


u.WindowFromPoint.argtypes = [wt.POINT]
u.WindowFromPoint.restype = wt.HWND


def ensure_on_top(st: dict, x: int, y: int) -> None:
    """The physical click/point must land on OUR window, not an overlap."""
    hwnd = st["hwnd"]
    top = u.WindowFromPoint(wt.POINT(int(x), int(y)))
    if top == hwnd:
        return
    u.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002)  # raise topmost
    time.sleep(0.4)
    top = u.WindowFromPoint(wt.POINT(int(x), int(y)))
    if top != hwnd:
        raise SystemExit(f"point ({x},{y}) still covered by another window; aborting")


def state_load(bundle: pathlib.Path) -> dict:
    return json.loads((bundle / "driver-state.json").read_text(encoding="utf-8"))


def state_save(bundle: pathlib.Path, st: dict) -> None:
    (bundle / "driver-state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")


def trace(bundle: pathlib.Path, stage: str, action: str, kind: str,
          detail: dict) -> None:
    # PLAN-026 r4: checker reads bundle/<sub>/trace.jsonl; keep the legacy
    # bundle-root copy for backward compatibility with earlier sessions.
    sub = ""
    try:
        sub = state_load(bundle).get("sub") or ""
    except Exception:
        pass
    with (bundle / sub / "trace.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": round(time.time(), 3), "stage": stage,
                            "action": action, "kind": kind,
                            "channel": "native-os", **detail}) + "\n")
    with (bundle / "trace.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": round(time.time(), 3), "stage": stage,
                            "action": action, "kind": kind,
                            "channel": "native-os", **detail}) + "\n")


def shot(bundle: pathlib.Path, sub: str, stage: str, tag: str) -> str:
    from PIL import ImageGrab
    rel = f"shots/{stage}-{tag}.png"
    ImageGrab.grab().save(bundle / sub / rel)
    return rel


def find_window(pid: int) -> int:
    result = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(hwnd, _l):
        pid_out = wt.DWORD(0)
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_out))
        if pid_out.value == pid and u.IsWindowVisible(hwnd):
            length = u.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(length + 1)
            u.GetWindowTextW(hwnd, buf, length + 1)
            result.append((hwnd, buf.value))
        return True

    u.EnumWindows(cb, 0)
    if not result:
        raise SystemExit(f"no visible window for pid {pid}")
    return result[0][0]


def window_rect(hwnd: int) -> list[int]:
    r = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    return [r.left, r.top, r.right, r.bottom]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--runner"); ap.add_argument("--scene"); ap.add_argument("--bundle")
    ap.add_argument("--sub", default="")          # session subdir (g04-2d/g04-3d)
    ap.add_argument("--frames", type=int, default=300000)
    ap.add_argument("--stage", default="na"); ap.add_argument("--tag", default="na")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--x", type=int); ap.add_argument("--y", type=int)
    ap.add_argument("--x1", type=int); ap.add_argument("--y1", type=int)
    ap.add_argument("--x2", type=int); ap.add_argument("--y2", type=int)
    ap.add_argument("--button", default="l")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--delta", type=int, default=120)
    ap.add_argument("--code", default="f")
    ap.add_argument("--text", default="")
    ap.add_argument("--json", default="{}")
    ap.add_argument("--evidence", default="evidence-record.json")
    a = ap.parse_args()

    if a.cmd == "launch":
        bundle = pathlib.Path(a.bundle)
        (bundle / a.sub).mkdir(parents=True, exist_ok=True)
        (bundle / a.sub / "shots").mkdir(exist_ok=True)
        (bundle / a.sub / "saves").mkdir(exist_ok=True)
        log = open(bundle / a.sub / "runner-stdouterr.log", "ab")
        proc = subprocess.Popen([a.runner, "--open", a.scene,
                                 "--evidence-record",
                                 str((bundle / a.sub / a.evidence).resolve()),
                                 "--report", str((bundle / a.sub / "report.json").resolve()),
                                 "--frames", str(a.frames)],
                                stdout=log, stderr=log)
        time.sleep(6.0)
        hwnd = find_window(proc.pid)
        st = {"pid": proc.pid, "hwnd": hwnd, "rect": window_rect(hwnd),
              "screen": [SCREEN_W, SCREEN_H], "runner": a.runner, "scene": a.scene,
              "sub": a.sub, "frames": a.frames}
        state_save(bundle, st)
        print(json.dumps({"pid": proc.pid, "hwnd": hwnd, "rect": st["rect"],
                          "title_len_set": True}))
        return 0

    st = state_load(pathlib.Path(a.bundle))
    bundle = pathlib.Path(a.bundle)
    sub = st["sub"]

    if a.cmd == "rect":
        st["rect"] = window_rect(st["hwnd"])
        state_save(bundle, st)
        print(json.dumps(st["rect"]))
        return 0

    if a.cmd == "shot":
        rel = shot(bundle, sub, a.stage, a.tag)
        trace(bundle, a.stage, "screenshot", "shot", {"tag": a.tag, "path": rel})
        print(rel)
        return 0

    if a.cmd == "click":
        if not ensure_foreground(st):
            trace(bundle, a.stage, "refocus-before-action", "focus", {})
        ensure_on_top(st, a.x, a.y)
        btn = BTN[a.button]
        for i in range(a.count):
            send_mouse(MOUSEEVENTF["move"], a.x, a.y)
            time.sleep(0.05)
            send_mouse(MOUSEEVENTF[btn[0]])
            time.sleep(0.06)
            send_mouse(MOUSEEVENTF[btn[1]])
            time.sleep(0.12)
        trace(bundle, a.stage, f"click-{a.button}", "mouse",
              {"x": a.x, "y": a.y, "count": a.count})
        print("clicked")
        return 0

    if a.cmd == "drag":
        if not ensure_foreground(st):
            trace(bundle, a.stage, "refocus-before-action", "focus", {})
        ensure_on_top(st, a.x1, a.y1)
        ensure_on_top(st, a.x2, a.y2)
        btn = BTN[a.button]
        send_mouse(MOUSEEVENTF["move"], a.x1, a.y1)
        time.sleep(0.08)
        send_mouse(MOUSEEVENTF[btn[0]])
        time.sleep(0.10)
        for i in range(1, a.steps + 1):
            # float interpolation so the final step lands EXACTLY on (x2, y2)
            x = round(a.x1 + (a.x2 - a.x1) * i / a.steps)
            y = round(a.y1 + (a.y2 - a.y1) * i / a.steps)
            send_mouse(MOUSEEVENTF["move"], x, y)
            time.sleep(0.035)
        time.sleep(0.10)
        send_mouse(MOUSEEVENTF[btn[1]])
        trace(bundle, a.stage, f"drag-{a.button}", "mouse",
              {"from": [a.x1, a.y1], "to": [a.x2, a.y2], "steps": a.steps})
        print("dragged")
        return 0

    if a.cmd == "hotkey":
        # PLAN-026: modifier+key combo (ctrl+a / ctrl+s ...) via real input.
        if not ensure_foreground(st):
            trace(bundle, a.stage, "refocus-before-action", "focus", {})
        if a.x is not None and a.y is not None:
            ensure_on_top(st, a.x, a.y)
            send_mouse(MOUSEEVENTF["move"], a.x, a.y)
            time.sleep(0.08)
        mod = a.button or "ctrl"
        # PLAN-026 r3: modifier must be wVk (scan-code modifiers do not reach
        # winit; a bare 'a' then lands as a typed character instead of
        # Ctrl+A select-all).
        mvk = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10}[mod]
        send_vk(mvk)
        time.sleep(0.04)
        vk = VK.get(a.code)
        if vk is not None:
            send_vk(vk); time.sleep(0.05); send_vk(vk, up=True)
        else:
            send_key(SCAN[a.code]); time.sleep(0.05); send_key(SCAN[a.code], up=True)
        time.sleep(0.04)
        send_vk(mvk, up=True)
        trace(bundle, a.stage, f"hotkey-{mod}-{a.code}", "key",
              {"mod": mod, "code": a.code})
        print("hotkeyed")
        return 0

    if a.cmd == "wheel":
        if not ensure_foreground(st):
            trace(bundle, a.stage, "refocus-before-action", "focus", {})
        ensure_on_top(st, a.x, a.y)
        send_mouse(MOUSEEVENTF["move"], a.x, a.y)
        time.sleep(0.08)
        send_mouse(MOUSEEVENTF["wheel"], data=a.delta)
        time.sleep(0.2)
        trace(bundle, a.stage, "wheel", "wheel",
              {"x": a.x, "y": a.y, "delta": a.delta})
        print("wheeled")
        return 0

    if a.cmd == "dragkey":
        # PLAN-026: press button -> move -> send key WHILE HELD -> release
        # (runbook p13/p14: Esc must land during the held navigation capture).
        if not ensure_foreground(st):
            trace(bundle, a.stage, "refocus-before-action", "focus", {})
        ensure_on_top(st, a.x1, a.y1)
        ensure_on_top(st, a.x2, a.y2)
        btn = BTN[a.button]
        send_mouse(MOUSEEVENTF["move"], a.x1, a.y1)
        time.sleep(0.08)
        send_mouse(MOUSEEVENTF[btn[0]])
        time.sleep(0.10)
        for i in range(1, a.steps + 1):
            # float interpolation so the final step lands EXACTLY on (x2, y2)
            x = round(a.x1 + (a.x2 - a.x1) * i / a.steps)
            y = round(a.y1 + (a.y2 - a.y1) * i / a.steps)
            send_mouse(MOUSEEVENTF["move"], x, y)
            time.sleep(0.035)
        if a.code:
            ensure_on_top(st, a.x2, a.y2)
            vk = VK.get(a.code)
            if vk is not None:
                send_vk(vk); time.sleep(0.05); send_vk(vk, up=True)
            else:
                send_key(SCAN[a.code]); time.sleep(0.05); send_key(SCAN[a.code], up=True)
            trace(bundle, a.stage, f"key-{a.code}-held", "key", {"scan": SCAN[a.code]})
        time.sleep(0.10)
        send_mouse(MOUSEEVENTF[btn[1]])
        trace(bundle, a.stage, f"dragkey-{a.button}", "mouse",
              {"from": [a.x1, a.y1], "to": [a.x2, a.y2], "steps": a.steps,
               "key": a.code})
        print("dragkeyed")
        return 0

    if a.cmd == "key":
        if not ensure_foreground(st):
            trace(bundle, a.stage, "refocus-before-action", "focus", {})
        if a.x is not None and a.y is not None:
            ensure_on_top(st, a.x, a.y)
            send_mouse(MOUSEEVENTF["move"], a.x, a.y)
            time.sleep(0.15)
        else:
            r = st["rect"]
            ensure_on_top(st, (r[0] + r[2]) // 2, (r[1] + r[3]) // 2)
        vk = VK.get(a.code) if a.code else None
        if vk is not None:
            # PLAN-026 r3: scan-code injection (even with EXTENDEDKEY) does not
            # reach winit on this candidate; wVk injection does (dragkey Esc).
            for _ in range(max(1, a.count)):
                send_vk(vk)
                time.sleep(0.03)
                send_vk(vk, up=True)
                time.sleep(0.03)
            scan = 0
        elif a.code:
            scan = SCAN[a.code]
            for _ in range(max(1, a.count)):
                send_key(scan)
                time.sleep(0.03)
                send_key(scan, up=True)
                time.sleep(0.03)
        else:
            # PLAN-026 r3: --code "" types the text only (no leading key).
            scan = 0
        for ch in a.text:
            if ord(ch) > 126:
                continue
            inp = INPUT(type=INPUT_KEYBOARD)
            inp.ki.wScan = ord(ch)
            inp.ki.dwFlags = 0x0004  # KEYEVENTF_UNICODE
            if not u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)):
                raise SystemExit(f"unicode send failed for {ch!r}")
            time.sleep(0.02)
            inp.ki.dwFlags = 0x0004 | 0x0002
            u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
            time.sleep(0.03)
        trace(bundle, a.stage, f"key-{a.code}", "key",
              {"scan": scan, "typed": a.text})
        print("keyed")
        return 0

    if a.cmd == "observe":
        obs_path = bundle / sub / "observations.json"
        obs = json.loads(obs_path.read_text(encoding="utf-8")) if obs_path.exists() else {}
        stages = obs.setdefault("stages", {})
        row = stages.setdefault(a.stage, {})
        row.update(json.loads(a.json))
        obs_path.write_text(json.dumps(obs, indent=1), encoding="utf-8")
        trace(bundle, a.stage, "observe", "observe", {"keys": sorted(json.loads(a.json))})
        print("observed")
        return 0

    if a.cmd == "close":
        u.PostMessageW(st["hwnd"], 0x0010, 0, 0)  # WM_CLOSE: the app's own path
        k32 = ctypes.WinDLL("kernel32")
        SYNCHRONIZE = 0x00100000
        h = k32.OpenProcess(SYNCHRONIZE, False, st["pid"])
        alive = False
        if h:
            for _ in range(120):
                time.sleep(0.5)
                if k32.WaitForSingleObject(h, 0) == 0:
                    break
            alive = k32.WaitForSingleObject(h, 0) != 0
            k32.CloseHandle(h)
        trace(bundle, "exit", "close-window", "close", {"alive_after": alive})
        print(json.dumps({"alive_after_60s": alive}))
        return 0

    raise SystemExit(f"unknown cmd {a.cmd}")


if __name__ == "__main__":
    sys.exit(main())
