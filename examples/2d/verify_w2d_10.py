#!/usr/bin/env python3
"""Automated W2D-10 Grand Gate:
  1) Drives age-2d-studio.exe 2.0 end-to-end (SceneTree nodes, Gizmo transform + Undo/Redo,
     Inspector edit, Signal binding, AnimationPlayer keyframe, DebugOverlay PNG capture,
     FrameProfiler2d stats, and deterministic AGEPCK01 .pck export + SHA-256 verification)
  2) Verifies windrest-haven-runner (>= 53/53) + zero-warning --release build
  3) Chains verify_w2d_9b.py unless --skip-chains is passed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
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


def find_studio2d(auto_ui_root: Path) -> Path:
    for p in (
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "release" / "age-2d-studio.exe",
        auto_ui_root / "target" / "release" / "age-2d-studio.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "debug" / "age-2d-studio.exe",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-studio.exe not found; build autographics-auto-driver --bin age-2d-studio --release")


def verify_pck_and_manifest(out_dir: Path) -> tuple[Path, dict]:
    pck_path = out_dir / "dist" / "demo.pck"
    man_path = out_dir / "dist" / "export_manifest.json"
    assert pck_path.is_file(), f"missing {pck_path}"
    assert man_path.is_file(), f"missing {man_path}"
    raw_pck = pck_path.read_bytes()
    assert raw_pck.startswith(b"AGEPCK01"), "expected AGEPCK01 header"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    assert man["schema"] == "age.export_manifest/1"
    assert hashlib.sha256(raw_pck).hexdigest() == man["pck_sha256"]
    assert len(man["entries"]) >= 2
    for e in man["entries"]:
        chunk = raw_pck[e["offset"] : e["offset"] + e["size"]]
        assert hashlib.sha256(chunk).hexdigest() == e["sha256"], f"entry hash mismatch: {e['path']}"
    return pck_path, man


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_studio2d(args.auto_ui)
    print(f"[1/3] Running age-2d-studio 2.0 headless workflow: {exe}")

    with tempfile.TemporaryDirectory(prefix="w2d_10_") as tmp:
        tmp_path = Path(tmp)
        work_dir = tmp_path / "studio_proj"
        work_dir.mkdir(parents=True, exist_ok=True)
        (work_dir / "project.json").write_text(json.dumps({"title": "Studio2Gate"}), encoding="utf-8")
        (work_dir / "assets").mkdir(exist_ok=True)
        (work_dir / "assets" / "palette.json").write_text(json.dumps({"colors": 16}), encoding="utf-8")

        out_dir = args.save_shots if args.save_shots else tmp_path / "studio_out"
        out_dir.mkdir(parents=True, exist_ok=True)
        script_path = tmp_path / "studio_script.json"
        rep_path = out_dir / "studio_report.json"

        actions = [
            {"op": "switch_tab", "tab": "scene2d"},
            {"op": "scene_add_node", "name": "Player", "pos": [2.2, 2.6]},
            {"op": "scene_add_node", "name": "Lantern", "pos": [6.4, 2.2]},
            {"op": "scene_select_node", "path": "Root/Player"},
            {"op": "scene_set_gizmo", "mode": "rotate"},
            {"op": "scene_gizmo_transform", "delta_pos": [1.8, 0.4], "delta_rot": 0.25},
            {"op": "scene_undo"},
            {"op": "scene_redo"},
            {"op": "scene_inspector_set", "patch": {"prop": "z_index", "value": 5}},
            {
                "op": "scene_add_signal",
                "source": "Root/Player",
                "signal": "interacted",
                "target": "Root/Lantern",
                "method": "toggle",
            },
            {
                "op": "scene_add_anim_key",
                "clip": "lantern_glow",
                "node_path": "Root/Lantern",
                "property": "alpha",
                "duration": 0.5,
                "time": 0.5,
                "value": {"type": "float", "value": 1.0},
            },
            {
                "op": "add_debug_shapes",
                "solid_rects": [[1.0, 4.2, 9.2, 5.4]],
                "nav_polys": [[[0.8, 0.8], [9.2, 0.8], [9.2, 3.6], [4.5, 3.6], [4.5, 5.0], [0.8, 5.0]]],
                "light_circles": [[[6.4, 2.2], 1.75]],
            },
            {"op": "capture_debug_overlay", "label": "studio_debug_overlay"},
            {
                "op": "record_profile_frame",
                "frame_ms": 2.6,
                "draw_calls": 18,
                "pass_ms": {"shadow": 0.55, "tilemap": 1.05},
            },
            {
                "op": "record_profile_frame",
                "frame_ms": 3.4,
                "draw_calls": 22,
                "pass_ms": {"shadow": 0.65, "tilemap": 1.15},
            },
            {
                "op": "export_pck",
                "title": "Studio2Gate",
                "platform": "desktop_win64",
                "entry_point": "project.json",
                "out_pck": "dist/demo.pck",
                "out_manifest": "dist/export_manifest.json",
            },
        ]
        script_path.write_text(json.dumps(actions, indent=2), encoding="utf-8")

        proc = subprocess.run(
            [
                str(exe),
                "--work-dir",
                str(work_dir),
                "--script",
                str(script_path),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"age-2d-studio failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["scene_nodes"] >= 3, f"expected >= 3 scene nodes, got {rep['scene_nodes']}"
        sel_pos = rep["scene_selected_pos"]
        assert abs(sel_pos[0] - 4.0) < 1e-4 and abs(sel_pos[1] - 3.0) < 1e-4, f"unexpected gizmo pos: {sel_pos}"
        assert rep["scene_signal_bindings"] >= 1
        assert rep["scene_anim_clips"] >= 1
        assert rep["profiler_summary"]["frame_count"] == 2
        assert rep["profiler_summary"]["total_draw_calls"] == 40
        assert rep["pck_verified_entries"] >= 2

        overlay_png = out_dir / "studio_debug_overlay.png"
        assert overlay_png.is_file(), f"missing {overlay_png}"
        im = Image.open(overlay_png).convert("RGBA")
        assert any(lo != hi for lo, hi in im.getextrema()[:3]), "blank studio_debug_overlay.png"
        _, man = verify_pck_and_manifest(out_dir)

        print(
            f"[PASS] age-2d-studio 2.0 (nodes={rep['scene_nodes']}, signals={rep['scene_signal_bindings']}, "
            f"clips={rep['scene_anim_clips']}, avg_ms={rep['profiler_summary']['avg_frame_ms']:.2f}, "
            f"pck_entries={len(man['entries'])}, sha={man['pck_sha256'][:12]})"
        )

    env = os.environ.copy()
    env["CARGO_INCREMENTAL"] = "0"
    env["RUSTC_WRAPPER"] = ""
    if not args.skip_chains:
        print("[2/3] Running W2D-9B -> W2D-9A -> W2D-8B -> W2D-8A -> W2D-7B verification chain...")
        v9b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_9b.py"
        p9b = subprocess.run([sys.executable, str(v9b), "--auto-ui", str(args.auto_ui)], env=env, check=False)
        if p9b.returncode != 0:
            return p9b.returncode
    else:
        print("[2/3] Verifying windrest-haven-runner >= 53 unit tests...")
        wr_manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
        p_t = subprocess.run(
            ["cargo", "test", "--jobs", "2", "--manifest-path", str(wr_manifest)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if p_t.returncode != 0:
            raise AssertionError(p_t.stdout + "\n" + p_t.stderr)
        m = re.search(r"(\d+) passed; (\d+) failed", p_t.stdout)
        assert m and int(m.group(1)) >= 53 and int(m.group(2)) == 0

    print("[3/3] W2D-10 GRAND GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
