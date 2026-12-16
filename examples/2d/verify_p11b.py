#!/usr/bin/env python3
"""Automated P11-B Gate: WindRest Haven Spirit Cave Action Combat, Combo, Dash Afterimage, Parry & Burn (.pck)."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
WINDREST_ROOT = AGE_EXAMPLES / "games" / "windrest-haven"
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_bin(auto_ui: Path, name: str) -> Path:
    for cand in [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / name,
        auto_ui / "target" / "release" / name,
    ]:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"missing release binary {name} under {auto_ui}")


def _check_png(path: Path, expected_size: tuple[int, int], min_colors: int = 24) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= min_colors, f"PNG {path} looks blank ({n_colors} colors)"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    sync_py = WINDREST_ROOT / "tools" / "sync_auto_zones.py"
    build_pck_py = WINDREST_ROOT / "tools" / "build_pck.py"
    assert sync_py.is_file() and build_pck_py.is_file()

    print("[1/4] Verifying WindRest Haven Pure-Auto project & Phase 11 schema...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_sync.returncode == 0, f"sync_auto_zones --check failed:\n{proc_sync.stdout}\n{proc_sync.stderr}"

    with tempfile.TemporaryDirectory(prefix="p11b_gate_") as tmp:
        tmp_path = Path(tmp)
        pck_out = tmp_path / "pack" / "WindRestHavenAuto.pck"
        man_out = tmp_path / "pack" / "WindRestHavenAuto.manifest.json"

        print("[2/4] Packing Zero-Rust WindRestHavenAuto.pck...")
        proc_pack = subprocess.run(
            [
                sys.executable,
                str(build_pck_py),
                "--project",
                str(WINDREST_ROOT),
                "--auto-ui",
                str(args.auto_ui),
                "--pure-auto",
                "--out-pck",
                str(pck_out),
                "--out-manifest",
                str(man_out),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc_pack.returncode == 0, f"build_pck failed:\n{proc_pack.stdout}\n{proc_pack.stderr}"
        man_data = json.loads(man_out.read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in man_data.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in .pck, found: {rust_hits}"

        print("[3/4] Running WindRest Haven Spirit Cave Phase 11 combat sequence...")
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "rep.json"
        scr_path = tmp_path / "scr.json"
        scr_path.write_text(
            json.dumps(
                [
                    {"op": "dispatch_ui_action", "action": "travel_spirit_cave"},
                    {"op": "move", "dx": 1.0, "dy": -0.25, "steps": 6, "dt": 0.04},
                    {"op": "capture", "label": "p11b_01_cave_entry"},
                    {"op": "dispatch_ui_action", "action": "key_attack"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 3, "dt": 0.04},
                    {"op": "dispatch_ui_action", "action": "key_attack"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 2, "dt": 0.02},
                    {"op": "capture", "label": "p11b_02_cave_combo_slash"},
                    {"op": "dispatch_ui_action", "action": "key_dash"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 2, "dt": 0.02},
                    {"op": "capture", "label": "p11b_03_cave_shadow_dash"},
                    {"op": "dispatch_ui_action", "action": "key_parry"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 2, "dt": 0.02},
                    {"op": "capture", "label": "p11b_04_cave_parry_telegraph"},
                    {"op": "dispatch_ui_action", "action": "key_descend"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 4, "dt": 0.02},
                    {"op": "capture", "label": "p11b_05_cave_floor2_descend"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pw = subprocess.run(
            [str(window_exe), "--pck", str(pck_out), "--script", str(scr_path), "--out-dir", str(out_dir), "--report", str(rep_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"windrest p11b failed:\n{pw.stdout}\n{pw.stderr}"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("max_combo_count", 0) >= 2, f"expected cave combo >= 2, got {rep}"
        assert rep.get("slash_arcs_spawned", 0) >= 2, f"expected cave slash arcs >= 2, got {rep}"
        assert rep.get("afterimages_spawned", 0) >= 3, f"expected dash afterimages >= 3, got {rep}"
        assert rep.get("parry_count", 0) >= 1, f"expected parry_count >= 1, got {rep}"
        assert rep.get("telegraphs_shown", 0) >= 1, f"expected telegraphs >= 1, got {rep}"
        assert rep.get("mine_floor", 1) >= 2, f"expected mine_floor >= 2, got {rep}"
        assert any("Burn" in s for s in rep.get("active_statuses", [])), f"expected Burn status, got {rep}"

        labels = [
            "p11b_01_cave_entry",
            "p11b_02_cave_combo_slash",
            "p11b_03_cave_shadow_dash",
            "p11b_04_cave_parry_telegraph",
            "p11b_05_cave_floor2_descend",
        ]
        hashes = [_check_png(out_dir / f"{lbl}.png", (1280, 720)) for lbl in labels]
        assert len(set(hashes)) == 5, f"expected 5 distinct visual states, got hashes={hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in labels:
                shutil.copy2(out_dir / f"{lbl}.png", args.save_shots / f"{lbl}.png")

        print(
            f"  -> OK: combo={rep.get('max_combo_count')}, arcs={rep.get('slash_arcs_spawned')}, "
            f"afterimages={rep.get('afterimages_spawned')}, parry={rep.get('parry_count')}, "
            f"floor={rep.get('mine_floor')}, PNGs=5 (distinct=5)"
        )

    if not args.skip_chains:
        print("[4/4] Chaining verify_p11a, verify_p10b, verify_p9b, verify_p7c (--skip-chains)...")
        for script_name in ["verify_p11a.py", "verify_p10b.py", "verify_p9b.py", "verify_p7c.py"]:
            sp = AGE_EXAMPLES / "examples" / "2d" / script_name
            if sp.is_file():
                cp = subprocess.run(
                    [sys.executable, str(sp), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                assert cp.returncode == 0, f"chained {script_name} failed:\n{cp.stdout}\n{cp.stderr}"
    else:
        print("[4/4] --skip-chains passed.")

    print("verify_p11b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
