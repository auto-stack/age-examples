#!/usr/bin/env python3
"""PLAN-877 acceptance harness: runs the frozen per-subentry oracles.

Usage:
  python tools/verify_examples.py --engine <autographics-authoring.exe> [--only g01]

The engine identity must match engine-lock.json. Every engine run uses the
public CLI only (--open/--behavior/--behavior-api/--frames/--report/--inspect;
probe flags where the contract names them). Reports and PNGs are written under
a fresh plan-artifacts directory; previews/<slug>/acceptance.json receives a
facts-only summary (hashes/counts/booleans, no absolute paths). Exit 0 iff all
requested subentries pass.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "gallery", Path(__file__).resolve().parent / "gallery.py")
gallery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gallery)

ROOT = Path(__file__).resolve().parents[1]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_png_rgba(data: bytes) -> tuple[int, int, list[bytes]]:
    """Decode an 8-bit non-interlaced PNG (color types 2/6) into RGBA rows."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, width, height, ctype, rows = 8, 0, 0, 0, []
    idat = b""
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, ctype = struct.unpack(">IIBB", chunk[:10])
            assert depth == 8 and ctype in (2, 6), (width, height, depth, ctype)
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        pos += 12 + length
    raw = zlib.decompress(idat)
    bpp = 4 if ctype == 6 else 3
    stride = width * bpp
    prev = bytes(stride)
    offset = 0
    for _ in range(height):
        filter_ = raw[offset]
        offset += 1
        line = bytearray(raw[offset:offset + stride])
        offset += stride
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if filter_ == 1:
                line[i] = (line[i] + a) & 0xFF
            elif filter_ == 2:
                line[i] = (line[i] + b) & 0xFF
            elif filter_ == 3:
                line[i] = (line[i] + (a + b) // 2) & 0xFF
            elif filter_ == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        if bpp == 3:  # expand to RGBA
            row = bytearray()
            for x in range(width):
                row += line[x * 3:x * 3 + 3] + b"\xff"
            rows.append(bytes(row))
        else:
            rows.append(bytes(line))
        prev = bytes(line)
    return width, height, rows


def count_color(rows, rgb, tol=3):
    n = 0
    for row in rows:
        for x in range(0, len(row), 4):
            if all(abs(row[x + k] - rgb[k]) <= tol for k in range(3)):
                n += 1
    return n


def centroid_x(rows, rgb, tol=3):
    sx = s = 0
    for y, row in enumerate(rows):
        for x in range(0, len(row), 4):
            if all(abs(row[x + k] - rgb[k]) <= tol for k in range(3)):
                sx += x // 4
                s += 1
    return sx / s if s else None


class Runner:
    def __init__(self, engine: Path, runner_sha: str, out: Path,
                 window_helper: list[str] | None = None):
        self.engine = engine
        self.sha = runner_sha
        self.out = out
        self.window_helper = window_helper or []

    ENV_FLAKY = ("occluded by another process", "refuse another process's window",
                 "native fixture pointer unreachable", "spatial timeout",
                 "probe incomplete", "did not reach")

    def run_bounded(self, scene: Path | None, frames: int | None = 90, report: str = "r",
                    behavior: tuple[Path, str] | None = None, extra: list[str] | None = None,
                    timeout: int = 150, retries: int = 0) -> dict:
        """Run the public CLI once (+ bounded retries for documented desktop
        races with overlay windows; the attempt number lands in the record)."""
        data = None
        for attempt in range(1 + retries):
            name = report if attempt == 0 else f"{report}-retry{attempt}"
            data = self._run_once(scene, frames, name, behavior, extra, timeout)
            data["_attempt"] = attempt
            err = data.get("error") or ""
            if data["_exit"] == 0 or not extra or not any(k in err for k in self.ENV_FLAKY):
                return data
        return data

    def _run_once(self, scene: Path | None, frames: int | None, name: str,
                  behavior, extra, timeout: int) -> dict:
        rpt = (self.out / f"{name}.json").resolve()
        assert not rpt.exists(), f"fresh report required: {rpt}"
        argv = [str(self.engine), "--report", str(rpt)]
        if scene is not None:
            argv += ["--open", str(scene.resolve())]
        if frames is not None:
            argv += ["--frames", str(frames)]
        if behavior is not None:
            argv += ["--behavior", str(behavior[0].resolve()), "--behavior-api", behavior[1]]
        if extra:
            argv += extra
        import os
        env = dict(os.environ, RUST_MIN_STACK="16777216")
        if self.window_helper and extra:
            # probe runs on a busy desktop: raise the engine's own window via
            # the wrapper (only the child PID's window is touched)
            argv = [*self.window_helper, *argv]
        proc = subprocess.run(argv, env=env, capture_output=True, timeout=timeout)
        if not rpt.exists():
            # child died before writing a report (e.g. early init failure):
            # synthesize a failed record instead of crashing the harness
            data = {"schema": "autographics-authoring-report/1", "passed": False,
                    "error": f"no report written; stderr: "
                             f"{proc.stderr.decode('utf-8', 'replace')[:200]}"}
        else:
            # PLAN-026 T-06: a fresh report can briefly stay locked by a
            # kernel/AV handle on Windows right after the engine exits;
            # bounded retry instead of failing the whole battery on it.
            # (The earlier candidate-C failures were a different cause: the
            # windowed driver binary writes a directory-form report; the
            # runner for these batteries is the authoring binary.)
            import time
            data = None
            for attempt in range(5):
                try:
                    data = json.loads(rpt.read_text(encoding="utf-8"))
                    break
                except PermissionError:
                    if attempt == 4:
                        raise
                    time.sleep(0.4 * (attempt + 1))
        data["_exit"] = proc.returncode
        data["_stderr"] = proc.stderr.decode("utf-8", "replace")[:400]
        data["_png"] = str(rpt.with_suffix(".png").resolve())
        return data

    def inspect(self, scene: Path) -> dict:
        import os
        env = dict(os.environ, RUST_MIN_STACK="16777216")
        proc = subprocess.run([str(self.engine), "--inspect", str(scene.resolve())],
                              env=env, capture_output=True, timeout=60)
        assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[:300]
        return json.loads(proc.stdout.decode("utf-8"))

    def png(self, data: dict):
        _, _, rows = load_png_rgba(Path(data["_png"]).read_bytes())
        return rows

    def require(self, cond, msg, records):
        if not cond:
            raise AssertionError(msg)
        records.append(msg if isinstance(msg, str) else "ok")


# ---------------------------------------------------------------- oracles

def classify(rows):
    """Relative color-class pixel counts over the 2D portal (0..800 x 0..400).

    The render pipeline applies its own color conversion, so oracles classify
    measured pixels (dominant-channel thresholds, tuned so that the measured
    red-over-blue / blue-over-red blends fall into `other`) instead of
    predicting absolute values. Returns class counts plus the top non-bg
    `other` colors for blend comparisons.
    """
    blue = red = green = yellow = 0
    top = {}
    for y in range(0, 400, 2):
        row = rows[y]
        for x in range(0, 800, 2):
            r, g, b = row[x * 4], row[x * 4 + 1], row[x * 4 + 2]
            c = (r, g, b)
            top[c] = top.get(c, 0) + 1
            if b > r + 40 and b > g + 40 and b > 120:
                blue += 1
            elif r > g + 40 and r > b + 40 and r > 150:
                red += 1
            elif g > r + 20 and g > b + 20 and g > 100:
                green += 1
            elif r > 150 and g > 150 and b < 100:
                yellow += 1
    others = sorted(((n, c) for c, n in top.items()
                     if c != (39, 48, 56)
                     and not (c[2] > c[0] + 40 and c[2] > c[1] + 40 and c[2] > 120)
                     and not (c[0] > c[1] + 40 and c[0] > c[2] + 40 and c[0] > 150)
                     and not (c[1] > c[0] + 20 and c[1] > c[2] + 20 and c[1] > 100)
                     and not (c[0] > 150 and c[1] > 150 and c[2] < 100)), reverse=True)
    return {"blue": blue, "red": red, "green": green, "yellow": yellow,
            "blend_top": others[0] if others else (0, None)}


def verify_g01(r: Runner, example_dir: Path, rec: list) -> dict:
    base_dir = example_dir / "g01-main"
    runs = {"base": r.run_bounded(base_dir / "scene.agscene", report="g01-base")}
    for name in ("v-color", "v-position", "v-order", "v-visible"):
        runs[name] = r.run_bounded(base_dir / "variants" / f"{name}.agscene", report=f"g01-{name}")
    r.require(r.runs_ok(runs["base"]), "g01 base run passed", rec)
    caps = {k: v["two"] for k, v in runs.items()}
    r.require(len(set(caps.values())) == len(caps), "g01 five captures pairwise distinct", rec)
    cls = {k: classify(r.png(v)) for k, v in runs.items()}
    b = cls["base"]
    r.require(b["blue"] > 150, f"g01 base blue quad visible ({b['blue']})", rec)
    r.require(b["red"] > 80, f"g01 base semi-red circle visible ({b['red']})", rec)
    r.require(b["green"] > 80, f"g01 base green alpha circle visible ({b['green']})", rec)
    r.require(b["yellow"] < 10, "g01 base yellow hidden", rec)
    r.require(b["blend_top"][0] >= 25,
              f"g01 base equal-alpha overlap blend present {b['blend_top']}", rec)
    vo = cls["v-order"]
    r.require(vo["blend_top"][1] != b["blend_top"][1] and vo["blend_top"][0] >= 25,
              f"g01 v-order blend flips to the other layer {b['blend_top']}->{vo['blend_top']}", rec)
    vc = cls["v-color"]
    r.require(vc["blue"] < 10, "g01 v-color blue gone", rec)
    r.require(vc["green"] > b["green"] + 100, f"g01 v-color quad recolored green ({vc['green']})", rec)
    vp = cls["v-position"]
    r.require(vp["blend_top"][0] < 10 and vp["blue"] > 150,
              f"g01 v-position overlap removed: blend gone ({vp['blend_top']}), blue kept ({vp['blue']})", rec)
    vv = cls["v-visible"]
    r.require(vv["yellow"] > 25 and b["yellow"] < 10,
              f"g01 v-visible yellow shown ({b['yellow']}->{vv['yellow']})", rec)
    return {"captures": caps,
            "classes": {k: {kk: vv2 for kk, vv2 in v.items()} for k, v in cls.items()}}


def verify_g02(r: Runner, example_dir: Path, rec: list) -> dict:
    p = example_dir / "g02-main"
    run = r.run_bounded(p / "scene.agscene", report="g02-base")
    r.require(r.runs_ok(run), "g02 base run passed", rec)
    rows = r.png(run)
    red = green = 0
    for y in range(0, len(rows), 2):
        row = rows[y]
        for x in range(0, 800, 2):
            rr, gg, bb = row[x * 4], row[x * 4 + 1], row[x * 4 + 2]
            if rr > 150 and rr > gg + 60 and rr > bb + 60:
                red += 1
            elif gg > 150 and gg > rr + 60 and gg > bb + 60:
                green += 1
    r.require(red > 20, f"g02 red part rendered ({red})", rec)
    r.require(green > 20, f"g02 green part rendered ({green})", rec)
    ins = r.inspect(p / "scene.agscene")
    r.require(ins["document"] == run["document"],
              "g02 inspect reopen document == report document", rec)
    return {"capture_three": run["three"], "inspect_hash": ins["hash"],
            "red_px": red, "green_px": green}


def verify_g03(r: Runner, example_dir: Path, slug: str, rec: list) -> dict:
    out = {}
    for sub, project, parent_axis, moved_delta, base_world in [
        ("2d", "g03-2d", 0, 20.0, (35.0, 5.0)),
        ("3d", "g03-3d", 0, 2.0, (1.8, 1.0)),
    ]:
        p = example_dir / project
        base = r.inspect(p / "scene.agscene")
        deep = next(o for o in base["world"] if o["id"] == 2)
        r.require(abs(deep["translation"][0] - base_world[0]) < 1e-3
                  and abs(deep["translation"][1] - base_world[1]) < 1e-3,
                  f"g03/{sub} deep node world = chain sum {deep['translation'][:2]}", rec)
        moved = r.inspect(p / "variants" / "v-parent.agscene")
        deep_m = next(o for o in moved["world"] if o["id"] == 2)
        r.require(abs(deep_m["translation"][0] - (base_world[0] + moved_delta)) < 1e-3,
                  f"g03/{sub} parent move moves descendant {deep_m['translation'][:2]}", rec)
        hidden = r.inspect(p / "variants" / "v-hidden.agscene")
        deep_h = next(o for o in hidden["world"] if o["id"] == 2)
        r.require(deep_h["visible"] is False, f"g03/{sub} hidden parent hides descendant (world flag)", rec)
        run0 = r.run_bounded(p / "scene.agscene", report=f"g03-{sub}-base")
        runh = r.run_bounded(p / "variants" / "v-hidden.agscene", report=f"g03-{sub}-hidden")
        r.require(r.runs_ok(run0) and r.runs_ok(runh), f"g03/{sub} bounded runs passed", rec)
        cap = {sub: run0["three" if sub == "3d" else "two"],
               sub + "-hidden": runh["three" if sub == "3d" else "two"]}
        r.require(cap[sub] != cap[sub + "-hidden"], f"g03/{sub} hidden capture differs", rec)
        r.require(run0["document"] == base["document"],
                  f"g03/{sub} bounded run left document unchanged (Stop restore)", rec)
        out[sub] = {"world_checked": True, "captures": cap}
    return out


def verify_g04(r: Runner, example_dir: Path, rec: list) -> dict:
    out = {}
    # 2D: the full 20-phase probe drives the PROJECT scene directly (no save
    # phase in this probe, so an opened file works).
    p2 = example_dir / "g04-2d"
    run = r.run_bounded(p2 / "scene.agscene", frames=None, report="g04-2d",
                        extra=["--viewport2d-check"], timeout=180, retries=2)
    r.require(r.probe_ok(run), "g04/2d viewport2d probe passed on project scene", rec)
    r.require(run["viewport2d_phase"] == 20, f"g04/2d phase {run['viewport2d_phase']}==20", rec)
    r.require(len(run.get("viewport2d_records", [])) >= 2, "g04/2d probe records present", rec)
    partial = r.run_bounded(p2 / "scene.agscene", frames=1, report="g04-2d-partial",
                            extra=["--viewport2d-check"])
    r.require(not r.runs_ok(partial), "g04/2d partial frame run must fail", rec)
    smoke2 = r.run_bounded(p2 / "scene.agscene", frames=60, report="g04-2d-smoke")
    r.require(r.runs_ok(smoke2), "g04/2d normal-launch smoke passed", rec)
    out["2d"] = {"phase": run["viewport2d_phase"], "project_scene": True}

    # 3D: the probe's save phase assumes the unsaved default document (857
    # calibration): it undoes before saving, which returns an opened file to
    # its saved state where Save is a no-op. The 17-phase capability run
    # therefore drives the default document (engine-level evidence), while
    # the project scene gets a real-launch smoke run.
    run3 = r.run_bounded(None, frames=None,
                         report="g04-3d", extra=["--viewport3d-check"], timeout=180, retries=2)
    r.require(r.probe_ok(run3), "g04/3d viewport3d probe passed (34 steps incl. save->reopen+play-restore)", rec)
    r.require(run3["viewport3d_phase"] == 34, f"g04/3d phase {run3['viewport3d_phase']}==34", rec)
    partial3 = r.run_bounded(example_dir / "g04-3d" / "scene.agscene", frames=1, report="g04-3d-partial",
                             extra=["--viewport3d-check"])
    r.require(not r.runs_ok(partial3), "g04/3d partial frame run must fail", rec)
    smoke3 = r.run_bounded(example_dir / "g04-3d" / "scene.agscene", frames=60, report="g04-3d-smoke")
    r.require(r.runs_ok(smoke3), "g04/3d normal-launch smoke passed", rec)
    out["3d"] = {"phase": run3["viewport3d_phase"], "project_scene": False}
    return out


def verify_g05(r: Runner, example_dir: Path, rec: list) -> dict:
    out = {}
    import shutil as _sh
    import tempfile as _tf
    for sub, project, space in [("2d", "g05-2d", "2"), ("3d", "g05-3d", "3")]:
        src = example_dir / project
        with _tf.TemporaryDirectory() as td:
            # probes with --segment-update re-save the bound behavior into the
            # opened scene: run them on throwaway copies (the engine checker
            # does the same), exporting an embedded-binding scene first.
            work = Path(td) / project
            _sh.copytree(src, work)
            scene = work / "scene.agscene"
            export_dir = work / "export"
            export_dir.mkdir()
            seg = r.run_bounded(scene, frames=None, report=f"g05-{sub}-seg",
                                behavior=(work / "segment.at", "v3"),
                                extra=["--segment-check", "--spatial-space", space,
                                       "--segment-update",
                                       "--segment-saveas", str(export_dir / "scene.agscene")],
                                timeout=180, retries=2)
            r.require(r.probe_ok(seg), f"g05/{sub} segment probe passed", rec)
            r.require(seg["spatial_phase"] == 14, f"g05/{sub} segment phase 14", rec)
            trace = [x for x in seg.get("spatial_records", []) if x.get("case") == "segment-trace"]
            r.require(len(trace) >= 1, f"g05/{sub} segment-trace records {len(trace)}", rec)
            exported = export_dir / "scene.agscene"
            r.require(exported.is_file(), f"g05/{sub} segment saveas export exists", rec)
            swe = r.run_bounded(scene, frames=None, report=f"g05-{sub}-sweep",
                                behavior=(work / "sweep.at", "v4"),
                                extra=["--sweep-check", "--spatial-space", space,
                                       "--sweep-update",
                                       "--sweep-saveas", str(export_dir / "sweep-scene.agscene")],
                                timeout=180, retries=2)
            r.require(r.probe_ok(swe), f"g05/{sub} sweep probe passed", rec)
            r.require(swe["spatial_phase"] == 14, f"g05/{sub} sweep phase 14", rec)
            changed = r.run_bounded(exported, frames=None, report=f"g05-{sub}-changed",
                                    behavior=(work / "variants" / "segment-changed.at", "v3"),
                                    extra=["--segment-check", "--spatial-space", space,
                                           "--segment-update", "--spatial-narrow"], timeout=180, retries=2)
            r.require(r.probe_ok(changed), f"g05/{sub} changed script still consistent", rec)
            def _trace_src(d):
                for x in d.get("spatial_records", []):
                    if x.get("case") == "segment-trace":
                        return x.get("source")
                return None
            src_h, ch_h = _trace_src(seg), _trace_src(changed)
            r.require(src_h and ch_h and src_h != ch_h,
                      f"g05/{sub} changed script source hash differs ({src_h} vs {ch_h})", rec)
            partial = r.run_bounded(scene, frames=1, report=f"g05-{sub}-partial",
                                    behavior=(work / "segment.at", "v3"),
                                    extra=["--segment-check", "--spatial-space", space])
            r.require(not r.runs_ok(partial), f"g05/{sub} partial must fail", rec)
        out[sub] = {"traces": len(trace)}
    return out


def verify_g06(r: Runner, example_dir: Path, rec: list) -> dict:
    out = {}
    runs = {}
    for layout in ("layout-a", "layout-b"):
        p = example_dir / layout
        run = r.run_bounded(p / "scene.agscene", frames=None, report=f"g06-{layout}",
                            behavior=(p / "main.at", "character"),
                            extra=["--character-check"], timeout=300, retries=2)
        r.require(r.probe_ok(run), f"g06/{layout} character probe passed (real OS input)", rec)
        r.require(run["character_phase"] == 10, f"g06/{layout} character phase 10", rec)
        cases = {x.get("case") for x in run.get("character_records", [])}
        r.require({"started", "d-down", "moved-right", "jumped", "blur-cleared",
                   "stopped", "completed"} <= cases,
                  f"g06/{layout} full event record set {sorted(cases)}", rec)
        runs[layout] = run
    # Layout contrast: the two layouts are genuinely different geometry
    # (identical probe input runs green on both, but the scenes themselves differ).
    ia = r.inspect(example_dir / "layout-a" / "scene.agscene")
    ib = r.inspect(example_dir / "layout-b" / "scene.agscene")
    r.require(ia["document"] != ib["document"] and ia["hash"] != ib["hash"],
              "g06 layout-a vs layout-b scene geometry genuinely differs", rec)
    moved = lambda run: next(x["x"] for x in run["character_records"] if x.get("case") == "moved-right")
    r.require(0.5 < moved(runs["layout-a"]) < 4.0,
              f"g06 layout-a held-move displacement {moved(runs['layout-a']):.3f}", rec)
    # Speed contrast: identical probe input, speed 4 vs 5 -> different displacement.
    fast = r.run_bounded(example_dir / "layout-a" / "scene.agscene", frames=None,
                         report="g06-fast",
                         behavior=(example_dir / "layout-a" / "main-fast.at", "character"),
                         extra=["--character-check"], timeout=300, retries=2)
    r.require(r.probe_ok(fast), "g06 main-fast (speed 5) probe passed", rec)
    r.require(abs(moved(fast) - moved(runs["layout-a"])) > 0.05,
              f"g06 speed 4->5 displacement genuinely differs "
              f"({moved(runs['layout-a']):.3f} vs {moved(fast):.3f})", rec)
    out = {"layouts": {k: run["character_phase"] for k, run in runs.items()},
           "fast_phase": fast["character_phase"],
           "moved": {"layout-a": moved(runs["layout-a"]), "fast": moved(fast)}}
    return out


def tamper_negative(r: Runner, example_dir: Path, rec: list) -> None:
    """A single-byte corrupted asset copy must be refused by the engine."""
    with tempfile.TemporaryDirectory() as td:
        copy_dir = Path(td) / "g02-main"
        src = example_dir / "g02-main"
        shutil.copytree(src, copy_dir)
        glb = next(copy_dir.glob("assets/*.glb"))
        blob = bytearray(glb.read_bytes())
        blob[len(blob) // 2] ^= 0xFF
        glb.write_bytes(bytes(blob))
        import os
        env = dict(os.environ, RUST_MIN_STACK="16777216")
        proc = subprocess.run([str(r.engine), "--inspect", str(copy_dir / "scene.agscene")],
                              env=env, capture_output=True, timeout=60)
        r.require(proc.returncode != 0, "g02 tampered asset refused by engine", rec)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", required=True)
    ap.add_argument("--only", default=None, help="restrict to one logical id, e.g. g01")
    ap.add_argument("--window-helper", default=None,
                    help="optional command wrapper (e.g. a local topmost helper) "
                         "applied to probe runs on busy desktops")
    args = ap.parse_args()
    lock = gallery.load_engine_lock(ROOT)
    engine = Path(args.engine).resolve()
    if not gallery.is_regular(engine):
        print(f"engine missing: {engine}", file=sys.stderr)
        return 2
    if gallery.sha256_file(engine) != lock["runner"]["sha256"]:
        print("engine identity != engine-lock", file=sys.stderr)
        return 2
    out_dir = ROOT / "previews" / "_work"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    helper = [sys.executable, args.window_helper] if args.window_helper else None
    r = Runner(engine, lock["runner"]["sha256"], out_dir, window_helper=helper)
    # Plain runs: the legacy `passed` flag stays false without probes; the gate
    # is exit code + error + runner identity. Probe runs additionally require
    # passed==true plus their phase completion (asserted per suite).
    r.runs_ok = lambda d: d["_exit"] == 0 and d.get("error") is None \
        and d.get("runner_sha256") == lock["runner"]["sha256"]
    r.probe_ok = lambda d: r.runs_ok(d) and d.get("passed") is True
    r.source_hash = lambda d: (d.get("spatial_records") or [{}])[0].get("source", {}).get("user_hash")
    catalog = gallery.load_catalog(ROOT)
    results = {}
    failures = []
    suites = {
        "g01": lambda ex, rec: verify_g01(r, ex, rec),
        "g02": lambda ex, rec: (verify_g02(r, ex, rec), tamper_negative(r, ex, rec))[0],
        "g03": lambda ex, rec: verify_g03(r, ex, "g03", rec),
        "g04": lambda ex, rec: verify_g04(r, ex, rec),
        "g05": lambda ex, rec: verify_g05(r, ex, rec),
        "g06": lambda ex, rec: verify_g06(r, ex, rec),
    }
    for row in catalog["logical_ids"]:
        gid = row["id"]
        if args.only and gid != args.only:
            continue
        slug = row["slug"]
        # PLAN-880: examples selecting their own engine lock are verified by
        # tools/verify_gyb.py (windowless consumer adapter), not by this
        # 861-engine harness.
        meta = json.loads((ROOT / "examples" / slug / "example.json").read_text(encoding="utf-8"))
        if meta["engine"]["lock"] != gallery.ROOT_LOCK:
            print(f"SKIP {gid}: engine lock {meta['engine']['lock']} -> tools/verify_gyb.py")
            continue
        ex_dir = ROOT / "examples" / slug
        rec: list = []
        try:
            results[gid] = suites[gid](ex_dir, rec)
            results[gid]["_records"] = rec
            print(f"PASS {gid}: {len(rec)} oracle assertions")
        except Exception as e:  # noqa: BLE001 — acceptance harness reports all failures
            results[gid] = {"_records": rec, "_error": str(e)[:300]}
            print(f"FAIL {gid}: {e}")
            failures.append(gid)
    for row in catalog["logical_ids"]:
        gid = row["id"]
        if gid not in results:
            continue
        slug = row["slug"]
        acc_path = ROOT / "previews" / slug / "acceptance.json"
        acc_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema": "ag-examples.acceptance/1",
                   "engine_runner_sha256": lock["runner"]["sha256"],
                   "subentries": {}}
        body = {k: v for k, v in results[gid].items() if not k.startswith("_")}
        for sub in json.loads((ROOT / "examples" / slug / "example.json").read_text(encoding="utf-8"))["subentries"]:
            payload["subentries"][sub["id"]] = {
                "passed": gid not in failures,
                "oracles": [{"name": "verify_examples", "passed": gid not in failures}],
            }
        payload["summary"] = body
        acc_path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    if failures:
        print(f"FAILED: {failures}")
        return 1
    print("ALL REQUESTED SUITES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
