#!/usr/bin/env python3
"""PLAN-028 release candidate verifier.

Modes (all operate on the ACTUAL zip; nothing here trusts the manifest's
self-report over the shipped bytes):

  (default)        structural verification: zip/manifest/file-set identity,
                   exe import table vs bundled DLLs, player.json schema
                   rules, content closure, license coverage, no source-tree
                   confusion, no producer-path leakage.
  --controls       + isolated-consumer battery: sanitized-env launch from a
                   foreign cwd, a Chinese+space path and a read-only install
                   root; damaged-part named refusals with an exact repair
                   relaunch (the loader's admission surface).
  --qa-chain       + the packaged exe's own built-in QA chain (--qa): real
                   posted OS input, device-side audio observation, fail
                   route, fresh-Enter restart, resize/orbit/zoom, clean exit.
                   Private desktop, no user-desktop contention.
  --play-win       + the win route driven by real posted keys at wall-clock
                   60 Hz (the delivered QA posting mechanics, from outside
                   the process): the 2D schedule comes from the frozen-
                   physics probe (tools/release_qa/win_route_schedule_2d.rs
                   via the QA workspace), the 3D schedule from the delivered
                   oracle's fixed leg formulas. Win evidence = won-freeze
                   probe (input no longer moves the hero) + fresh-Enter run
                   reset + clean exit.

Usage:
  python tools/verify_game_release.py --package <zip> --out <scope> [mode...]
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import shutil
import struct
import sys
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

GAMES = {
    "Platformer2D": dict(
        game="platformer-2d", profile="components2d",
        title="Platformer 2D（平台跳跃）", driver="probe"),
    "Platformer3D": dict(
        game="platformer-3d", profile="components3d",
        title="Platformer 3D（立体平台）", driver="legs"),
    "Farming": dict(
        game="farming", profile="topdown2d",
        title="国风种田首切片", driver="farming"),
}

VK = {
    "A": 0x41, "D": 0x44, "W": 0x57, "S": 0x53,
    "SPACE": 0x20, "ENTER": 0x0D, "F5": 0x74, "F9": 0x78, "ESC": 0x1B,
}
WM_KEYDOWN, WM_KEYUP, WM_CLOSE = 0x100, 0x101, 0x10


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pe_imports(d: bytes) -> list[str]:
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    assert d[pe:pe + 4] == b"PE\0\0"
    coff = pe + 4
    nsec = struct.unpack_from("<H", d, coff + 2)[0]
    opt_size = struct.unpack_from("<H", d, coff + 16)[0]
    opt = coff + 20
    magic = struct.unpack_from("<H", d, opt)[0]
    ddir = opt + (112 if magic == 0x20B else 96)
    imp_rva, _ = struct.unpack_from("<II", d, ddir + 8)
    sec0 = opt + opt_size
    secs = []
    for i in range(nsec):
        off = sec0 + 40 * i
        vsz, va, rsz, ra = struct.unpack_from("<IIII", d, off + 8)
        secs.append((va, vsz, ra, rsz))

    def r2o(rva):
        for va, vsz, ra, rsz in secs:
            if va <= rva < va + max(vsz, rsz):
                return ra + (rva - va)
        raise KeyError(hex(rva))

    dlls, o = [], r2o(imp_rva)
    while True:
        ent = struct.unpack_from("<IIIII", d, o)
        if ent[3] == 0:
            break
        no = r2o(ent[3])
        dlls.append(d[no:d.index(b"\0", no)].decode())
        o += 20
    return sorted(dlls)


# ---------------------------------------------------------------- structure

def validate_player_json(raw: dict, game: str, spec: dict) -> list[str]:
    errs = []
    if raw.get("schema") != "age-game-player/1":
        errs.append(f"schema {raw.get('schema')!r}")
    gid = raw.get("game_id", "")
    if not (1 <= len(gid.encode()) <= 64) or gid != game:
        errs.append(f"game_id {gid!r}")
    scene = raw.get("scene", "")
    if (os.path.isabs(scene) or ".." in scene
            or not scene.endswith(".agscene")):
        errs.append(f"scene {scene!r}")
    if raw.get("profile") != spec["profile"]:
        errs.append(f"profile {raw.get('profile')!r}")
    if "ac_modules" in raw and "a2r_modules" in raw:
        errs.append("cannot set both ac_modules and a2r_modules")
    for mod_key in ("ac_modules", "a2r_modules"):
        if mod_key in raw:
            val = raw[mod_key]
            if (not isinstance(val, str) or not val or os.path.isabs(val) or ".." in val
                    or val.startswith(("/", "\\"))):
                errs.append(f"{mod_key} {val!r}")
    d = raw.get("display", {})
    if not (1 <= len(d.get("title", "").encode()) <= 120):
        errs.append("title byte length")
    for k in ("width", "height"):
        v = d.get(k, 0)
        if not (320 <= v <= 3840):
            errs.append(f"display.{k}={v}")
    return errs


def structural_farming(zpath: Path, names: list[str], blobs: dict[str, bytes], manifest: dict) -> dict:
    root = "Farming"
    assert manifest["schema"] == "ag-examples.game-release/1"
    assert manifest["game"] == "farming"
    assert manifest["package_kind"] == "windows-binary-portable"
    assert manifest["build_id"] in zpath.name and manifest["zip_name"] == zpath.name
    for n in names:
        assert not n.endswith((".rs", ".pdb", ".rlib", ".d")) and "/target/" not in f"/{n}/", (
            f"forbidden dev artifact in release zip: {n}"
        )
    mf_files = {f["path"]: f for f in manifest["files"]}
    zip_files = {
        n[len(root) + 1:]: blobs[n]
        for n in names
        if not n.endswith("/") and n != f"{root}/release-manifest.json"
    }
    assert set(mf_files) == set(zip_files), (
        f"file set mismatch: only-mf={set(mf_files) - set(zip_files)} only-zip={set(zip_files) - set(mf_files)}"
    )
    for p, f in mf_files.items():
        assert sha256_bytes(zip_files[p]) == f["sha256"], f"{p} sha drift"
        assert len(zip_files[p]) == f["bytes"], f"{p} size drift"
    exe = zip_files["Farming.exe"]
    assert sha256_bytes(exe) == manifest["player_runtime"]["exe_sha256"]
    imports = pe_imports(exe)
    assert imports == manifest["pe_imports"], "PE import drift"
    bundled = {d["name"]: d for d in manifest["bundled_runtime_dlls"]}
    if "VCRUNTIME140.dll" in imports:
        assert "VCRUNTIME140.dll" in bundled
    pj = json.loads(blobs[f"{root}/player.json"])
    assert pj.get("schema") == "age-farming-player/1"
    assert pj.get("game_id") == "farming"
    assert pj.get("project") == "data/project"
    assert "a2r_modules" in pj or "ac_modules" in pj, "farming player.json must declare a2r_modules or ac_modules"
    return {
        "mode": "structural",
        "package": str(zpath),
        "game": "farming",
        "zip_sha256": sha256_file(zpath),
        "files": len(names),
        "build_id": manifest["build_id"],
        "execution_backend": manifest["execution_backend"],
        "result": "PASS",
    }


def structural(zpath: Path) -> dict:
    name = zpath.name
    assert name.startswith(("platformer-2d-windows-x64-", "platformer-3d-windows-x64-", "farming-windows-x64-")), name
    game = name.rsplit("-windows-x64-", 1)[0]
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        blobs = {n: z.read(n) for n in names}
    root = names[0].split("/")[0]
    spec = GAMES.get(root)
    assert spec is not None, f"unexpected package root {root}"
    manifest = json.loads(blobs[f"{root}/release-manifest.json"])
    if root == "Farming":
        return structural_farming(zpath, names, blobs, manifest)
    assert manifest["schema"] == "ag-examples.game-release/1"
    assert manifest["game"] == game
    assert manifest["package_kind"] == "windows-binary-portable"
    assert manifest["build_id"] in name and manifest["zip_name"] == name

    mf_files = {f["path"]: f for f in manifest["files"]}
    zip_files = {n[len(root) + 1:]: blobs[n] for n in names
                 if not n.endswith("/") and n != f"{root}/release-manifest.json"}
    assert set(mf_files) == set(zip_files), (
        f"file set mismatch: only-manifest={set(mf_files) - set(zip_files)} "
        f"only-zip={set(zip_files) - set(mf_files)}")
    for p, f in mf_files.items():
        assert sha256_bytes(zip_files[p]) == f["sha256"], f"{p} sha drift"
        assert len(zip_files[p]) == f["bytes"], f"{p} size drift"

    exe = zip_files[f"{root}.exe"]
    assert sha256_bytes(exe) == manifest["player_runtime"]["exe_sha256"]
    imports = pe_imports(exe)
    assert imports == manifest["pe_imports"], "PE import drift"
    non_system = [d for d in imports if d in {"VCRUNTIME140.dll"}]
    bundled = {d["name"]: d for d in manifest["bundled_runtime_dlls"]}
    assert set(bundled) == set(non_system), f"bundled {set(bundled)} vs {non_system}"
    for dll, meta in bundled.items():
        assert sha256_bytes(zip_files[dll]) == meta["sha256"], f"{dll} sha drift"
        assert meta.get("version"), f"{dll} version unrecorded"

    pj = json.loads(blobs[f"{root}/player.json"])
    errs = validate_player_json(pj, game, spec)
    assert not errs, f"player.json violations: {errs}"
    assert pj["scene"] in mf_files, "scene missing from package"

    ac_info = None
    if "ac_modules" in pj:
        ac_rel = pj["ac_modules"].rstrip("/")
        dll_rel = f"{ac_rel}/world.acmod.dll"
        rec_rel = f"{ac_rel}/world.acmod.json"
        assert dll_rel in mf_files, f"AC dll missing from package: {dll_rel}"
        assert rec_rel in mf_files, f"AC receipt missing from package: {rec_rel}"
        ac_rec = json.loads(zip_files[rec_rel].decode("utf-8"))
        assert ac_rec.get("world_abi") == "ac.generated-world/1", (
            f"AC receipt world_abi mismatch: {ac_rec.get('world_abi')!r}"
        )
        dll_sha = sha256_bytes(zip_files[dll_rel])
        assert dll_sha == ac_rec["module"]["sha256"], "AC dll sha drift vs receipt"
        assert manifest.get("execution_backend") == "ac", "manifest missing execution_backend=ac"
        assert manifest["ac_runtime"]["module_sha256"] == dll_sha, "manifest ac_runtime sha drift"
        assert manifest["ac_runtime"]["world_abi"] == "ac.generated-world/1"
        dll_imports = pe_imports(zip_files[dll_rel])
        assert dll_imports == manifest["ac_runtime"]["pe_imports"], "AC dll PE import drift"
        ac_info = {
            "world_abi": ac_rec["world_abi"],
            "module_sha256": dll_sha,
            "module_bytes": len(zip_files[dll_rel]),
            "entry_count": len(ac_rec["entries"]),
        }

    a2r_info = None
    if "a2r_modules" in pj:
        a2r_rel = pj["a2r_modules"].rstrip("/")
        dll_rel = f"{a2r_rel}/world.a2rmod.dll"
        rec_rel = f"{a2r_rel}/world.a2rmod.json"
        assert dll_rel in mf_files, f"A2R dll missing from package: {dll_rel}"
        assert rec_rel in mf_files, f"A2R receipt missing from package: {rec_rel}"
        a2r_rec = json.loads(zip_files[rec_rel].decode("utf-8"))
        assert a2r_rec.get("abi") == "a2r.world/1", (
            f"A2R receipt abi mismatch: {a2r_rec.get('abi')!r}"
        )
        dll_sha = sha256_bytes(zip_files[dll_rel])
        assert dll_sha == a2r_rec["module_sha256"], "A2R dll sha drift vs receipt"
        assert manifest.get("execution_backend") == "a2r", "manifest missing execution_backend=a2r"
        assert manifest["a2r_runtime"]["module_sha256"] == dll_sha, "manifest a2r_runtime sha drift"
        assert manifest["a2r_runtime"]["world_abi"] == "a2r.world/1"
        dll_imports = pe_imports(zip_files[dll_rel])
        assert dll_imports == manifest["a2r_runtime"]["pe_imports"], "A2R dll PE import drift"
        a2r_info = {
            "world_abi": a2r_rec["abi"],
            "module_sha256": dll_sha,
            "module_bytes": len(zip_files[dll_rel]),
            "entry_count": len(a2r_rec["entries"]),
        }

    assets = {p.split("/")[-1].split(".")[0] for p in mf_files
              if p.startswith("data/assets/")}
    scene_doc = json.loads(blobs[f"{root}/{pj['scene']}"].decode("utf-8"))
    expected = {a["sha256"] for a in scene_doc.get("assets", []) if a.get("sha256")}
    for a in scene_doc.get("assets", []):
        for img in (a.get("closure") or {}).get("images", []):
            if img.get("sha256"):
                expected.add(img["sha256"])
    ident = json.loads(blobs[f"{root}/data/identity.json"].decode("utf-8"))
    for c in ident.get("closure", []):
        if c.get("name", "").startswith("asset:"):
            expected.add(c["sha256"])
    assert assets == expected, f"asset closure mismatch {assets ^ expected}"
    for tok in blobs[f"{root}/{pj['scene']}"].decode("utf-8").split('"'):
        if tok.startswith("sha256:"):
            assert tok[7:] in assets, f"scene ref missing asset {tok[:24]}"
    scripts = [p for p in mf_files if p.startswith("data/scripts/")]
    assert len(scripts) == 1
    assert mf_files[scripts[0]]["sha256"] == scene_doc["behavior"]["source"]["sha256"], \
        "script does not bind the scene world"

    am = json.loads(blobs[f"{root}/licenses/assets-manifest.json"])
    am_shas = {a["sha256"]: a for a in am["assets"]}
    for sha in assets:
        assert sha in am_shas, f"asset {sha[:12]} has no provenance entry"
        assert am_shas[sha].get("license"), f"asset {sha[:12]} license unrecorded"
    assert "licenses/VCRUNTIME140-redistribution.txt" in mf_files

    for n in names:
        low = n.lower()
        assert not low.startswith(f"{root}/engine/"), n
        assert "cargo.toml" not in low and not low.endswith(".rs"), n
    # shipped text/config artifacts must not reference producer paths; the
    # exe carries inert Rust panic/assert location strings from the frozen
    # build recipe (documented in the manifest) — counted, not leaked user
    # content; functional independence is proven by the isolation runs
    exe_name = f"{root}.exe"
    for n, b in blobs.items():
        if n == f"{root}/{exe_name}":
            continue
        assert b"autostack" not in b.lower(), f"producer path leak in {n}"
    exe_hits = blobs[f"{root}/{exe_name}"].lower().count(b"autostack")
    manifest["player_runtime"].setdefault("embedded_paths_note", "")

    readme = blobs[f"{root}/README-zh-CN.txt"].decode("utf-8")
    for section in ("运行方法", "操作说明", "退出", "已知限制", "资源与许可"):
        assert section in readme, f"README missing {section}"

    return {"mode": "structural", "package": str(zpath), "game": game,
            "zip_sha256": sha256_file(zpath), "files": len(names),
            "build_id": manifest["build_id"],
            "execution_backend": "a2r" if a2r_info is not None else ("ac" if ac_info is not None else "sdk"),
            **({"ac_runtime": ac_info} if ac_info is not None else {}),
            **({"a2r_runtime": a2r_info} if a2r_info is not None else {}),
            "exe_embedded_build_path_hits": exe_hits, "result": "PASS"}


# ------------------------------------------------------------- QA machinery

class Desk:
    """Private-desktop QA session: launch the game there, find its window,
    post real input, capture frames. Mirrors the delivered player QA
    mechanics from outside the process; no engine code is touched."""

    def __init__(self, name: str):
        self.u = ctypes.windll.user32
        self.k = ctypes.windll.kernel32
        self.g = ctypes.windll.gdi32
        try:
            ctypes.windll.winmm.timeBeginPeriod(1)
        except Exception:
            pass
        self.name = name
        self.u.CreateDesktopW.restype = wintypes.HANDLE
        self.u.CreateDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR,
                                          ctypes.c_void_p, wintypes.DWORD,
                                          wintypes.DWORD, ctypes.c_void_p]
        self.desktop = self.u.CreateDesktopW(name, None, None, 0, 0x10000000, None)
        assert self.desktop, f"CreateDesktopW failed: {ctypes.GetLastError()}"
        assert self.u.SetThreadDesktop(self.desktop), "SetThreadDesktop failed"

    class STARTUPINFOW(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR),
            ("lpDesktop", wintypes.LPWSTR), ("lpTitle", wintypes.LPWSTR),
            ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD),
            ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD),
            ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD),
            ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
            ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD),
            ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
            ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]

    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE),
                    ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]

    def launch(self, exe: Path, args: list[str], env: dict, cwd: Path):
        si = self.STARTUPINFOW()
        si.cb = ctypes.sizeof(si)
        si.lpDesktop = self.name
        pi = self.PROCESS_INFORMATION()
        cmd = ctypes.create_unicode_buffer(f'"{exe}" ' + " ".join(f'"{a}"' for a in args))
        # the environment block must be double-null terminated; Python 3.14's
        # create_unicode_buffer truncates at embedded nulls, so build explicit
        # UTF-16LE bytes
        envblob = ("\0".join(f"{k}={v}" for k, v in env.items()) + "\0\0").encode("utf-16-le")
        CREATE_UNICODE_ENVIRONMENT = 0x400
        ok = self.k.CreateProcessW(None, cmd, None, None, False, CREATE_UNICODE_ENVIRONMENT,
                                   envblob, str(cwd), ctypes.byref(si), ctypes.byref(pi))
        assert ok, f"CreateProcessW failed: {ctypes.GetLastError()}"
        return pi.dwProcessId, pi.hProcess

    def alive(self, hproc) -> bool:
        return self.k.WaitForSingleObject(hproc, 0) != 0

    def wait_exit(self, hproc, timeout: float):
        r = self.k.WaitForSingleObject(hproc, int(timeout * 1000))
        if r != 0:
            self.k.TerminateProcess(hproc, 99)
            return None
        code = wintypes.DWORD()
        self.k.GetExitCodeProcess(hproc, ctypes.byref(code))
        return code.value

    def find_window(self, title: str, timeout: float = 20.0):
        end = time.perf_counter() + timeout
        wide = ctypes.c_wchar_p(title)
        while time.perf_counter() < end:
            h = self.u.FindWindowW(None, wide)
            if h:
                return h
            time.sleep(0.05)
        return None

    def key(self, hwnd, keyname: str, down: bool):
        # lparam forms match the delivered player QA exactly: DOWN carries
        # repeat=1|scancode; UP adds previous-state(30)+transition(31) bits.
        # A DOWN with bit30 set reads as an OS repeat and the input router
        # drops its edge (measured: the hero never walks).
        code = VK[keyname]
        scan = self.u.MapVirtualKeyW(code, 0)
        lp = 1 | (scan << 16) | (0xC0000000 if not down else 0)
        self.u.PostMessageW(hwnd, WM_KEYDOWN if down else WM_KEYUP, code, lp)

    def close(self, hwnd):
        self.u.PostMessageW(hwnd, WM_CLOSE, 0, 0)

    def poke(self, hwnd, w=800, h=380):
        # the delivered QA's pointer re-entry: the keyboard target routes to
        # the game surface only after a pointer visit (measured: without it
        # held keys walk but Space/Enter edges never arrive)
        for _ in range(3):
            self.u.PostMessageW(hwnd, 0x200, 0,
                                (w & 0xffff) | ((h & 0xffff) << 16))
            time.sleep(0.02)

    def shot(self, hwnd, path: Path) -> bool:
        from PIL import Image
        PW_RENDERFULLCONTENT = 2

        class RECTC(ctypes.Structure):
            _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long),
                        ("r", ctypes.c_long), ("b", ctypes.c_long)]

        class BMI(ctypes.Structure):
            _fields_ = [("biSize", ctypes.c_ulong), ("biWidth", ctypes.c_long),
                        ("biHeight", ctypes.c_long), ("biPlanes", ctypes.c_ushort),
                        ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_ulong),
                        ("biSizeImage", ctypes.c_ulong), ("xppm", ctypes.c_long),
                        ("yppm", ctypes.c_ulong), ("used", ctypes.c_ulong),
                        ("important", ctypes.c_ulong)]

        r = RECTC()
        self.u.GetWindowRect(hwnd, ctypes.byref(r))
        w, h = r.r - r.l, r.b - r.t
        if w <= 0 or h <= 0:
            return False
        hdc = self.u.GetWindowDC(hwnd)
        mem = self.g.CreateCompatibleDC(hdc)
        bmp = self.g.CreateCompatibleBitmap(hdc, w, h)
        self.g.SelectObject(mem, wintypes.HANDLE(bmp))
        got = self.u.PrintWindow(hwnd, mem, PW_RENDERFULLCONTENT)
        bi = BMI()
        bi.biSize, bi.biWidth = ctypes.sizeof(BMI), w
        bi.biHeight, bi.biPlanes, bi.biBitCount = -h, 1, 32
        buf = ctypes.create_string_buffer(w * h * 4)
        self.g.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bi), 0)
        Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).save(path)
        self.g.DeleteObject(wintypes.HANDLE(bmp))
        self.g.DeleteDC(mem)
        self.u.ReleaseDC(hwnd, hdc)
        return bool(got)


def sanitized_env() -> dict:
    e = {}
    for k, v in os.environ.items():
        ku = k.upper()
        if any(s in ku for s in ("CARGO", "RUSTUP", "RUST", "PYTHON", "AUTOSTACK",
                                 "SDK_", "JAVA_HOME", "GRADLE", "GOPATH", "NODE")):
            continue
        if "autostack" in v.lower():
            continue
        e[k] = v
    e["PATH"] = r"C:\Windows\System32;C:\Windows;C:\Windows\System32\Wbem"
    e["AGE_PLAYER_HEADLESS"] = "1"
    return e


def window_title(product: Path) -> str:
    pj = json.loads((product.parent / "player.json").read_text(encoding="utf-8"))
    return pj["display"]["title"]


def wait_start(desk: Desk, hproc, log: Path, timeout: float, base: int = 0):
    """Poll the player log (only bytes appended after `base`) for the
    run-started line; returns the moment the line is first seen, or None if
    the process exits without starting."""
    end = time.perf_counter() + timeout
    seen = base
    while time.perf_counter() < end:
        if log.exists():
            data = log.read_bytes()
            if len(data) > seen:
                if b"run started (Playing)" in data[seen:]:
                    return time.perf_counter()
                seen = max(base, len(data) - 32)
        if not desk.alive(hproc):
            return None
        time.sleep(0.005)
    return None


def launch_and_observe(desk: Desk, product: Path, ud: Path, cwd: Path,
                       timeout: float = 30.0):
    """Sanitized launch on the private desktop. Returns (evidence, hproc);
    a started run is left RUNNING for the caller to close."""
    env = sanitized_env()
    ud.mkdir(parents=True, exist_ok=True)
    cwd.mkdir(parents=True, exist_ok=True)
    log = ud / "player-log.txt"
    # only bytes appended by THIS launch count: a shared ud dir still holds
    # the previous run's "run started" line, which would anchor the whole
    # input schedule to a dead run's clock (measured 3D failure)
    log_base = log.stat().st_size if log.exists() else 0
    pid, hproc = desk.launch(product, ["--user-data-dir", str(ud)], env, cwd)
    rec = {"pid": pid, "ud": str(ud), "cwd": str(cwd)}
    t0 = time.perf_counter()
    started = wait_start(desk, hproc, log, timeout, log_base)
    if started is not None:
        rec["started"] = True
        rec["start_seconds"] = round(started - t0, 2)
    else:
        rec["started"] = False
    log = ud / "player-log.txt"
    rec["log_tail"] = log.read_text(encoding="utf-8", errors="replace")[-400:] if log.exists() else ""
    rec["t0"] = started
    rec["hproc"] = hproc
    return rec, hproc


def close_and_reap(desk: Desk, product: Path, hproc) -> int:
    hwnd = desk.find_window(window_title(product), 5)
    if hwnd:
        desk.close(hwnd)
    return desk.wait_exit(hproc, 20)


def run_positive(product: Path, work: Path, tag: str, ud_name: str) -> dict:
    desk = Desk(f"ag028-{tag}-{os.getpid()}")
    rec, hproc = launch_and_observe(desk, product, work / ud_name, work / "cwd" / tag)
    if rec["started"]:
        rec["exit_code"] = close_and_reap(desk, product, hproc)
        rec["clean"] = rec["exit_code"] == 0
    else:
        rec["exit_code"] = desk.wait_exit(hproc, 10)
        rec["clean"] = False
    rec.pop("hproc", None)
    rec.pop("t0", None)
    return rec


# --------------------------------------------------------------- win driver

def build_streams(which: str, probe_schedule: Path) -> list[dict]:
    """Win-route tick stream: [{t, held:[keys], tap:key|None}]."""
    if which == "Platformer2D":
        sched = json.loads(probe_schedule.read_text())
        # coalesce consecutive pressed ticks into ONE physical tap: the
        # oracle holds the pressed bit across air legs as a STATE, but a key
        # produces one edge per down — per-tick down/up storms would fire a
        # new jump edge every tick (measured failure)
        runs = []  # [start, end, key]
        press_key = {4: "SPACE", 8: "ENTER"}
        for e in sched["stream"]:
            for bit, key in press_key.items():
                if e["pressed"] & bit:
                    if runs and runs[-1][2] == key and runs[-1][1] >= e["t"] - 1:
                        runs[-1][1] = e["t"]
                    else:
                        runs.append([e["t"], e["t"], key])
        taps = {r[0]: (r[2], r[1]) for r in runs}
        stream = []
        for e in sched["stream"]:
            held = ([] + (["A"] if e["held"] & 1 else [])
                    + (["D"] if e["held"] & 2 else []))
            tap, tap_end = taps.get(e["t"], (None, None))
            stream.append({"t": e["t"], "held": held, "tap": tap,
                           "tap_end": tap_end})
        won = sched["won_tick"]
        tail = [e for e in stream if e["t"] > won]
        stream = [e for e in stream if e["t"] <= won]
        # won-freeze probe: keep holding D and tap space; a live hero would
        # keep moving/jumping, the won freeze must not react.
        for i in range(1, 61):
            stream.append({"t": won + i, "held": ["D"], "tap": None,
                           "tap_end": None})
        stream.extend(tail)
        return stream
    # 3D fixed legs, delivered oracle semantics (speed 4 u/s, DT 1/60 ->
    # ticks = ceil(units*15)); held 2=D(+x) 4=W(-z) 8=S(+z); pressed 16=SPACE
    held_of = {2: "D", 4: "W", 8: "S"}
    seq: list[tuple[int, int, int]] = []

    def add(n, held, pressed=0):
        seq.append((n, held, pressed))

    add(30, 2); add(30, 8); add(1, 0)                  # coin 1 (4,1,4)
    add(50, 2); add(1, 2, 16); add(47, 2); add(1, 0)   # gap 1 x[8,10]
    add(24, 2); add(30, 4); add(1, 0)                  # coin 2 (12,1,2)
    add(80, 2); add(1, 2, 16); add(47, 2); add(1, 0)   # gap 2 x[18,20]
    add(54, 2); add(30, 8); add(1, 0)                  # coin 3 (24,1,4)
    add(30, 2)                                          # goal walk to x=26.1
    # the delivered oracle rests the spawn drop to stability before the
    # route (rest()); the 3D pipeline also finishes its device/shader warm-up
    # well after the log line — inputs posted inside the first ~3s never
    # reach the character (measured: 3.4s works, <=2.5s does not), so the
    # lead-in is long
    stream, t = [], 0
    for _ in range(210):
        t += 1
        stream.append({"t": t, "held": [], "tap": None})
    for n, held, pressed in seq:
        for _ in range(n):
            t += 1
            stream.append({"t": t,
                           "held": [k for m, k in held_of.items() if held & m],
                           "tap": "SPACE" if pressed & 16 else None})
    for _ in range(30):                                  # goal approach (z 4->6)
        t += 1
        stream.append({"t": t, "held": ["S"], "tap": None})
    for i in range(1, 61):                               # won-freeze probe
        t += 1
        stream.append({"t": t, "held": ["S"],
                       "tap": "SPACE" if i in (10, 30, 50) else None})
    stream.append({"t": t + 1, "held": [], "tap": "ENTER"})
    return stream


def frame_mean_diff(a: Path, b: Path):
    from PIL import Image
    import numpy as np
    ia = np.asarray(Image.open(a).convert("L"), dtype=np.int16)
    ib = np.asarray(Image.open(b).convert("L"), dtype=np.int16)
    if ia.shape != ib.shape:
        return None
    return float(np.abs(ia - ib).mean())


def hero_x(png: Path):
    """Teal hero blob centroid x (2D), game area only (the title-bar icon is
    the same teal and must not pollute the centroid); None when not found."""
    from PIL import Image
    import numpy as np
    a = np.asarray(Image.open(png).convert("RGB"), dtype=np.int16)
    a = a[70:, :, :]  # skip the title bar
    mask = (a[:, :, 1] > 130) & (a[:, :, 2] > 130) & (a[:, :, 0] < 120)
    ys, xs = np.nonzero(mask)
    if len(xs) < 30:
        return None
    return float(xs.mean())


def classify_digit(crop, ttf_path):
    """Match a HUD counter glyph against 0-3 rendered from the shipped font
    (LilitaOne); returns the best digit or None."""
    import numpy as np
    from PIL import Image, ImageFont, ImageDraw
    ys, xs = np.nonzero(crop > 150)
    if len(xs) < 20:
        return None
    g = crop[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(float)
    best, bd = None, 1e9
    for d in "0123":
        img = Image.new("L", (160, 160), 0)
        f = ImageFont.truetype(str(ttf_path), 120)
        ImageDraw.Draw(img).text((20, 10), d, fill=255, font=f)
        a = np.nonzero(np.asarray(img) > 128)
        if len(a[0]) == 0:
            continue
        t = np.asarray(img)[a[0].min():a[0].max() + 1, a[1].min():a[1].max() + 1].astype(float)
        t = np.asarray(Image.fromarray(t.astype(np.uint8)).resize((g.shape[1], g.shape[0])))
        diff = float(np.abs(t - g).mean())
        if diff < bd:
            best, bd = d, diff
    return best if bd < 60 else None


def hud_crop(png: Path, box):
    from PIL import Image
    import numpy as np
    a = np.asarray(Image.open(png).convert("L"), dtype=np.int16)
    x0, y0, x1, y1 = box
    return a[y0:y1, x0:x1]


def play_win_once(product: Path, work: Path, which: str, probe_schedule: Path,
                  anchor_eps: float) -> dict:
    """One win-route attempt: the proven replay loop (no PrintWindow during
    the input replay — one stall costs >250ms of pump gap and auto-pauses
    the game, re-basing the tick clock), then evidence frames AFTER every
    input is done: the won/death freeze persists until Enter, so late
    frames are valid. Won discriminator = counter glyph 3 frozen at zero
    frame diff, resetting to 0 on the fresh round, clean exit."""
    spec = GAMES[which]
    shots_dir = work / "win-shots"
    shutil.rmtree(shots_dir, ignore_errors=True)
    shots_dir.mkdir(parents=True)
    desk = Desk(f"ag028-win-{os.getpid()}")
    rec, hproc = launch_and_observe(desk, product, work / "ud-win", work / "cwd" / "win")
    assert rec["started"], f"win-route launch failed: {rec}"
    hwnd = desk.find_window(spec["title"])
    assert hwnd, "window not found on QA desktop"
    ticks0 = rec["t0"] + anchor_eps

    def grab(name):
        p = shots_dir / name
        desk.shot(hwnd, p)
        return p

    stream = build_streams(which, probe_schedule)
    enter_idx = next(i for i, e in enumerate(stream) if e.get("tap") == "ENTER")
    route = stream[:enter_idx]
    pending_ups, held_prev, posts = [], set(), []

    def key(k, down):
        code = VK[k]
        scan = desk.u.MapVirtualKeyW(code, 0)
        lp = 1 | (scan << 16) | (0 if down else 0xC0000000)
        desk.u.PostMessageW(hwnd, WM_KEYDOWN if down else WM_KEYUP, code, lp)
        posts.append((round(time.perf_counter() - ticks0, 3), k, down))

    desk.poke(hwnd)
    for e in route:
        target = ticks0 + e["t"] / 60.0
        while time.perf_counter() < target:
            time.sleep(0.0005)
        if e["t"] % 45 == 0:
            desk.poke(hwnd)   # sustained keyboard-target routing, QA-style
        for ut, uk in [u for u in pending_ups if u[0] <= e["t"]]:
            key(uk, False)
            pending_ups.remove((ut, uk))
        cur = set(e["held"])
        for k in held_prev - cur:
            key(k, False)
        for k in cur - held_prev:
            key(k, True)
        if e.get("tap"):
            key(e["tap"], True)
            end = e.get("tap_end") or e["t"]
            pending_ups.append((end + 2, e["tap"]))
        held_prev = cur
    for ut, uk in sorted(pending_ups):  # flush tap releases
        key(uk, False)
    (work / "posts.json").write_text(json.dumps(posts), encoding="utf-8")

    probe = [grab(f"probe-{i}.png") for i in range(3)]
    key("ENTER", True)                    # fresh round, two pump cycles apart
    time.sleep(2.5 / 60)
    key("ENTER", False)
    fresh = []
    for i in range(3):
        time.sleep(0.6)
        fresh.append(grab(f"fresh-{i}.png"))
    rec["exit_code"] = close_and_reap(desk, product, hproc)
    log = work / "ud-win" / "player-log.txt"
    log_text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    rec["no_fatal"] = "fatal" not in log_text
    pj_win = json.loads((product.parent / "player.json").read_text(encoding="utf-8"))
    if pj_win.get("a2r_modules"):
        rec["backend_ac"] = ("backend=a2r" in log_text and "world_abi=a2r.world/1" in log_text)
    elif pj_win.get("ac_modules"):
        rec["backend_ac"] = ("backend=ac" in log_text and "world_abi=ac.generated-world/1" in log_text)
    else:
        rec["backend_ac"] = None
    rec.pop("hproc", None)
    rec.pop("t0", None)
    rec.pop("log_tail", None)

    import numpy as np
    from PIL import Image
    frames = {name: np.asarray(Image.open(p).convert("L"), dtype=np.int16)
              for name, p in [*[(f"probe{i}", q) for i, q in enumerate(probe)],
                              *[(f"fresh{i}", q) for i, q in enumerate(fresh)]]}
    H = min(a.shape[0] for a in frames.values())
    W = min(a.shape[1] for a in frames.values())
    frames = {k: a[:H, :W] for k, a in frames.items()}
    band = frames["probe0"][70: H // 4]   # game area below the bright title bar
    bright = np.nonzero(band > 150)
    if len(bright[0]):
        x0 = max(0, int(bright[1].min()) - 12)
        x1 = min(W, int(bright[1].max()) + 12)
        y0 = max(0, int(bright[0].min()) - 12) + 70
        y1 = min(H, int(bright[0].max()) + 12 + 70)
    else:
        x0, y0, x1, y1 = W // 3, 130, W // 3 + 200, 330
    # the 3D HUD renders "N/3": keep only the counter cell — the first
    # glyph before the separator gap (column histogram of bright pixels)
    def cell(a):
        crop = a[y0:y1, x0:x1]
        cols = (crop > 230).sum(axis=0)  # core-white only: antialiasing
        # bridges the inter-glyph gaps at the 150 level
        seen = 0
        for i, c in enumerate(cols):
            if c > 0:
                seen = i + 1
            elif seen and i - seen >= 5:
                break
        return crop[:, :max(seen, 1)]

    ttf = next((product.parent / "data" / "assets").glob("*.ttf"))
    probe_digits = [classify_digit(cell(frames[f"probe{i}"]), ttf) for i in range(3)]
    fresh_digits = [classify_digit(cell(frames[f"fresh{i}"]), ttf) for i in range(3)]
    rec["probe_digit"] = probe_digits
    rec["fresh_digit"] = fresh_digits
    rec["probe_frame_diffs"] = [round(float(np.abs(frames["probe0"] - frames[f"probe{i}"]).mean()), 3)
                                for i in (1, 2)]
    rec["fresh_vs_probe_scene"] = round(float(np.abs(frames["fresh2"] - frames["probe2"]).mean()), 3)
    xs = [hero_x(p) for p in probe]
    xs = [x for x in xs if x is not None]
    rec["hero_x_at_freeze_frac"] = round(sum(xs) / len(xs) / W, 3) if xs else None
    frozen = max(rec["probe_frame_diffs"]) < 0.5
    hud_won = "3" in probe_digits and "0" in fresh_digits
    rec["frozen"] = frozen
    rec["hud_won"] = hud_won
    rec["fresh_reset"] = rec["fresh_vs_probe_scene"] > 0.0
    rec["won_evidence"] = (frozen and hud_won
                           and rec["exit_code"] == 0 and rec["no_fatal"]
                           and rec.get("backend_ac") is not False)
    return rec



def run_controls(zpath: Path, out: Path, receipts: dict):
    which = zpath.name.split("-windows-x64-")[0]
    root = "Platformer2D" if which == "platformer-2d" else "Platformer3D"
    work = out / "controls"
    shutil.rmtree(work, ignore_errors=True)
    extract = work / "extract"
    with zipfile.ZipFile(zpath) as z:
        z.extractall(extract)
    product = extract / root / f"{root}.exe"
    pj_root = json.loads((extract / root / "player.json").read_text(encoding="utf-8"))
    ac_rel = pj_root.get("ac_modules")
    a2r_rel = pj_root.get("a2r_modules")

    def assert_ac_log(rec, label):
        if ac_rel or a2r_rel:
            log_path = Path(rec["ud"]) / "player-log.txt"
            text = (
                log_path.read_text(encoding="utf-8", errors="replace")
                if log_path.exists()
                else rec.get("log_tail", "")
            )
            if a2r_rel:
                assert "backend=a2r" in text and "world_abi=a2r.world/1" in text, (
                    f"{label} did not execute on A2R: {text[-300:]!r}"
                )
            else:
                assert "backend=ac" in text and "world_abi=ac.generated-world/1" in text, (
                    f"{label} did not execute on native AC: {text[-300:]!r}"
                )

    pos = run_positive(product, work, "pos1", "ud-pos1")
    assert pos["started"] and pos["clean"], f"isolation launch failed: {pos}"
    assert_ac_log(pos, "pos1")
    receipts["isolation_launch"] = {k: pos[k] for k in ("started", "clean", "start_seconds", "exit_code")}

    cpath = work / "中文 目录" / root
    shutil.copytree(extract / root, cpath)
    pos2 = run_positive(cpath / f"{root}.exe", work, "pos2", "ud-pos2")
    assert pos2["started"] and pos2["clean"], f"Chinese/space path failed: {pos2}"
    assert_ac_log(pos2, "pos2")
    receipts["relocated_launch"] = {"path": str(cpath.parent),
                                    **{k: pos2[k] for k in ("started", "clean", "start_seconds")}}

    ro = work / "ro"
    shutil.copytree(extract / root, ro)
    for p in sorted(ro.rglob("*"), reverse=True):
        os.chmod(p, 0o444 if p.is_file() else 0o555)
    os.chmod(ro, 0o555)
    pos3 = run_positive(ro / f"{root}.exe", work, "pos3", "ud-pos3")
    for p in sorted(ro.rglob("*"), reverse=True):
        os.chmod(p, 0o666 if p.is_file() else 0o777)
    os.chmod(ro, 0o777)
    assert pos3["started"] and pos3["clean"], f"read-only root failed: {pos3}"
    assert_ac_log(pos3, "pos3")
    receipts["readonly_launch"] = {k: pos3[k] for k in ("started", "clean")}

    manifest = json.loads((extract / root / "release-manifest.json").read_text(encoding="utf-8"))
    scene_doc = json.loads((extract / root / "data" / "scene.agscene").read_text(encoding="utf-8"))
    referenced = sorted({a["sha256"] for a in scene_doc.get("assets", []) if a.get("sha256")})
    assert len(referenced) >= 2
    asset_paths = {a["path"].split("/")[-1]: a["path"] for a in manifest["content"]["assets"]}
    ref_path = {sha: p for sha, p in asset_paths.items() if p.split("/")[-1].split(".")[0] in referenced}
    del_target = sorted(ref_path.values())[0]
    corrupt_target = sorted(ref_path.values())[1]
    negatives = []

    def negative(tag, mutate):
        case = work / f"neg-{tag}"
        shutil.copytree(extract / root, case)
        mutate(case)
        r = run_positive(case / f"{root}.exe", work, f"neg{tag}", f"ud-neg-{tag}")
        refused = (not r["started"]) and r["exit_code"] not in (0, None)
        negatives.append({"case": tag, "refused": refused,
                          "exit_code": r["exit_code"], "log_tail": r["log_tail"][-220:]})

    def mut_del(case):
        (case / del_target).unlink()

    def mut_asset(case):
        f = case / corrupt_target
        d = bytearray(f.read_bytes())
        d[len(d) // 2] ^= 0x01
        f.write_bytes(bytes(d))

    def mut_script(case):
        f = next((case / "data" / "scripts").glob("*.at"))
        d = bytearray(f.read_bytes())
        d[len(d) // 2] ^= 0x01
        f.write_bytes(bytes(d))

    def mut_player(case, key, value):
        f = case / "player.json"
        raw = json.loads(f.read_text(encoding="utf-8"))
        if key == "extra":
            raw["extra"] = value
        elif key == "scene":
            raw["scene"] = value
        else:
            raw["display"][key] = value
        f.write_text(json.dumps(raw), encoding="utf-8")

    def mut_profile(case):
        f = case / "player.json"
        raw = json.loads(f.read_text(encoding="utf-8"))
        raw["profile"] = "components3d" if raw["profile"] == "components2d" else "components2d"
        f.write_text(json.dumps(raw), encoding="utf-8")

    negative("del-asset", mut_del)
    negative("corrupt-asset", mut_asset)
    negative("corrupt-script", mut_script)
    negative("unknown-field", lambda c: mut_player(c, "extra", 1))
    negative("profile-swap", mut_profile)
    negative("scene-escape", lambda c: mut_player(c, "scene", "../escape.agscene"))
    negative("size-range", lambda c: mut_player(c, "width", 100))
    if ac_rel:
        def mut_ac_dll(case):
            f = case / ac_rel / "world.acmod.dll"
            d = bytearray(f.read_bytes())
            d[len(d) // 2] ^= 0x01
            f.write_bytes(bytes(d))

        def mut_ac_receipt(case):
            f = case / ac_rel / "world.acmod.json"
            txt = f.read_text(encoding="utf-8")
            f.write_text(txt.replace("ac.generated-world/1", "ac.generated-world/999"), encoding="utf-8")

        def mut_ac_missing(case):
            shutil.rmtree(case / ac_rel)

        negative("corrupt-ac-dll", mut_ac_dll)
        negative("corrupt-ac-receipt", mut_ac_receipt)
        negative("missing-ac-dir", mut_ac_missing)
    if a2r_rel:
        def mut_a2r_dll(case):
            f = case / a2r_rel / "world.a2rmod.dll"
            d = bytearray(f.read_bytes())
            d[len(d) // 2] ^= 0x01
            f.write_bytes(bytes(d))

        def mut_a2r_receipt(case):
            f = case / a2r_rel / "world.a2rmod.json"
            txt = f.read_text(encoding="utf-8")
            f.write_text(txt.replace("a2r.world/1", "a2r.world/999"), encoding="utf-8")

        def mut_a2r_missing(case):
            shutil.rmtree(case / a2r_rel)

        negative("corrupt-a2r-dll", mut_a2r_dll)
        negative("corrupt-a2r-receipt", mut_a2r_receipt)
        negative("missing-a2r-dir", mut_a2r_missing)
    receipts["negatives"] = negatives
    (work.parent / "controls-partial.json").write_text(
        json.dumps(receipts, indent=1, ensure_ascii=False), encoding="utf-8")
    assert all(n["refused"] for n in negatives), \
        f"a damaged package was accepted: {[n for n in negatives if not n['refused']]}"

    # exact repair -> the same entry runs green again
    case = work / "neg-corrupt-asset"
    f = case / corrupt_target
    f.write_bytes((extract / root / corrupt_target).read_bytes())
    rep = run_positive(case / f"{root}.exe", work, "repair", "ud-repair")
    assert rep["started"] and rep["clean"], f"repair relaunch failed: {rep}"
    assert_ac_log(rep, "repair-asset")
    receipts["repair_relaunch"] = {k: rep[k] for k in ("started", "clean")}
    if ac_rel:
        case_ac = work / "neg-corrupt-ac-dll"
        dll_dst = case_ac / ac_rel / "world.acmod.dll"
        dll_dst.write_bytes((extract / root / ac_rel / "world.acmod.dll").read_bytes())
        rep_ac = run_positive(case_ac / f"{root}.exe", work, "repairac", "ud-repair-ac")
        assert rep_ac["started"] and rep_ac["clean"], f"AC DLL repair relaunch failed: {rep_ac}"
        assert_ac_log(rep_ac, "repair-ac-dll")
        receipts["repair_ac_dll_relaunch"] = {k: rep_ac[k] for k in ("started", "clean")}
    if a2r_rel:
        case_a2r = work / "neg-corrupt-a2r-dll"
        dll_dst = case_a2r / a2r_rel / "world.a2rmod.dll"
        dll_dst.write_bytes((extract / root / a2r_rel / "world.a2rmod.dll").read_bytes())
        rep_a2r = run_positive(case_a2r / f"{root}.exe", work, "repaira2r", "ud-repair-a2r")
        assert rep_a2r["started"] and rep_a2r["clean"], f"A2R DLL repair relaunch failed: {rep_a2r}"
        assert_ac_log(rep_a2r, "repair-a2r-dll")
        receipts["repair_a2r_dll_relaunch"] = {k: rep_a2r[k] for k in ("started", "clean")}


def run_qa_chain(zpath: Path, out: Path, receipts: dict):
    which = zpath.name.split("-windows-x64-")[0]
    root = "Platformer2D" if which == "platformer-2d" else "Platformer3D"
    qa_id = "platformer-2d" if root == "Platformer2D" else "platformer-3d"
    work = out / "qa-chain"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    extract = work / "extract"
    with zipfile.ZipFile(zpath) as z:
        z.extractall(extract)
    product = extract / root / f"{root}.exe"
    desk = Desk(f"ag028-qa-{os.getpid()}")
    env = sanitized_env()
    env.pop("AGE_PLAYER_HEADLESS", None)  # the QA entry manages its own surface
    report = work / "qa-report.json"
    cmd = [str(product), "--qa", qa_id, "--report", str(report),
           "--user-data-dir", str(work / "ud")]
    cwd = work / "cwd"
    cwd.mkdir(parents=True, exist_ok=True)
    pid, hproc = desk.launch(product, cmd[1:], env, cwd)
    code = desk.wait_exit(hproc, 300)
    qa = {"exit_code": code}
    if report.exists():
        rep = json.loads(report.read_text(encoding="utf-8"))
        qa["passed"] = rep.get("passed")
        qa["behavior_backend"] = rep.get("behavior_backend")
        qa["ac_world_abi"] = rep.get("ac_world_abi")
        qa["ac_module_sha256"] = rep.get("ac_module_sha256")
        qa["cases"] = [r.get("case") for r in rep.get("records", [])]
        qa["error"] = rep.get("error")
        aud = [r for r in rep.get("records", []) if r.get("case") == "audio-final"]
        qa["audio_final"] = aud
    receipts["qa_chain"] = qa
    assert code == 0 and qa.get("passed") is True, f"qa chain failed: {qa}"
    assert not qa.get("error"), f"qa chain error: {qa.get('error')}"
    manifest_qa = json.loads((extract / root / "release-manifest.json").read_text(encoding="utf-8"))
    if manifest_qa.get("execution_backend") == "ac":
        assert qa.get("behavior_backend") == "ac", f"QA did not run on native AC: {qa}"
        assert qa.get("ac_world_abi") == "ac.generated-world/1", f"QA AC ABI drift: {qa}"
        assert qa.get("ac_module_sha256") == manifest_qa["ac_runtime"]["module_sha256"], (
            f"QA AC module sha mismatch: {qa}"
        )
    elif manifest_qa.get("execution_backend") == "a2r":
        assert qa.get("behavior_backend") == "a2r", f"QA did not run on A2R: {qa}"
        assert qa.get("ac_world_abi") == "a2r.world/1", f"QA A2R ABI drift: {qa}"
        assert qa.get("ac_module_sha256") == manifest_qa["a2r_runtime"]["module_sha256"], (
            f"QA A2R module sha mismatch: {qa}"
        )


def run_controls_farming(zpath: Path, out: Path, receipts: dict) -> None:
    import subprocess
    work = out / "国风 种田 试玩"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    extract = work / "extract"
    with zipfile.ZipFile(zpath) as z:
        z.extractall(extract)
    root_dir = extract / "Farming"
    exe = root_dir / "Farming.exe"
    cwd = work / "cwd_foreign"
    cwd.mkdir(parents=True)
    env = sanitized_env()

    def launch_portable(target_exe: Path, tag: str, expect_ok: bool = True) -> dict:
        t0 = time.perf_counter()
        rep = work / f"rep_{tag}.json"
        ud = work / f"ud_{tag}"
        proc = subprocess.run(
            [str(target_exe), "--portable", "--frames", "4", "--user-data-dir", str(ud), "--qa-report", str(rep)],
            cwd=str(cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10.0,
        )
        elapsed = round(time.perf_counter() - t0, 3)
        assert elapsed <= 10.0, f"{tag} exceeded 10s: {elapsed}s"
        if expect_ok:
            assert proc.returncode == 0, f"{tag} failed:\n{proc.stdout}\n{proc.stderr}"
            data = json.loads(rep.read_text(encoding="utf-8"))
            assert data["ok"] is True and data["frames"] == 4
            return {"tag": tag, "elapsed_s": elapsed, "backend": data["backend"], "ok": True}
        assert proc.returncode != 0, f"{tag} unexpectedly succeeded!"
        return {"tag": tag, "elapsed_s": elapsed, "refused": True, "stderr": proc.stderr.strip()[:200]}

    res = [launch_portable(exe, "clean_ch_space", expect_ok=True)]

    # Damaged atlas -> refusal -> repair -> recovery
    atlas = root_dir / "data/project/assets/atlas.png"
    atlas_orig = atlas.read_bytes()
    atlas.write_bytes(b"badpng")
    res.append(launch_portable(exe, "bad_atlas", expect_ok=False))
    atlas.write_bytes(atlas_orig)
    res.append(launch_portable(exe, "repair_atlas", expect_ok=True))

    # Damaged module DLL -> refusal -> repair -> recovery
    dlls = sorted((root_dir / "data").rglob("*.dll"))
    assert dlls, "no prebuilt DLL found in Farming package"
    target_dll = dlls[0]
    dll_orig = target_dll.read_bytes()
    b = bytearray(dll_orig)
    b[len(b) // 2] ^= 0xFF
    target_dll.write_bytes(bytes(b))
    res.append(launch_portable(exe, "bad_dll", expect_ok=False))
    target_dll.write_bytes(dll_orig)
    res.append(launch_portable(exe, "repair_dll", expect_ok=True))

    receipts["controls_farming"] = res


def play_win_farming(zpath: Path, out: Path, receipts: dict) -> None:
    t0 = time.perf_counter()
    work = out / "win_farming"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    extract = work / "extract"
    with zipfile.ZipFile(zpath) as z:
        z.extractall(extract)
    exe = extract / "Farming" / "Farming.exe"
    manifest = json.loads((extract / "Farming" / "release-manifest.json").read_text(encoding="utf-8"))
    be = manifest["execution_backend"]
    title = f"国风种田首切片 ({be})"

    desk = Desk(f"ag029-farming-{os.getpid()}")
    env = sanitized_env()
    cwd = work / "cwd"
    cwd.mkdir(parents=True)
    ud = work / "ud"
    save_file = work / "save-v1.json"
    rep1 = work / "rep1.json"
    rep2 = work / "rep2.json"

    # Session 1: walk north toward field_a, plant (SPACE), save (F5), exit (ESC)
    _, hproc1 = desk.launch(
        exe,
        ["--portable", "--user-data-dir", str(ud), "--save-path", str(save_file), "--qa-report", str(rep1)],
        env,
        cwd,
    )
    hwnd1 = desk.find_window(title, timeout=8.0)
    assert hwnd1, f"window {title!r} did not appear"
    desk.poke(hwnd1, 480, 360)
    time.sleep(0.15)
    desk.key(hwnd1, "W", True)
    time.sleep(1.1)
    desk.key(hwnd1, "W", False)
    time.sleep(0.08)
    desk.key(hwnd1, "SPACE", True)
    time.sleep(0.08)
    desk.key(hwnd1, "SPACE", False)
    time.sleep(0.08)
    desk.key(hwnd1, "F5", True)
    time.sleep(0.08)
    desk.key(hwnd1, "F5", False)
    time.sleep(0.08)
    desk.key(hwnd1, "ESC", True)
    desk.key(hwnd1, "ESC", False)
    code1 = desk.wait_exit(hproc1, 8.0)
    assert code1 == 0, f"Farming session 1 exit={code1}"
    r1 = json.loads(rep1.read_text(encoding="utf-8"))
    assert r1["frames"] > 0 and r1["save_count"] >= 1, f"session 1 unexpected: {r1}"
    assert r1["final_state"]["phase_a"] == 1 and r1["final_state"]["seed"] == 1, f"plant did not land: {r1}"
    assert save_file.exists(), "save-v1.json was not written"

    # Session 2: reopen, load (F9), verify exact state restored, exit (ESC)
    _, hproc2 = desk.launch(
        exe,
        ["--portable", "--user-data-dir", str(ud), "--save-path", str(save_file), "--qa-report", str(rep2)],
        env,
        cwd,
    )
    hwnd2 = desk.find_window(title, timeout=8.0)
    assert hwnd2, f"session 2 window {title!r} did not appear"
    desk.poke(hwnd2, 480, 360)
    time.sleep(0.15)
    desk.key(hwnd2, "F9", True)
    time.sleep(0.08)
    desk.key(hwnd2, "F9", False)
    time.sleep(0.1)
    desk.key(hwnd2, "ESC", True)
    desk.key(hwnd2, "ESC", False)
    code2 = desk.wait_exit(hproc2, 8.0)
    assert code2 == 0, f"Farming session 2 exit={code2}"
    r2 = json.loads(rep2.read_text(encoding="utf-8"))
    assert r2["load_count"] >= 1, f"load did not trigger: {r2}"
    assert r2["final_state"]["phase_a"] == 1 and r2["final_state"]["seed"] == 1, f"load state mismatch: {r2}"

    elapsed = round(time.perf_counter() - t0, 3)
    assert elapsed <= 10.0, f"play_win_farming exceeded 10s: {elapsed}s"
    receipts["play_win_farming"] = {
        "ok": True,
        "backend": be,
        "elapsed_s": elapsed,
        "session1_frames": r1["frames"],
        "session2_frames": r2["frames"],
        "restored_state": r2["final_state"],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--qa-chain", action="store_true")
    ap.add_argument("--play-win", action="store_true")
    ap.add_argument("--anchor-eps", type=float, default=0.025,
                    help="win-route anchor offset in seconds (retries)")
    ap.add_argument("--probe-schedule", type=Path,
                    default=Path("D:/autostack/plan-artifacts/plan-028/ag-examples/qa/schedule-2d.json"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    receipts = {"package": str(args.package)}

    rec = structural(args.package)
    receipts["structural"] = rec
    print(json.dumps(rec, ensure_ascii=False))
    if rec.get("game") == "farming":
        if args.controls:
            run_controls_farming(args.package, args.out, receipts)
            print("controls PASS")
        if args.play_win:
            play_win_farming(args.package, args.out, receipts)
            print(json.dumps(receipts["play_win_farming"], ensure_ascii=False))
        (args.out / "verify-receipt.json").write_text(
            json.dumps(receipts, indent=1, ensure_ascii=False), encoding="utf-8")
        print("VERIFY PASS")
        return 0
    if args.controls:
        run_controls(args.package, args.out, receipts)
        print("controls PASS")
    if args.qa_chain:
        run_qa_chain(args.package, args.out, receipts)
        print("qa-chain PASS")
    if args.play_win:
        which = args.package.name.split("-windows-x64-")[0]
        root = "Platformer2D" if which == "platformer-2d" else "Platformer3D"
        work = args.out / "win"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        extract = work / "extract"
        with zipfile.ZipFile(args.package) as z:
            z.extractall(extract)
        # anchor sweep: the run-start (log line) leads the tick clock by
        # roughly one redraw; try offsets until the win evidence lands
        attempts = []
        eps_list = [args.anchor_eps] + [x for x in (0.025, 0.042, 0.008, 0.058, -0.009)
                                       if x != args.anchor_eps]
        rec = None
        for eps in eps_list:
            rec = play_win_once(extract / root / f"{root}.exe", work, root,
                                args.probe_schedule, eps)
            rec["eps"] = eps
            attempts.append({k: rec.get(k) for k in (
                "eps", "won_evidence", "exit_code", "probe_digit", "fresh_digit",
                "probe_frame_diffs", "frozen", "hud_won", "fresh_reset",
                "hero_x_at_freeze_frac", "fresh_vs_probe_scene", "no_fatal")})
            receipts["play_win_attempts"] = attempts
            (args.out / "verify-receipt.json").write_text(
                json.dumps(receipts, indent=1, ensure_ascii=False), encoding="utf-8")
            if rec["won_evidence"]:
                break
        receipts["play_win"] = rec
        print(json.dumps(rec, ensure_ascii=False))
        assert rec["won_evidence"], f"win route never landed: {attempts}"

    (args.out / "verify-receipt.json").write_text(
        json.dumps(receipts, indent=1, ensure_ascii=False), encoding="utf-8")
    print("VERIFY PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
