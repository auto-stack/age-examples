#!/usr/bin/env python3
"""Automated P15-A Gate: Typed Script 3.0 Arena (`age2d.script3`) + Coroutines + FX + Save/Load + Zero-Rust PCK."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p15a_typed_script3_arena"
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

    with tempfile.TemporaryDirectory(prefix="p15a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "report.json"
        scr_path = tmp_path / "script.json"

        actions = [
            {"op": "script_step", "dx": 0.0, "dy": 0.0, "steps": 1, "dt": 0.016},
            {"op": "capture", "label": "p15a_01_spawn_ready"},
            {"op": "move", "dx": -1.0, "dy": 0.5, "steps": 10, "dt": 0.02},
            {"op": "script_step", "dx": 0.0, "dy": 0.0, "steps": 6, "dt": 0.016},
            {"op": "capture", "label": "p15a_02_coro_fx_burst"},
            {"op": "dispatch_ui_action", "action": "save_checkpoint"},
            {"op": "move", "dx": 1.0, "dy": -0.7, "steps": 14, "dt": 0.02},
            {"op": "script_step", "dx": 0.0, "dy": 0.0, "steps": 5, "dt": 0.016},
            {"op": "capture", "label": "p15a_03_save_checkpoint"},
            {"op": "dispatch_ui_action", "action": "load_checkpoint"},
        ]
        scr_path.write_text(json.dumps(actions, indent=2), encoding="utf-8")

        print("[1/3] Running P15-A Typed Script 3.0 Arena via age-2d-window...")
        p1 = subprocess.run(
            [
                str(window_exe),
                "--project",
                str(stage),
                "--script",
                str(scr_path),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p1.returncode == 0, f"age-2d-window failed:\n{p1.stdout}\n{p1.stderr}"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("script3_calls_executed", 0) >= 40, rep
        assert rep.get("script3_state_keys", 0) >= 4, rep
        assert rep.get("script3_active_coros", 0) >= 1, rep
        assert rep.get("save_verified") is True, rep
        assert "sfx_pulse" in rep.get("node_script_sfx_played", []), rep

        kv_slot_file = stage / "saves" / "kv_p15a_slot.json"
        assert kv_slot_file.is_file(), f"missing persisted Script3 slot file {kv_slot_file}"
        kv_slot_data = json.loads(kv_slot_file.read_text(encoding="utf-8"))
        s3_node_kv = kv_slot_data.get("script3_state", {}).get("node_kv", {})
        assert any(
            kv.get("phase") == {"type": "Str", "val": "saved_ok"}
            and "ticks" in kv
            and "dist_player" in kv
            and "wall_dist" in kv
            for kv in s3_node_kv.values()
        ), f"unexpected saved Script3 node_kv: {kv_slot_data}"

        print("[2/3] Packing Zero-Rust .pck via age-2d-studio & verifying .pck playback...")
        pack_script = tmp_path / "pack_script.json"
        pack_script.write_text(
            json.dumps(
                [
                    {"op": "open_project"},
                    {"op": "export_web_bundle", "out_dir": "out_web"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pack_out = tmp_path / "pack_out"
        pack_rep = tmp_path / "pack_rep.json"
        p2 = subprocess.run(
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
        assert p2.returncode == 0, f"age-2d-studio pack failed:\n{p2.stdout}\n{p2.stderr}"
        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in manifest.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in bundle, found {rust_hits}"
        assert "scripts/arena_spirit.at" in asset_paths, asset_paths

        pck_out = tmp_path / "pck_out"
        pck_rep_path = tmp_path / "pck_rep.json"
        pck_scr_path = tmp_path / "pck_script.json"
        pck_scr_path.write_text(
            json.dumps(
                [
                    {"op": "script_step", "dx": 0.0, "dy": 0.0, "steps": 14, "dt": 0.016},
                    {"op": "dispatch_ui_action", "action": "save_checkpoint"},
                    {"op": "script_step", "dx": 0.0, "dy": 0.0, "steps": 4, "dt": 0.016},
                    {"op": "dispatch_ui_action", "action": "load_checkpoint"},
                    {"op": "capture", "label": "p15a_04_pck_reloaded"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pck_cwd = tmp_path / "pck_run"
        pck_cwd.mkdir(parents=True, exist_ok=True)
        p3 = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_path),
                "--script",
                str(pck_scr_path),
                "--out-dir",
                str(pck_out),
                "--report",
                str(pck_rep_path),
            ],
            cwd=str(pck_cwd),
            capture_output=True,
            text=True,
            check=False,
        )
        assert p3.returncode == 0, f"age-2d-window --pck failed:\n{p3.stdout}\n{p3.stderr}"
        pck_rep = json.loads(pck_rep_path.read_text(encoding="utf-8"))
        assert pck_rep.get("script3_calls_executed", 0) >= 40, pck_rep
        assert pck_rep.get("script3_state_keys", 0) >= 4, pck_rep
        assert pck_rep.get("save_verified") is True, pck_rep

        shots = [
            out_dir / "p15a_01_spawn_ready.png",
            out_dir / "p15a_02_coro_fx_burst.png",
            out_dir / "p15a_03_save_checkpoint.png",
            pck_out / "p15a_04_pck_reloaded.png",
        ]
        print("[3/3] Checking 4 distinct 1280x720 screenshots...")
        hashes = [_check_png(s, (1280, 720)) for s in shots]
        assert len(set(hashes)) == 4, f"Expected 4 distinct PNGs, got {hashes}"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: calls={rep['script3_calls_executed']}, keys={rep['script3_state_keys']}, "
            f"coros={rep['script3_active_coros']}, pck_calls={pck_rep['script3_calls_executed']}, PNGs=4 (distinct=4)"
        )
    print("verify_p15a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
