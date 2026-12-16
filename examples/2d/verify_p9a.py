#!/usr/bin/env python3
"""Automated P9-A Gate: Skyline Spire Pure-Auto Side-Scrolling Platformer (.pck + Scripting 3.5 + i18n + AudioBus)."""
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
SPIRE_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p9a_pure_auto_platformer"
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
    assert (SPIRE_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p9a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            SPIRE_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "*.pck", "*.exe", "__pycache__"),
        )
        pack_script = tmp_path / "pack.json"
        pack_script.write_text(
            json.dumps(
                [
                    {
                        "op": "export_pck",
                        "title": "SkylineSpire",
                        "platform": "desktop_win64",
                        "entry_point": "project.json",
                        "out_pck": "SkylineSpire.pck",
                        "out_manifest": "SkylineSpire.manifest.json",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pack_out = tmp_path / "pack"
        pack_rep = tmp_path / "pack_report.json"

        print("[1/3] Packing Zero-Rust SkylineSpire.pck via age-2d-studio...")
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
        assert p1.returncode == 0, f"pack failed:\n{p1.stdout}\n{p1.stderr}"

        man_data = json.loads((pack_out / "SkylineSpire.manifest.json").read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in man_data.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in .pck, found: {rust_hits}"
        assert any(p.endswith(".at") for p in paths), f"missing .at script in manifest: {paths}"

        print("[2/3] Running headless Scripting 3.5 Platformer GPU sequence...")
        actions = [
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 15},
            {"op": "capture", "label": "p9a_01_platformer_ready"},
            {"op": "dispatch_ui_action", "action": "fire_dart"},
            {"op": "jump"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "dt": 0.025, "steps": 36},
            {"op": "capture", "label": "p9a_02_jump_crystal_dart"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "dt": 0.025, "steps": 62},
            {"op": "dispatch_ui_action", "action": "duck_music"},
            {"op": "dispatch_ui_action", "action": "flare_beacon"},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 4},
            {"op": "capture", "label": "p9a_03_goal_light_music"},
            {"op": "dispatch_ui_action", "action": "toggle_locale"},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 3},
            {"op": "capture", "label": "p9a_04_zh_locale_hud"},
        ]
        script_file = tmp_path / "run_p9a.json"
        script_file.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        out_dir = tmp_path / "out"
        rep_file = tmp_path / "report.json"

        p2 = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pack_out / "SkylineSpire.pck"),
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
        assert p2.returncode == 0, f"age-2d-window --pck failed:\n{p2.stdout}\n{p2.stderr}"
        rep = json.loads(rep_file.read_text(encoding="utf-8"))

        kv = rep.get("script_kv", {})
        assert rep.get("platformer_active") is True, f"expected platformer_active=True, got {rep}"
        assert rep.get("player_pos", [0, 0])[0] > 10.0, f"expected player to cross level, got {rep.get('player_pos')}"
        assert rep.get("timers_fired", 0) >= 1, f"expected timers_fired >= 1, got {rep}"
        assert kv.get("timer_state") == "Live", f"expected timer_state=Live, got {kv}"
        assert rep.get("area_enter_events", 0) >= 1, f"expected area_enter_events >= 1, got {rep}"
        assert rep.get("node_kinematics_hits", 0) >= 1, f"expected dart wall hit >= 1, got {rep}"
        assert rep.get("signals_bridged_to_scripts", 0) >= 1, f"expected bridged signals >= 1, got {rep}"
        assert int(kv.get("dart_hits", "0")) >= 1, f"expected dart_hits >= 1, got {kv}"
        assert rep.get("dynamic_lights_count", 0) >= 1, f"expected dynamic lights >= 1, got {rep}"
        assert rep.get("spatial_sfx_played", 0) >= 1, f"expected spatial SFX >= 1, got {rep}"
        bgm = rep.get("audio_bus_volumes", {}).get("bgm", 1.0)
        assert abs(bgm - 0.40) < 0.02, f"expected Music bus 0.40, got {bgm}"
        assert rep.get("active_locale") == "zh_CN", f"expected zh_CN locale, got {rep.get('active_locale')}"

        labels = [
            "p9a_01_platformer_ready",
            "p9a_02_jump_crystal_dart",
            "p9a_03_goal_light_music",
            "p9a_04_zh_locale_hud",
        ]
        hashes = [_check_png(out_dir / f"{lbl}.png", (1280, 720)) for lbl in labels]
        assert len(set(hashes)) >= 3, f"expected distinct visual states, got hashes={hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in labels:
                shutil.copy2(out_dir / f"{lbl}.png", args.save_shots / f"{lbl}.png")
        print(
            f"  -> OK: pos={rep.get('player_pos')}, crystals={kv.get('crystals')}, "
            f"dart_hits={kv.get('dart_hits')}, timers={rep.get('timers_fired')}, "
            f"signals={rep.get('signals_bridged_to_scripts')}, bgm={bgm:.2f}, "
            f"locale={rep.get('active_locale')}, PNGs={len(labels)} (distinct={len(set(hashes))})"
        )

    if not args.skip_chains:
        print("[3/3] Chaining verify_p8c.py --skip-chains...")
        p8c = AGE_EXAMPLES / "examples" / "2d" / "verify_p8c.py"
        if p8c.is_file():
            cp = subprocess.run(
                [sys.executable, str(p8c), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            assert cp.returncode == 0, f"chained verify_p8c.py failed:\n{cp.stdout}\n{cp.stderr}"
    else:
        print("[3/3] --skip-chains passed.")

    print("verify_p9a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
