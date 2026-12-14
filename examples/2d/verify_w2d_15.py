#!/usr/bin/env python3
"""Automated W2D-15 Grand Gate:
  1) Runs age-2d-studio.exe 3.0 on a temp copy of tileset_bake_pck_vfs_2d
     (viewport pan/zoom, pick, gizmo drag, .scene2d.json round-trip, debug overlay, ExportPck)
  2) Copies ONLY demo_bundle.pck into an empty isolated dir and boots age-2d-window.exe --pck
     verifying vfs_source_kind == 'pck', baked polygons, SceneTile instances, and distinct PNGs
  3) Runs windrest-haven-runner unit tests (>= 73/73) + zero-warning --release build
  4) Optionally chains verify_w2d_14b.py unless --skip-chains is passed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_bin(auto_ui: Path, name: str) -> Path:
    candidates = [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / name,
        auto_ui / "target" / "release" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"missing release binary {name} in {candidates}")


def _check_png(path: Path, min_colors: int = 8) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= min_colors, f"PNG {path} looks blank ({n_colors} colors < {min_colors})"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    demo_dir = AGE_EXAMPLES / "examples" / "2d" / "tileset_bake_pck_vfs_2d"
    assert demo_dir.is_dir(), f"missing demo dir: {demo_dir}"

    with tempfile.TemporaryDirectory(prefix="w2d_15_") as tmp:
        tmp_path = Path(tmp)
        work_copy = tmp_path / "studio_work"
        shutil.copytree(demo_dir, work_copy)
        studio_out = tmp_path / "studio_out"
        studio_rep = tmp_path / "studio_report.json"

        print("[1/3] Running age-2d-studio.exe 3.0 script + ExportPck on clean temp copy...")
        proc_studio = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(work_copy),
                "--script",
                str(work_copy / "studio_script.json"),
                "--out-dir",
                str(studio_out),
                "--report",
                str(studio_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_studio.returncode != 0:
            raise AssertionError(
                f"age-2d-studio failed ({proc_studio.returncode}):\n{proc_studio.stdout}\n{proc_studio.stderr}"
            )

        studio_json = json.loads(studio_rep.read_text(encoding="utf-8"))
        assert studio_json.get("pck_verified_entries", 0) >= 6, f"unexpected pck_verified_entries: {studio_json}"
        assert (work_copy / "edited.scene2d.json").is_file(), "SaveScene2d did not produce edited.scene2d.json"
        studio_png = studio_out / "frame_studio3_gizmo_roundtrip.png"
        _check_png(studio_png, min_colors=6)
        pck_src = studio_out / "demo_bundle.pck"
        manifest_src = studio_out / "demo_manifest.json"
        assert pck_src.is_file() and manifest_src.is_file(), "missing packed .pck or manifest"
        print(f"[PASS] Studio 3.0 roundtrip & .pck pack ({studio_json['pck_verified_entries']} entries)")

        print("[2/3] Booting age-2d-window.exe --pck in isolated empty directory (zero loose assets)...")
        isolated_dir = tmp_path / "isolated_pck_only"
        isolated_dir.mkdir(parents=True, exist_ok=True)
        isolated_pck = isolated_dir / "demo_bundle.pck"
        shutil.copy2(pck_src, isolated_pck)

        win_out = isolated_dir / "out"
        win_rep = isolated_dir / "window_report.json"
        proc_win = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(isolated_pck),
                "--out-dir",
                str(win_out),
                "--report",
                str(win_rep),
            ],
            cwd=str(isolated_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_win.returncode != 0:
            raise AssertionError(
                f"age-2d-window --pck failed ({proc_win.returncode}):\n{proc_win.stdout}\n{proc_win.stderr}"
            )

        rep = json.loads(win_rep.read_text(encoding="utf-8"))
        assert rep.get("vfs_source_kind") == "pck", f"expected vfs_source_kind=='pck', got {rep.get('vfs_source_kind')}"
        assert rep.get("vfs_entry_count", 0) >= 6, f"expected vfs_entry_count >= 6, got {rep.get('vfs_entry_count')}"
        assert rep.get("baked_physics_polys", 0) >= 2, f"expected baked_physics_polys >= 2: {rep}"
        assert rep.get("baked_nav_polys", 0) >= 2, f"expected baked_nav_polys >= 2: {rep}"
        assert rep.get("baked_occluder_polys", 0) >= 2, f"expected baked_occluder_polys >= 2: {rep}"
        assert rep.get("scene_tile_instances", 0) >= 2, f"expected scene_tile_instances >= 2: {rep}"

        png1 = win_out / "frame_pck_vfs_tileset_baked.png"
        png2 = win_out / "frame_pck_vfs_alternatives_scenes.png"
        h1 = _check_png(png1, min_colors=8)
        h2 = _check_png(png2, min_colors=8)
        assert h1 != h2, "expected distinct PNGs across actions"
        print(
            f"[PASS] Isolated --pck boot (entries={rep['vfs_entry_count']}, "
            f"phys={rep['baked_physics_polys']}, nav={rep['baked_nav_polys']}, "
            f"occ={rep['baked_occluder_polys']}, scene_tiles={rep['scene_tile_instances']})"
        )

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for src in (studio_png, png1, png2):
                shutil.copy2(src, args.save_shots / src.name)

    env = os.environ.copy()
    env["CARGO_INCREMENTAL"] = "0"
    env["RUSTC_WRAPPER"] = ""
    env["CARGO_BUILD_JOBS"] = "1"
    env.setdefault(
        "CARGO_TARGET_DIR",
        str(AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "target"),
    )

    wr_manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
    print("[3/3] Running windrest-haven-runner >= 73 unit tests & zero-warning --release build...")
    proc_test = subprocess.run(
        ["cargo", "test", "--jobs", "1", "--manifest-path", str(wr_manifest), "--", "--test-threads=1"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_test.returncode != 0:
        raise AssertionError(f"windrest-haven cargo test failed:\n{proc_test.stdout}\n{proc_test.stderr}")
    m = re.search(r"(\d+) passed; (\d+) failed", proc_test.stdout)
    assert m and int(m.group(1)) >= 73 and int(m.group(2)) == 0, (
        f"Expected >= 73 passed, 0 failed:\n{proc_test.stdout}"
    )

    proc_rel = subprocess.run(
        [
            "cargo",
            "build",
            "--jobs",
            "1",
            "--config",
            "profile.release.package.agp.opt-level=1",
            "--config",
            "profile.release.package.windrest-haven-runner.opt-level=1",
            "--manifest-path",
            str(wr_manifest),
            "--release",
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_rel.returncode != 0:
        raise AssertionError(f"windrest-haven --release build failed:\n{proc_rel.stdout}\n{proc_rel.stderr}")
    runner_warns = [
        ln
        for ln in proc_rel.stderr.splitlines()
        if "warning: `windrest-haven-runner`" in ln or ("warning:" in ln and "games\\windrest-haven\\runner" in ln)
    ]
    assert not runner_warns, f"unexpected warnings in windrest-haven-runner:\n{runner_warns}"
    print(f"[PASS] windrest-haven-runner {m.group(1)}/{m.group(1)} tests & zero-warning --release build")

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_14b.py"
        if prev_gate.is_file():
            print("[CHAIN] Running verify_w2d_14b.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_14b failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_14b")

    print("ALL W2D-15 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
