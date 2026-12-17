#!/usr/bin/env python3
"""Automated P14-B Gate: AGE Studio 8.0 Universal 4-Domain Node Graph Suite (Dialogue, QuestDag, AnimStateMachine, VisualShader WGSL)."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p14b_node_graph_suite"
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


def _check_png(path: Path, expected_size: tuple[int, int]) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= 24, f"PNG {path} looks blank ({n_colors} colors)"
        for label, box in [
            ("top_bar", (180, 6, 1100, 74)),
            ("left_dock", (8, 90, 210, 560)),
            ("right_dock", (1040, 90, 1272, 560)),
            ("bottom_dock", (180, 610, 1100, 748)),
            ("center_viewport", (250, 90, 1000, 580)),
        ]:
            crop = rgb.crop(box)
            extrema = crop.getextrema()
            assert max(hi for _, hi in extrema) >= 35, f"pane {label} looks blank in {path}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_studio(studio_exe: Path, stage: Path, actions: list[dict], out_dir: Path, rep_path: Path) -> subprocess.CompletedProcess:
    scr_path = out_dir.parent / f"{rep_path.stem}_script.json"
    scr_path.write_text(json.dumps(actions, indent=2), encoding="utf-8")
    return subprocess.run(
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p14b_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        out_dir = tmp_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)

        # Negative gate: QuestDag must reject directed cycles
        cyc_rep = tmp_path / "cycle_rep.json"
        p_cyc = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "open_node_graph", "domain": "quest_dag", "source_id": "lighthouse_repair"},
                {
                    "op": "graph_connect",
                    "from_node": "stage_3_ignite",
                    "from_port": "next",
                    "to_node": "stage_1_talk",
                    "to_port": "in",
                    "label": "forbidden_cycle",
                },
            ],
            out_dir,
            cyc_rep,
        )
        assert p_cyc.returncode != 0 and "cycle" in (p_cyc.stderr + p_cyc.stdout).lower(), (
            f"Expected cycle rejection failure, got rc={p_cyc.returncode}: {p_cyc.stderr}"
        )

        # Main 4-domain verification
        rep_path = tmp_path / "report.json"
        actions = [
            {"op": "open_project"},
            # Domain 1: Dialogue
            {"op": "open_node_graph", "domain": "dialogue", "source_id": "harbor_intro"},
            {
                "op": "graph_add_node",
                "id": "epilogue",
                "kind": "dialogue_line",
                "title": "HarborMaster: epilogue",
                "pos": [10.0, 2.0],
                "params": {"speaker": "HarborMaster", "text": "Lookouts report clear waters!"},
            },
            {
                "op": "graph_connect",
                "from_node": "farewell",
                "from_port": "next",
                "to_node": "epilogue",
                "to_port": "in",
                "label": "continue",
            },
            {"op": "graph_auto_layout"},
            {"op": "graph_sync_or_export", "out_rel_path": "out/dialogue_synced.json"},
            {"op": "capture_workbench", "label": "p14b_01_dialogue_graph", "width": 1280, "height": 760},
            # Domain 2: QuestDag
            {"op": "open_node_graph", "domain": "quest_dag", "source_id": "lighthouse_repair"},
            {
                "op": "graph_add_node",
                "id": "stage_4_celebrate",
                "kind": "quest_stage",
                "title": "Harbor Banquet",
                "pos": [10.0, 2.2],
                "params": {"reward_gold": "450"},
            },
            {
                "op": "graph_connect",
                "from_node": "stage_3_ignite",
                "from_port": "next",
                "to_node": "stage_4_celebrate",
                "to_port": "in",
                "label": "complete",
            },
            {"op": "graph_auto_layout"},
            {"op": "graph_sync_or_export", "out_rel_path": "out/quest_dag.json"},
            {"op": "capture_workbench", "label": "p14b_02_quest_dag", "width": 1280, "height": 760},
            # Domain 3: AnimStateMachine
            {"op": "open_node_graph", "domain": "anim_state_machine"},
            {
                "op": "graph_add_node",
                "id": "dash",
                "kind": "anim_state",
                "title": "Dash",
                "pos": [6.8, 3.6],
                "params": {"clip": "dash_burst", "speed": "1.6"},
            },
            {
                "op": "graph_connect",
                "from_node": "walk",
                "from_port": "exit",
                "to_node": "dash",
                "to_port": "enter",
                "label": "dash_pressed",
            },
            {
                "op": "graph_connect",
                "from_node": "dash",
                "from_port": "exit",
                "to_node": "idle",
                "to_port": "enter",
                "label": "dash_done",
            },
            {"op": "graph_auto_layout"},
            {"op": "graph_sync_or_export", "out_rel_path": "out/hero_anim_sm.json"},
            {"op": "capture_workbench", "label": "p14b_03_anim_sm_graph", "width": 1280, "height": 760},
            # Domain 4: VisualShader -> WGSL compile
            {"op": "open_node_graph", "domain": "visual_shader"},
            {"op": "graph_set_param", "node_id": "pulse", "key": "freq", "value": "4.5"},
            {"op": "graph_auto_layout"},
            {"op": "graph_sync_or_export", "out_rel_path": "out/visual_glow.wgsl"},
            {"op": "capture_workbench", "label": "p14b_04_visual_shader_wgsl", "width": 1280, "height": 760},
        ]
        p = _run_studio(studio_exe, stage, actions, out_dir, rep_path)
        assert p.returncode == 0, f"age-2d-studio failed:\n{p.stdout}\n{p.stderr}"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["graph_domain"] == "visual_shader", rep
        assert rep["graph_node_count"] == 6, rep
        assert rep["graph_edge_count"] == 4, rep
        assert not rep["graph_validation_issues"], rep["graph_validation_issues"]
        assert rep["compiled_wgsl_bytes"] >= 150, rep

        dlg_doc = json.loads((stage / "out" / "dialogue_synced.json").read_text(encoding="utf-8"))
        assert "epilogue" in dlg_doc["nodes"], dlg_doc
        qst_doc = json.loads((stage / "out" / "quest_dag.json").read_text(encoding="utf-8"))
        assert "stage_4_celebrate" in qst_doc["stages"], qst_doc
        sm_doc = json.loads((stage / "out" / "hero_anim_sm.json").read_text(encoding="utf-8"))
        assert len(sm_doc["states"]) == 5 and len(sm_doc["transitions"]) >= 6, sm_doc
        wgsl_src = (stage / "out" / "visual_glow.wgsl").read_text(encoding="utf-8")
        assert "fn age_canvas_fragment(" in wgsl_src and "sin(" in wgsl_src and "* 4.5" in wgsl_src, wgsl_src

        shots = [Path(pth) for pth in rep["workbench_captures"]]
        assert len(shots) == 4, shots
        hashes = [_check_png(s, (1280, 760)) for s in shots]
        assert len(set(hashes)) == 4, "All 4 P14-B Node Graph PNGs must be distinct!"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: 4 domains verified (cycle rejected, dlg=5, quest=4, anim_sm=5 states, "
            f"wgsl={rep['compiled_wgsl_bytes']}B, PNGs={len(shots)} distinct={len(set(hashes))})"
        )
    print("verify_p14b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
