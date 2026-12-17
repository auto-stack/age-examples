#!/usr/bin/env python3
"""Automated P12-C Gate: AGE Studio 7.0 Dialogue Graph, AI Assist, Quest DAG, Skill Timeline, PBR-2D Pack & Full Regression."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p12a_rpg_content_hub"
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
    assert (DEMO_ROOT / "project.json").is_file()

    dlg_actions = [
        {
            "op": "add_dialogue_node",
            "graph_id": "g_intro",
            "entry_node": "s0",
            "node": {
                "id": "s0",
                "speaker": "Elder Lin",
                "emotion": "thinking",
                "text": "The astral anvil hums.",
                "next_node": "s1",
                "pos_hint": [3.5, 4.2],
            },
        },
        {
            "op": "add_dialogue_node",
            "graph_id": "g_intro",
            "node": {
                "id": "s1",
                "speaker": "Elder Lin",
                "emotion": "happy",
                "text": "Forge your blade cleanly.",
                "next_node": None,
                "pos_hint": [7.2, 4.2],
            },
        },
        {"op": "validate_dialogue_graph", "graph_id": "g_intro"},
        {"op": "ai_assist_dialogue", "graph_id": "g_intro", "node_id": "s1", "persona": "warm_elder"},
    ]

    with tempfile.TemporaryDirectory(prefix="p12c_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        studio_out = tmp_path / "studio_out"
        studio_out.mkdir(parents=True, exist_ok=True)

        print("[1/5] Opening P12-A Chronicle of the Starforge in AGE Studio 7.0...")
        rep1 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "capture_workbench", "label": "p12c_01_studio7_loaded", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep1.json",
        )
        assert rep1.get("script_error_count", -1) == 0

        print("[2/5] Authoring DialogueGraph nodes, validating & applying AI persona expansion...")
        rep2 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                *dlg_actions,
                {"op": "save_dialogue_graph_json"},
                {"op": "capture_workbench", "label": "p12c_02_studio7_dialogue_ai", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep2.json",
        )
        assert rep2.get("dialogue_graph_nodes", 0) >= 4, f"expected >= 4 dialogue nodes, got {rep2}"
        assert rep2.get("dialogue_validation_issues", ["err"]) == [], f"expected 0 validation issues, got {rep2}"
        assert rep2.get("ai_dialogue_suggestions", 0) >= 1, f"expected AI suggestions >= 1, got {rep2}"
        assert (stage / "dialogue_graphs.json").is_file()

        print("[3/5] Authoring Quest DAG + Skill Timeline + PBR-2D 4-map pack + Web+PCK export...")
        rep3 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                *dlg_actions,
                {"op": "save_dialogue_graph_json"},
                {
                    "op": "add_quest_dag",
                    "quest": {
                        "id": "q_studio",
                        "title": "Studio Forge Trial",
                        "entry_stage": "st1",
                        "stages": {
                            "st1": {
                                "id": "st1",
                                "title": "Activate Core",
                                "is_terminal": True,
                                "reward_gold": 120,
                                "waypoint_pos": [13.5, 4.5],
                            }
                        },
                    },
                },
                {"op": "save_quest_dag_json"},
                {
                    "op": "add_skill_timeline",
                    "skill": {
                        "id": "arcane_wave",
                        "name": "Arcane Wave",
                        "cooldown_sec": 1.2,
                        "mana_cost": 18.0,
                        "duration_sec": 0.4,
                        "events": [],
                    },
                },
                {"op": "save_skills_json"},
                {
                    "op": "generate_pbr2d_pack",
                    "atlas_id": "terrain",
                    "bump_strength": 1.4,
                    "emissive_threshold": 0.72,
                    "out_prefix": "pbr/terrain",
                },
                {"op": "capture_workbench", "label": "p12c_03_studio7_pbr2d_export", "width": 1280, "height": 720},
                {"op": "export_web_bundle", "out_dir": "out_web"},
            ],
            studio_out,
            tmp_path / "rep3.json",
        )
        assert rep3.get("quest_dag_count", 0) >= 2, f"expected >= 2 quest_dags, got {rep3}"
        assert rep3.get("skill_timeline_count", 0) >= 3, f"expected >= 3 skills, got {rep3}"
        pbr_files = rep3.get("pbr2d_generated_files", [])
        assert len(pbr_files) == 4, f"expected 4 PBR-2D files, got {pbr_files}"
        for rel in pbr_files:
            fp = stage / rel
            assert fp.is_file(), f"missing PBR map: {fp}"
            with Image.open(fp) as im:
                assert im.size == (256, 64), f"unexpected PBR dimensions {im.size} for {rel}"

        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        web_man = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in web_man.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in Studio 7.0 Web+PCK bundle, found {rust_hits}"

        print("[4/5] Booting Studio-exported out_web/game.pck via age-2d-window.exe...")
        play_out = tmp_path / "play_out"
        play_rep_path = tmp_path / "play_rep.json"
        play_script_path = tmp_path / "play_script.json"
        play_script_path.write_text(
            json.dumps(
                [
                    {"op": "dispatch_ui_action", "action": "act_dlg_start"},
                    {"op": "dispatch_ui_action", "action": "act_dlg_accept"},
                    {"op": "dispatch_ui_action", "action": "act_equip_set"},
                    {"op": "dispatch_ui_action", "action": "act_skill_cast"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.025, "steps": 22},
                    {"op": "dispatch_ui_action", "action": "act_loot_pity"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 3},
                    {"op": "capture", "label": "p12c_04_exported_pck_rpg"},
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
        assert prep.get("dialogue_graph_nodes_visited", 0) >= 2
        assert prep.get("quest_dag_completed_count", 0) >= 1
        assert prep.get("skill_projectiles_hit", 0) >= 1
        assert prep.get("loot_pity_triggers", 0) >= 1

        studio_labels = [
            "p12c_01_studio7_loaded",
            "p12c_02_studio7_dialogue_ai",
            "p12c_03_studio7_pbr2d_export",
        ]
        hashes = [_check_png(studio_out / f"{lbl}.png", (1280, 720), check_docks=True) for lbl in studio_labels]
        hashes.append(_check_png(play_out / "p12c_04_exported_pck_rpg.png", (1280, 720), check_docks=False))
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in studio_labels:
                shutil.copy2(studio_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")
            shutil.copy2(
                play_out / "p12c_04_exported_pck_rpg.png",
                args.save_shots / "p12c_04_exported_pck_rpg.png",
            )

        print(
            f"  -> OK: dlg_nodes={rep3.get('dialogue_graph_nodes')}, ai={rep3.get('ai_dialogue_suggestions')}, "
            f"quests={rep3.get('quest_dag_count')}, skills={rep3.get('skill_timeline_count')}, "
            f"pbr_maps={len(pbr_files)}, pck_proj_hit={prep.get('skill_projectiles_hit')}, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[5/5] Chaining Phase 12 + Phase 11 + Phase 10 + Phase 9 + Phase 8 + Phase 7 full regression suite...")
        for script_name in [
            "verify_p12b.py",
            "verify_p12a.py",
            "verify_p11c.py",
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

    print("verify_p12c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
