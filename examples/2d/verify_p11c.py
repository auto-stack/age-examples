#!/usr/bin/env python3
"""Automated P11-C Gate: AGE Studio 6.5 Combat Box / Socket Workbench, Web+PCK Export & Full Regression."""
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
DOJO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p11a_action_combat_dojo"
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


def _check_png(path: Path, expected_size: tuple[int, int], check_docks: bool = False) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= 24, f"PNG {path} looks blank ({n_colors} colors)"
        if check_docks:
            for label, box in [
                ("top_bar", (160, 8, 1120, 74)),
                ("left_dock", (8, 90, 200, 580)),
                ("right_dock", (1078, 90, 1272, 580)),
                ("bottom_dock", (160, 600, 1120, 712)),
                ("center_viewport", (220, 90, 1060, 580)),
            ]:
                crop = rgb.crop(box)
                extrema = crop.getextrema()
                max_chan = max(hi for _, hi in extrema)
                assert max_chan >= 35, f"pane {label} appears blank in {path}: extrema={extrema}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_studio(studio_exe: Path, stage: Path, actions: list[dict], out_dir: Path, rep_path: Path) -> dict:
    scr_path = out_dir.parent / f"{rep_path.stem}_script.json"
    scr_path.write_text(json.dumps(actions, indent=2), encoding="utf-8")
    p = subprocess.run(
        [
            str(studio_exe),
            "--work-dir",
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
    assert p.returncode == 0, f"age-2d-studio failed:\n{p.stdout}\n{p.stderr}"
    return json.loads(rep_path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    assert (DOJO_ROOT / "project.json").is_file()

    base_boxes = [
        {
            "op": "add_combat_box",
            "move_id": "slash_1",
            "combat_box": {
                "id": "hb_slash",
                "kind": "hitbox",
                "offset": [0.75, 0.0],
                "size": [1.3, 0.9],
                "start_frame": 2,
                "end_frame": 5,
                "damage": 28,
                "knockback": 4.5,
                "hitstop_sec": 0.08,
                "posture_damage": 22.0,
            },
        },
        {
            "op": "add_combat_box",
            "move_id": "body",
            "combat_box": {
                "id": "hu_body",
                "kind": "hurtbox",
                "offset": [0.0, 0.0],
                "size": [0.85, 1.1],
                "start_frame": 0,
                "end_frame": 8,
                "damage": 0,
                "knockback": 0.0,
                "hitstop_sec": 0.0,
                "posture_damage": 0.0,
            },
        },
        {
            "op": "add_combat_box",
            "move_id": "guard",
            "combat_box": {
                "id": "gb_parry",
                "kind": "guardbox",
                "offset": [0.45, 0.0],
                "size": [0.8, 1.0],
                "start_frame": 1,
                "end_frame": 4,
                "damage": 0,
                "knockback": 3.0,
                "hitstop_sec": 0.1,
                "posture_damage": 35.0,
            },
        },
        {"op": "set_sprite_socket", "name": "weapon_tip", "offset": [0.85, -0.3]},
    ]

    with tempfile.TemporaryDirectory(prefix="p11c_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DOJO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        studio_out = tmp_path / "studio_out"
        studio_out.mkdir(parents=True, exist_ok=True)

        print("[1/5] Opening P11-A Crimson Blade Dojo in AGE Studio 6.5...")
        rep1 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "capture_workbench", "label": "p11c_01_studio65_loaded", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep1.json",
        )
        assert rep1.get("script_error_count", -1) == 0

        print("[2/5] Authoring Hitbox/Hurtbox/Guardbox + weapon_tip socket and saving combat_boxes.json...")
        rep2 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                *base_boxes,
                {"op": "save_combat_boxes_json"},
                {"op": "capture_workbench", "label": "p11c_02_studio65_hitboxes_sockets", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep2.json",
        )
        assert rep2.get("combat_hitbox_count") == 1, f"expected 1 hitbox, got {rep2}"
        assert rep2.get("combat_hurtbox_count") == 1, f"expected 1 hurtbox, got {rep2}"
        assert rep2.get("combat_guardbox_count") == 1, f"expected 1 guardbox, got {rep2}"
        assert "weapon_tip" in rep2.get("sprite_socket_names", []), f"expected weapon_tip socket, got {rep2}"
        assert (stage / "combat_boxes.json").is_file(), "expected saved combat_boxes.json"

        print("[3/5] Adding finisher Hitbox and exporting Zero-Rust Web+PCK bundle...")
        rep3 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                *base_boxes,
                {
                    "op": "add_combat_box",
                    "move_id": "slash_2",
                    "combat_box": {
                        "id": "hb_finisher",
                        "kind": "hitbox",
                        "offset": [1.05, 0.05],
                        "size": [1.65, 1.15],
                        "start_frame": 3,
                        "end_frame": 7,
                        "damage": 48,
                        "knockback": 7.5,
                        "hitstop_sec": 0.14,
                        "posture_damage": 38.0,
                    },
                },
                {"op": "save_combat_boxes_json"},
                {"op": "capture_workbench", "label": "p11c_03_studio65_export_ready", "width": 1280, "height": 720},
                {"op": "export_web_bundle", "out_dir": "out_web"},
            ],
            studio_out,
            tmp_path / "rep3.json",
        )
        assert rep3.get("combat_hitbox_count") == 2, f"expected 2 hitboxes, got {rep3}"
        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        web_man = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in web_man.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in Studio 6.5 Web+PCK bundle, found {rust_hits}"

        print("[4/5] Booting Studio-exported out_web/game.pck via age-2d-window.exe...")
        play_out = tmp_path / "play_out"
        play_rep_path = tmp_path / "play_rep.json"
        play_script_path = tmp_path / "play_script.json"
        play_script_path.write_text(
            json.dumps(
                [
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 4},
                    {"op": "dispatch_ui_action", "action": "act_attack"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.03, "steps": 3},
                    {"op": "dispatch_ui_action", "action": "act_parry"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 2},
                    {"op": "capture", "label": "p11c_04_exported_pck_combat"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pw = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_path),
                "--script",
                str(play_script_path),
                "--out-dir",
                str(play_out),
                "--report",
                str(play_rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"age-2d-window --pck failed:\n{pw.stdout}\n{pw.stderr}"
        prep = json.loads(play_rep_path.read_text(encoding="utf-8"))
        assert prep.get("slash_arcs_spawned", 0) >= 1, f"expected slash_arcs_spawned >= 1, got {prep}"
        assert prep.get("parry_count", 0) >= 1, f"expected parry_count >= 1, got {prep}"

        studio_labels = [
            "p11c_01_studio65_loaded",
            "p11c_02_studio65_hitboxes_sockets",
            "p11c_03_studio65_export_ready",
        ]
        hashes = [_check_png(studio_out / f"{lbl}.png", (1280, 720), check_docks=True) for lbl in studio_labels]
        hashes.append(_check_png(play_out / "p11c_04_exported_pck_combat.png", (1280, 720), check_docks=False))
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in studio_labels:
                shutil.copy2(studio_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")
            shutil.copy2(
                play_out / "p11c_04_exported_pck_combat.png",
                args.save_shots / "p11c_04_exported_pck_combat.png",
            )

        print(
            f"  -> OK: studio_hitboxes={rep3.get('combat_hitbox_count')}, hurtboxes={rep3.get('combat_hurtbox_count')}, "
            f"guardboxes={rep3.get('combat_guardbox_count')}, sockets={rep3.get('sprite_socket_names')}, "
            f"pck_arcs={prep.get('slash_arcs_spawned')}, pck_parries={prep.get('parry_count')}, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[5/5] Chaining Phase 11 + Phase 10 + Phase 9 + Phase 8 + Phase 7 full regression suite...")
        for script_name in [
            "verify_p11b.py",
            "verify_p11a.py",
            "verify_p10c.py",
            "verify_p10b.py",
            "verify_p10a.py",
            "verify_p9c.py",
            "verify_p9b.py",
            "verify_p9a.py",
            "verify_p8c.py",
            "verify_p8b.py",
            "verify_p8a.py",
            "verify_p7c.py",
        ]:
            sp = AGE_EXAMPLES / "examples" / "2d" / script_name
            assert sp.is_file(), f"missing chained verification script: {sp}"
            cp = subprocess.run(
                [sys.executable, str(sp), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            assert cp.returncode == 0, f"chained {script_name} failed:\n{cp.stdout}\n{cp.stderr}"
            print(f"  -> [CHAIN PASS] {script_name}")
    else:
        print("[5/5] --skip-chains passed.")

    print("verify_p11c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
