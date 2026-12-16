#!/usr/bin/env python3
"""Automated P10-A Gate: Whispering Lake & Meadow (Pure-Auto .pck + Foliage + Water Ripples + Occlusion + LUT + Audio 2.0)."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p10a_atmosphere_foliage_water"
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

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p10a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        pack_script = tmp_path / "pack.json"
        pack_script.write_text(
            json.dumps(
                [
                    {
                        "op": "export_pck",
                        "title": "WhisperingLakeMeadow",
                        "platform": "desktop_win64",
                        "entry_point": "project.json",
                        "out_pck": "WhisperingLakeMeadow.pck",
                        "out_manifest": "WhisperingLakeMeadow.manifest.json",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pack_out = tmp_path / "pack"
        pack_rep = tmp_path / "pack_report.json"

        print("[1/4] Packing Zero-Rust WhisperingLakeMeadow.pck via age-2d-studio...")
        p1 = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(pack_script),
                "--out-dir",
                str(pack_out),
                "--report",
                str(pack_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p1.returncode == 0, f"age-2d-studio pack failed:\n{p1.stdout}\n{p1.stderr}"
        pck_path = pack_out / "WhisperingLakeMeadow.pck"
        manifest_path = pack_out / "WhisperingLakeMeadow.manifest.json"
        assert pck_path.is_file() and manifest_path.is_file()
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in manifest.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in .pck, found: {rust_hits}"
        assert any(p.endswith(".at") for p in paths), f"missing .at script in manifest: {paths}"

        print("[2/4] Booting WhisperingLakeMeadow.pck (phase 1: MistyJade + Canopy Occlusion Fade)...")
        out1 = tmp_path / "out1"
        rep1_path = tmp_path / "rep1.json"
        scr1 = tmp_path / "scr1.json"
        scr1.write_text(
            json.dumps(
                [
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 6},
                    {"op": "capture", "label": "p10a_01_meadow_misty"},
                    {"op": "move", "dx": 1.0, "dy": -0.25, "dt": 0.03, "steps": 18},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 3},
                    {"op": "capture", "label": "p10a_02_canopy_fade"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pw1 = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_path),
                "--script",
                str(scr1),
                "--out-dir",
                str(out1),
                "--report",
                str(rep1_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw1.returncode == 0, f"age-2d-window phase 1 failed:\n{pw1.stdout}\n{pw1.stderr}"
        rep1 = json.loads(rep1_path.read_text(encoding="utf-8"))
        assert rep1.get("occluded_props_count", 0) >= 1, f"expected occlusion_fade behind willow, got {rep1}"
        assert rep1.get("foliage_culled_drawn", 0) >= 50, f"expected scattered foliage drawn, got {rep1}"
        assert rep1.get("active_lut_preset") == "MistyJade", f"expected MistyJade, got {rep1.get('active_lut_preset')}"

        print("[3/4] Booting WhisperingLakeMeadow.pck (phase 2: Lake Ripples + WarmGolden + Twilight Stinger)...")
        out2 = tmp_path / "out2"
        rep2_path = tmp_path / "rep2.json"
        scr2 = tmp_path / "scr2.json"
        scr2.write_text(
            json.dumps(
                [
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 4},
                    {"op": "move", "dx": 1.0, "dy": 0.0, "dt": 0.04, "steps": 46},
                    {"op": "dispatch_ui_action", "action": "btn_ripple"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 6},
                    {"op": "capture", "label": "p10a_03_lake_ripple_golden"},
                    {"op": "dispatch_ui_action", "action": "btn_leaf_sfx"},
                    {"op": "dispatch_ui_action", "action": "btn_twilight"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 5},
                    {"op": "capture", "label": "p10a_04_twilight_stinger"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pw2 = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_path),
                "--script",
                str(scr2),
                "--out-dir",
                str(out2),
                "--report",
                str(rep2_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw2.returncode == 0, f"age-2d-window phase 2 failed:\n{pw2.stdout}\n{pw2.stderr}"
        rep2 = json.loads(rep2_path.read_text(encoding="utf-8"))
        assert rep2.get("water_ripples_active", 0) >= 1, f"expected water ripples, got {rep2}"
        assert rep2.get("active_lut_preset") == "TwilightCinema", f"expected TwilightCinema, got {rep2}"
        assert rep2.get("bgm_duck_gain", 1.0) < 0.9, f"expected BGM ducking, got {rep2}"
        assert rep2.get("randomized_sfx_played", 0) >= 2, f"expected randomized SFX >= 2, got {rep2}"
        assert rep2.get("surface_sfx_played", 0) >= 2, f"expected surface SFX >= 2, got {rep2}"

        shots = [
            (out1 / "p10a_01_meadow_misty.png", "p10a_01_meadow_misty.png"),
            (out1 / "p10a_02_canopy_fade.png", "p10a_02_canopy_fade.png"),
            (out2 / "p10a_03_lake_ripple_golden.png", "p10a_03_lake_ripple_golden.png"),
            (out2 / "p10a_04_twilight_stinger.png", "p10a_04_twilight_stinger.png"),
        ]
        hashes = [_check_png(p, (1280, 720)) for p, _ in shots]
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for src, name in shots:
                shutil.copy2(src, args.save_shots / name)

        print(
            f"  -> OK: foliage={rep2.get('foliage_culled_drawn')}, occluded={rep1.get('occluded_props_count')}, "
            f"ripples={rep2.get('water_ripples_active')}, duck={rep2.get('bgm_duck_gain'):.2f}, "
            f"sfx_rand={rep2.get('randomized_sfx_played')}, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[4/4] Chaining verify_p9c.py --skip-chains...")
        cp = subprocess.run(
            [
                sys.executable,
                str(AGE_EXAMPLES / "examples" / "2d" / "verify_p9c.py"),
                "--auto-ui",
                str(args.auto_ui),
                "--skip-chains",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert cp.returncode == 0, f"chained verify_p9c.py failed:\n{cp.stdout}\n{cp.stderr}"
    else:
        print("[4/4] --skip-chains passed.")

    print("verify_p10a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
