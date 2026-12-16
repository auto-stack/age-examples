#!/usr/bin/env python3
"""Automated P8-B Gate: WindRest Haven Live Minimap, UI 2.0 Settings & Almanac, Drag & Drop + Tooltip, Y-Sort."""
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

    print("[1/4] Verifying WindRest Haven Pure-Auto project & zones...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_sync.returncode == 0, f"sync_auto_zones --check failed:\n{proc_sync.stdout}\n{proc_sync.stderr}"

    with tempfile.TemporaryDirectory(prefix="p8b_gate_") as tmp:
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

        print("[3/4] Running headless UI 2.0 + Minimap + Drag&Drop + Y-Sort sequence...")
        actions = [
            # 1) Initial farm view with live corner minimap + unified Y-sort crops
            {"op": "step", "move_x": 0.4, "move_y": 0.2, "dt": 0.02, "steps": 6},
            {"op": "capture", "label": "p8b_01_live_minimap"},
            # 2) Open [O] Settings & Almanac modal, adjust Slider + edit Farm Name LineEdit
            {"op": "dispatch_ui_action", "action": "key_settings"},
            {"op": "ui_click", "px": [556.0, 297.0]},
            {"op": "ui_click", "px": [460.0, 379.0]},
            {"op": "ui_type_text", "text": " Haven"},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 1},
            {"op": "capture", "label": "p8b_02_settings_controls"},
            # 3) Switch to Almanac tab & scroll list down inside clipped ScrollContainer
            {"op": "ui_click", "px": [781.0, 189.0]},
            {"op": "ui_scroll", "px": [640.0, 360.0], "delta_y": -3.0},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 1},
            {"op": "capture", "label": "p8b_03_almanac_scrolled"},
            # 4) Open Backpack [B], Drag & Drop bag_0 -> bag_8, hover bag_8 to display Tooltip
            {"op": "dispatch_ui_action", "action": "key_bag"},
            {"op": "ui_drag_drop", "from_px": [379.0, 265.0], "to_px": [899.0, 265.0]},
            {"op": "ui_hover", "px": [899.0, 265.0]},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 1},
            {"op": "capture", "label": "p8b_04_backpack_drag_tooltip"},
            # 5) Return to Settings & click CheckBox to toggle live Minimap OFF via Pure AutoLang
            {"op": "ui_hover", "px": [10.0, 10.0]},
            {"op": "dispatch_ui_action", "action": "key_settings"},
            {"op": "ui_click", "px": [498.0, 189.0]},
            {"op": "ui_click", "px": [460.0, 337.0]},
            {"op": "dispatch_ui_action", "action": "key_esc"},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 2},
            {"op": "capture", "label": "p8b_05_minimap_toggled_off"},
        ]
        script_file = tmp_path / "run_p8b.json"
        script_file.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        out_dir = tmp_path / "out"
        rep_file = tmp_path / "report.json"

        proc = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_out),
                "--script",
                str(script_file),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_file),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"age-2d-window --pck failed:\n{proc.stdout}\n{proc.stderr}"
        rep = json.loads(rep_file.read_text(encoding="utf-8"))

        assert rep.get("ui_drag_swaps", 0) >= 1, f"expected ui_drag_swaps >= 1, got {rep}"
        assert rep.get("unified_ysort_items", 0) >= 1, f"expected unified_ysort_items >= 1, got {rep}"
        assert not rep.get("minimap_rendered", True), "expected final capture minimap toggled OFF"
        assert rep.get("script_kv", {}).get("minimap_on") == "0", f"expected kv minimap_on=0, got {rep.get('script_kv')}"

        labels = [
            "p8b_01_live_minimap",
            "p8b_02_settings_controls",
            "p8b_03_almanac_scrolled",
            "p8b_04_backpack_drag_tooltip",
            "p8b_05_minimap_toggled_off",
        ]
        hashes = [_check_png(out_dir / f"{lbl}.png", (1280, 720)) for lbl in labels]
        assert len(set(hashes)) == 5, f"expected 5 distinct visual states, got hashes={hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in labels:
                shutil.copy2(out_dir / f"{lbl}.png", args.save_shots / f"{lbl}.png")
        print(
            f"  -> OK: ui_drag_swaps={rep.get('ui_drag_swaps')}, "
            f"unified_ysort_items={rep.get('unified_ysort_items')}, PNGs=5 (distinct=5)"
        )

    if not args.skip_chains:
        print("[4/4] Chaining verify_p8a.py --skip-chains and verify_p7c.py --skip-chains...")
        for script_name in ["verify_p8a.py", "verify_p7c.py"]:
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

    print("verify_p8b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
