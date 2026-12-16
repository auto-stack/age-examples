#!/usr/bin/env python3
"""Automated P10-B Gate: WindRest Haven Phase 10 Atmosphere, Interactive Foliage, Riverbank Water, Occlusion & Audio 2.0."""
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

    print("[1/4] Verifying WindRest Haven Pure-Auto project & Phase 10 schema...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_sync.returncode == 0, f"sync_auto_zones --check failed:\n{proc_sync.stdout}\n{proc_sync.stderr}"

    with tempfile.TemporaryDirectory(prefix="p10b_gate_") as tmp:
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

        print("[3/4] Running WindRest Haven Phase 10 GPU gameplay sequence...")
        out1 = tmp_path / "out1"
        rep1_path = tmp_path / "rep1.json"
        scr1 = tmp_path / "scr1.json"
        scr1.write_text(
            json.dumps(
                [
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 5},
                    {"op": "capture", "label": "p10b_01_farm_warm_foliage"},
                    {"op": "move", "dx": -1.0, "dy": -0.25, "dt": 0.04, "steps": 24},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 3},
                    {"op": "capture", "label": "p10b_02_peach_occlusion_fade"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        p_w1 = subprocess.run(
            [str(window_exe), "--pck", str(pck_out), "--script", str(scr1), "--out-dir", str(out1), "--report", str(rep1_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_w1.returncode == 0, f"windrest phase 1 failed:\n{p_w1.stdout}\n{p_w1.stderr}"
        rep1 = json.loads(rep1_path.read_text(encoding="utf-8"))
        assert rep1.get("occluded_props_count", 0) >= 1, f"expected peach tree occlusion fade, got {rep1}"
        assert rep1.get("active_lut_preset") == "WarmGolden", f"expected WarmGolden LUT, got {rep1}"

        out2 = tmp_path / "out2"
        rep2_path = tmp_path / "rep2.json"
        scr2 = tmp_path / "scr2.json"
        scr2.write_text(
            json.dumps(
                [
                    {"op": "move", "dx": 1.0, "dy": 0.35, "dt": 0.05, "steps": 38},
                    {"op": "capture", "label": "p10b_03_south_meadow_walk"},
                    {"op": "move", "dx": 1.0, "dy": 0.0, "dt": 0.05, "steps": 25},
                    {"op": "dispatch_ui_action", "action": "act_water_ripple"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 5},
                    {"op": "capture", "label": "p10b_04_riverbank_ripple"},
                    {"op": "dispatch_ui_action", "action": "act_harvest"},
                    {"op": "dispatch_ui_action", "action": "key_t"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 5},
                    {"op": "capture", "label": "p10b_05_dusk_twilight_duck"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        p_w2 = subprocess.run(
            [str(window_exe), "--pck", str(pck_out), "--script", str(scr2), "--out-dir", str(out2), "--report", str(rep2_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_w2.returncode == 0, f"windrest phase 2 failed:\n{p_w2.stdout}\n{p_w2.stderr}"
        rep2 = json.loads(rep2_path.read_text(encoding="utf-8"))
        assert rep2.get("water_ripples_active", 0) >= 1, f"expected riverbank water ripple, got {rep2}"
        assert rep2.get("active_lut_preset") == "TwilightCinema", f"expected TwilightCinema LUT at dusk, got {rep2}"
        assert rep2.get("bgm_duck_gain", 1.0) < 0.9, f"expected BGM ducking active, got {rep2}"
        assert rep2.get("randomized_sfx_played", 0) >= 1, f"expected randomized SFX >= 1, got {rep2}"
        assert rep2.get("surface_sfx_played", 0) >= 2, f"expected surface SFX >= 2, got {rep2}"

        shots = [
            (out1 / "p10b_01_farm_warm_foliage.png", "p10b_01_farm_warm_foliage.png"),
            (out1 / "p10b_02_peach_occlusion_fade.png", "p10b_02_peach_occlusion_fade.png"),
            (out2 / "p10b_03_south_meadow_walk.png", "p10b_03_south_meadow_walk.png"),
            (out2 / "p10b_04_riverbank_ripple.png", "p10b_04_riverbank_ripple.png"),
            (out2 / "p10b_05_dusk_twilight_duck.png", "p10b_05_dusk_twilight_duck.png"),
        ]
        hashes = [_check_png(p, (1280, 720)) for p, _ in shots]
        assert len(set(hashes)) == 5, f"expected 5 distinct visual states, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for src, name in shots:
                shutil.copy2(src, args.save_shots / name)

        print(
            f"  -> OK: occluded={rep1.get('occluded_props_count')}, foliage={rep1.get('foliage_culled_drawn')}, "
            f"ripples={rep2.get('water_ripples_active')}, duck={rep2.get('bgm_duck_gain'):.2f}, "
            f"sfx_rand={rep2.get('randomized_sfx_played')}, PNGs=5 (distinct=5)"
        )

    if not args.skip_chains:
        print("[4/4] Chaining verify_p10a, verify_p9b, verify_p8b (--skip-chains)...")
        for script_name in ["verify_p10a.py", "verify_p9b.py", "verify_p8b.py"]:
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

    print("verify_p10b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
