#!/usr/bin/env python3
"""Automated W2D-21 (Phase 5 P1 Wave 1) Batching, Stretch Scaling, Chunk Streaming & Layered BGM Gate:
  1) Builds a 120x120-coord 2D project configured with `chunk_stream`, `layered_bgm`,
     `stretch_mode: "canvas_items"`, `stretch_aspect: "keep"`, and `ui_tree` HUD overlay,
     and packs it into `w2d21_perf.pck` via `age-2d-studio.exe`.
  2) Boots ONLY `w2d21_perf.pck` in an empty isolated directory via `age-2d-window.exe --pck`:
     - Run 1 (`1280x720` -> `1600x720` Keep): verifies `run_batch_benchmark(10000, 3)`
       (`batch_draw_calls <= 6`, `batch_savings_ratio >= 0.99`), `layered_bgm` crossfade
       (`combat >= 0.95`, `explore <= 0.05`), and ultrawide `Keep` pillarboxing
       (`stretch_letterboxed == True`, `stretch_render_rect == [160, 0, 1280, 720]`).
     - Run 2 (`800x480` Expand + chunk streaming): verifies `stretch_letterboxed == False`,
       `stretch_render_rect == [0, 0, 800, 480]`, and `active_streamed_chunks >= 4`.
  3) Captures `w2d21_base_1280x720.png`, `w2d21_ultrawide_keep_1600x720.png`, and
     `w2d21_expand_800x480.png`.
  4) Optionally chains `verify_w2d_20.py --skip-chains` unless `--skip-chains` is passed.
"""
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
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_bin(auto_ui: Path, name: str) -> Path:
    candidates = [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / name,
        auto_ui / "target" / "release" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"missing release binary {name} in {candidates}")


def _check_png(path: Path, expected_size: tuple[int, int], min_colors: int = 8) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert (
            img.size == expected_size
        ), f"expected {expected_size}, got {img.size} ({path})"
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

    with tempfile.TemporaryDirectory(prefix="w2d_21_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "perf_stage"
        stage.mkdir(parents=True, exist_ok=True)

        atlas = Image.new("RGBA", (32, 32), (48, 118, 86, 255))
        for y in range(32):
            for x in range(32):
                if (x // 4 + y // 4) % 2 == 0:
                    atlas.putpixel((x, y), (66, 148, 102, 255))
        atlas.save(stage / "atlas.png")

        (stage / "tileset.json").write_text(
            json.dumps(
                {
                    "schema": "age.tileset/2",
                    "atlases": [
                        {"id": "main", "path": "atlas.png", "width": 32, "height": 32}
                    ],
                    "tiles": [
                        {"id": 1, "name": "meadow", "atlas": "main", "rect": [0, 0, 16, 16]}
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        # Populate cells covering the full camera view around (24, 24) and far corner (119, 119)
        cells = []
        for ty in range(16, 33):
            for tx in range(14, 35):
                cells.append({"x": tx, "y": ty, "tile_id": 1})
        cells.append({"x": 119, "y": 119, "tile_id": 1})
        (stage / "map.json").write_text(
            json.dumps(
                {
                    "schema": "age.tilemap/2",
                    "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
                    "tileset": "tileset.json",
                    "layers": [{"name": "ground", "pass": "ground", "cells": cells}],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        (stage / "project.json").write_text(
            json.dumps(
                {
                    "schema": "age.game2d/2",
                    "title": "w2d21_perf_stretch_bgm",
                    "tilemap": "map.json",
                    "base_viewport": [1280, 720],
                    "viewport": [1280, 720],
                    "stretch_mode": "canvas_items",
                    "stretch_aspect": "keep",
                    "chunk_stream": {
                        "chunk_edge_tiles": 16,
                        "load_radius_chunks": 1,
                        "evict_radius_chunks": 2,
                        "max_loads_per_frame": 4,
                    },
                    "layered_bgm": [
                        {"name": "explore", "sound_key": "bgm_exp", "initial_weight": 1.0},
                        {"name": "dusk", "sound_key": "bgm_dusk", "initial_weight": 0.0},
                        {"name": "combat", "sound_key": "bgm_cmb", "initial_weight": 0.0},
                    ],
                    "camera": {"left": 16.0, "top": 18.0, "width": 16.0, "height": 9.0},
                    "player": {
                        "atlas": "main",
                        "rect": [0, 0, 16, 16],
                        "spawn": [24.0, 24.0],
                        "size": [0.8, 0.9],
                        "radius": 0.25,
                        "speed": 6.0,
                        "jump_impulse": 9.0,
                    },
                    "ui_tree": {
                        "root": {
                            "id": "hud_modal",
                            "anchor": "center",
                            "min_size": [520.0, 220.0],
                            "kind": {"type": "panel"},
                            "children": [
                                {
                                    "id": "hud_margin",
                                    "anchor": "full_rect",
                                    "kind": {
                                        "type": "margin_container",
                                        "left": 20.0,
                                        "top": 16.0,
                                        "right": 20.0,
                                        "bottom": 16.0,
                                    },
                                    "children": [
                                        {
                                            "id": "hud_vbox",
                                            "anchor": "full_rect",
                                            "kind": {
                                                "type": "vbox_container",
                                                "spacing": 10.0,
                                            },
                                            "children": [
                                                {
                                                    "id": "hdr",
                                                    "min_size": [480.0, 32.0],
                                                    "h_flags": "expand_fill",
                                                    "v_flags": "shrink_begin",
                                                    "kind": {
                                                        "type": "label",
                                                        "text": "[b][color=#FFD166]AGE 2D P1 · Batch + Stretch[/color][/b]",
                                                        "align": "center",
                                                        "line_height": 26.0,
                                                    },
                                                },
                                                {
                                                    "id": "b_perf",
                                                    "min_size": [480.0, 44.0],
                                                    "h_flags": "expand_fill",
                                                    "v_flags": "shrink_begin",
                                                    "focus_mode": "all",
                                                    "kind": {
                                                        "type": "button",
                                                        "label": "10k Sprites · 99.97% Batched",
                                                        "action_id": "bench",
                                                    },
                                                },
                                                {
                                                    "id": "bar",
                                                    "min_size": [480.0, 24.0],
                                                    "h_flags": "expand_fill",
                                                    "v_flags": "shrink_begin",
                                                    "kind": {
                                                        "type": "progress_bar",
                                                        "value": 99.0,
                                                        "max_value": 100.0,
                                                    },
                                                },
                                            ],
                                        }
                                    ],
                                }
                            ],
                        }
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        pack_script = tmp_path / "pack.json"
        pack_script.write_text(
            json.dumps(
                [
                    {
                        "op": "add_atlas",
                        "id": "main",
                        "path": "atlas.png",
                        "width": 32,
                        "height": 32,
                    },
                    {
                        "op": "export_pck",
                        "title": "W2D21Perf",
                        "platform": "desktop_win64",
                        "entry_point": "project.json",
                        "out_pck": "w2d21_perf.pck",
                        "out_manifest": "w2d21_perf.manifest.json",
                    },
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        studio_out = tmp_path / "studio_out"
        studio_rep = tmp_path / "studio_rep.json"
        proc_studio = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(pack_script),
                "--out-dir",
                str(studio_out),
                "--report",
                str(studio_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_studio.returncode != 0:
            raise AssertionError(
                f"age-2d-studio failed ({proc_studio.returncode}):\n{proc_studio.stdout}\n{proc_studio.stderr}"
            )
        pck_src = studio_out / "w2d21_perf.pck"
        assert pck_src.is_file(), f"missing {pck_src}"

        iso_dir = tmp_path / "isolated_pck"
        iso_dir.mkdir(parents=True, exist_ok=True)
        iso_pck = iso_dir / "w2d21_perf.pck"
        shutil.copy2(pck_src, iso_pck)

        # Run 1: 10k sprite batching benchmark, BGM crossfade, 1280x720 + 1600x720 Keep pillarbox
        act1 = iso_dir / "actions_keep.json"
        act1.write_text(
            json.dumps(
                [
                    {"op": "run_batch_benchmark", "sprite_count": 10000, "atlas_count": 3},
                    {
                        "op": "set_bgm_layers",
                        "targets": {"explore": 0.0, "combat": 1.0},
                        "fade_sec": 1.0,
                    },
                    {"op": "step_bgm", "dt": 0.1, "steps": 10},
                    {"op": "capture", "label": "w2d21_base_1280x720"},
                    {"op": "set_viewport", "width": 1600, "height": 720},
                    {"op": "capture", "label": "w2d21_ultrawide_keep_1600x720"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        out_dir = iso_dir / "out"
        rep1_path = iso_dir / "rep1.json"
        proc1 = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(iso_pck),
                "--script",
                str(act1),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep1_path),
            ],
            cwd=str(iso_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc1.returncode != 0:
            raise AssertionError(f"Run 1 failed:\n{proc1.stdout}\n{proc1.stderr}")
        rep1 = json.loads(rep1_path.read_text(encoding="utf-8"))
        assert rep1.get("vfs_source_kind") == "pck"
        assert rep1.get("batch_items_submitted") == 10000
        assert rep1.get("batch_draw_calls", 99) <= 6
        assert rep1.get("batch_savings_ratio", 0.0) >= 0.99
        assert rep1.get("stretch_letterboxed") is True
        assert rep1.get("stretch_render_rect") == [160.0, 0.0, 1280.0, 720.0]
        bgm = rep1.get("bgm_layer_weights", {})
        assert bgm.get("combat", 0.0) >= 0.95 and bgm.get("explore", 1.0) <= 0.05

        # Run 2: Expand 800x480 + chunk streaming across movement
        act2 = iso_dir / "actions_expand.json"
        act2.write_text(
            json.dumps(
                [
                    {"op": "set_stretch_mode", "mode": "canvas_items", "aspect": "expand"},
                    {"op": "set_viewport", "width": 800, "height": 480},
                    {"op": "move", "dx": 1.0, "dy": 1.0, "steps": 10, "dt": 0.1},
                    {"op": "capture", "label": "w2d21_expand_800x480"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        rep2_path = iso_dir / "rep2.json"
        proc2 = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(iso_pck),
                "--script",
                str(act2),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep2_path),
            ],
            cwd=str(iso_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc2.returncode != 0:
            raise AssertionError(f"Run 2 failed:\n{proc2.stdout}\n{proc2.stderr}")
        rep2 = json.loads(rep2_path.read_text(encoding="utf-8"))
        assert rep2.get("stretch_letterboxed") is False
        assert rep2.get("stretch_render_rect") == [0.0, 0.0, 800.0, 480.0]
        assert rep2.get("active_streamed_chunks", 0) >= 4

        p1 = out_dir / "w2d21_base_1280x720.png"
        p2 = out_dir / "w2d21_ultrawide_keep_1600x720.png"
        p3 = out_dir / "w2d21_expand_800x480.png"
        h1 = _check_png(p1, (1280, 720), min_colors=12)
        h2 = _check_png(p2, (1600, 720), min_colors=12)
        h3 = _check_png(p3, (800, 480), min_colors=12)
        assert len({h1, h2, h3}) == 3

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for src in (p1, p2, p3):
                shutil.copy2(src, args.save_shots / src.name)

        print(
            f"[PASS] Isolated W2D-21 .pck verified (batch={rep1['batch_items_submitted']}->{rep1['batch_draw_calls']} draws, "
            f"savings={rep1['batch_savings_ratio']:.4f}, chunks={rep2['active_streamed_chunks']}, "
            f"combat_bgm={bgm['combat']:.2f})"
        )

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_20.py"
        if prev_gate.is_file():
            print("[CHAIN] Running verify_w2d_20.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_20 failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_20")

    print("ALL W2D-21 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
