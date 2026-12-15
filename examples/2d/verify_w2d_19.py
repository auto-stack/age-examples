#!/usr/bin/env python3
"""Automated W2D-19 (Phase 5 P0 Wave 1) Resolution-Independent UI Layout & Theme Gate:
  1) Builds a synthetic 2D project referencing `ui/menu.json` (`UiTree2d` + `cozy_wood`),
     packs it into `w2d19_ui.pck` via `age-2d-studio.exe`, and boots ONLY the `.pck` via
     `age-2d-window.exe --pck`, testing `1280x720` -> `ui_focus_move`/`ui_confirm`/
     `ui_click`/`ui_set_text`/`ui_set_progress` -> `set_viewport` `800x480`.
  2) Packs `WindRestHaven.pck` via `build_pck.py`, boots ONLY `WindRestHaven.exe` + `.pck`
     in an empty isolated dir, and verifies Title / SaveSlots / QuestLog `UiTree2d` screens.
  3) Optionally chains `verify_w2d_18.py --skip-chains` unless `--skip-chains` is passed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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


def _verify_engine_ui_pck(
    studio_exe: Path,
    window_exe: Path,
    tmp_path: Path,
    save_shots: Path | None,
) -> None:
    stage = tmp_path / "engine_ui_stage"
    (stage / "ui").mkdir(parents=True, exist_ok=True)

    # Simple patterned 32x32 RGBA tile atlas
    atlas = Image.new("RGBA", (32, 32), (58, 126, 82, 255))
    for y in range(32):
        for x in range(32):
            if (x // 4 + y // 4) % 2 == 0:
                atlas.putpixel((x, y), (74, 150, 98, 255))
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

    cells = [{"x": x, "y": y, "tile_id": 1} for y in range(8) for x in range(12)]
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

    ui_doc = {
        "root": {
            "id": "modal",
            "anchor": "center",
            "min_size": [540.0, 380.0],
            "kind": {"type": "panel"},
            "children": [
                {
                    "id": "margin",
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
                            "id": "vbox",
                            "anchor": "full_rect",
                            "kind": {"type": "vbox_container", "spacing": 10.0},
                            "children": [
                                {
                                    "id": "hdr",
                                    "min_size": [480.0, 32.0],
                                    "h_flags": "expand_fill",
                                    "v_flags": "shrink_begin",
                                    "kind": {
                                        "type": "label",
                                        "text": "[b][color=#FFD166]Adaptive UI · 1280x720[/color][/b]",
                                        "align": "center",
                                        "line_height": 28.0,
                                    },
                                },
                                {
                                    "id": "b_play",
                                    "min_size": [480.0, 44.0],
                                    "h_flags": "expand_fill",
                                    "v_flags": "shrink_begin",
                                    "focus_mode": "all",
                                    "kind": {
                                        "type": "button",
                                        "label": "Start Adventure",
                                        "action_id": "play",
                                    },
                                },
                                {
                                    "id": "b_opts",
                                    "min_size": [480.0, 44.0],
                                    "h_flags": "expand_fill",
                                    "v_flags": "shrink_begin",
                                    "focus_mode": "all",
                                    "kind": {
                                        "type": "button",
                                        "label": "Graphics & Audio",
                                        "action_id": "options",
                                    },
                                },
                                {
                                    "id": "b_quit",
                                    "min_size": [480.0, 44.0],
                                    "h_flags": "expand_fill",
                                    "v_flags": "shrink_begin",
                                    "focus_mode": "all",
                                    "kind": {
                                        "type": "button",
                                        "label": "Exit Title",
                                        "action_id": "quit",
                                    },
                                },
                                {
                                    "id": "hbox",
                                    "min_size": [480.0, 28.0],
                                    "h_flags": "expand_fill",
                                    "v_flags": "shrink_begin",
                                    "kind": {"type": "hbox_container", "spacing": 12.0},
                                    "children": [
                                        {
                                            "id": "bar",
                                            "min_size": [240.0, 24.0],
                                            "h_flags": "expand_fill",
                                            "v_flags": "shrink_center",
                                            "kind": {
                                                "type": "progress_bar",
                                                "value": 35.0,
                                                "max_value": 100.0,
                                            },
                                        },
                                        {
                                            "id": "status_lbl",
                                            "min_size": [220.0, 24.0],
                                            "h_flags": "shrink_end",
                                            "v_flags": "shrink_center",
                                            "kind": {
                                                "type": "label",
                                                "text": "[color=#B8D4E8]Ready[/color]",
                                                "align": "left",
                                                "line_height": 22.0,
                                            },
                                        },
                                    ],
                                },
                                {
                                    "id": "tail_spacer",
                                    "h_flags": "expand_fill",
                                    "v_flags": "expand_fill",
                                    "kind": {"type": "spacer"},
                                },
                            ],
                        }
                    ],
                },
            ],
        }
    }
    (stage / "ui" / "menu.json").write_text(json.dumps(ui_doc, indent=2), encoding="utf-8")

    (stage / "project.json").write_text(
        json.dumps(
            {
                "schema": "age.game2d/2",
                "title": "w2d19_ui_pck_gate",
                "tilemap": "map.json",
                "viewport": [1280, 720],
                "camera": {"left": 0.0, "top": 0.0, "width": 12.0, "height": 6.75},
                "player": {
                    "atlas": "main",
                    "rect": [0, 0, 16, 16],
                    "spawn": [3.0, 3.0],
                    "size": [0.7, 0.9],
                    "radius": 0.25,
                    "speed": 4.0,
                    "jump_impulse": 9.0,
                },
                "ui_tree_file": "ui/menu.json",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    pack_script = tmp_path / "pack_ui_script.json"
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
                    "title": "W2D19UiDemo",
                    "platform": "desktop_win64",
                    "entry_point": "project.json",
                    "out_pck": "w2d19_ui.pck",
                    "out_manifest": "w2d19_ui.manifest.json",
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
    pck_src = studio_out / "w2d19_ui.pck"
    assert pck_src.is_file(), f"missing {pck_src}"

    iso_dir = tmp_path / "isolated_engine_ui"
    iso_dir.mkdir(parents=True, exist_ok=True)
    iso_pck = iso_dir / "w2d19_ui.pck"
    shutil.copy2(pck_src, iso_pck)

    actions_path = iso_dir / "actions.json"
    actions_path.write_text(
        json.dumps(
            [
                {"op": "capture", "label": "w2d19_ui_1280x720"},
                {"op": "ui_focus_move", "dir": [0, 1]},
                {"op": "ui_confirm"},
                {"op": "ui_click", "px": [640.0, 358.0]},
                {
                    "op": "ui_set_text",
                    "id": "status_lbl",
                    "text": "[color=#66E0A3]Action OK![/color]",
                },
                {"op": "ui_set_progress", "id": "bar", "value": 85.0},
                {"op": "capture", "label": "w2d19_ui_focus_click"},
                {"op": "set_viewport", "width": 800, "height": 480},
                {
                    "op": "ui_set_text",
                    "id": "hdr",
                    "text": "[b][color=#FFD166]Adaptive UI · 800x480[/color][/b]",
                },
                {"op": "capture", "label": "w2d19_ui_800x480"},
            ],
            indent=2,
        ),
        encoding="utf-8",
    )

    win_out = iso_dir / "out"
    win_rep = iso_dir / "report.json"
    proc_win = subprocess.run(
        [
            str(window_exe),
            "--pck",
            str(iso_pck),
            "--script",
            str(actions_path),
            "--out-dir",
            str(win_out),
            "--report",
            str(win_rep),
        ],
        cwd=str(iso_dir),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_win.returncode != 0:
        raise AssertionError(
            f"age-2d-window --pck failed ({proc_win.returncode}):\n{proc_win.stdout}\n{proc_win.stderr}"
        )

    rep = json.loads(win_rep.read_text(encoding="utf-8"))
    assert rep.get("vfs_source_kind") == "pck", f"expected pck VFS: {rep}"
    assert rep.get("ui_focused_id") == "b_quit", f"expected b_quit focused: {rep}"
    assert rep.get("ui_actions_triggered") == [
        "options",
        "quit",
    ], f"unexpected ui_actions_triggered: {rep}"

    p1 = win_out / "w2d19_ui_1280x720.png"
    p2 = win_out / "w2d19_ui_focus_click.png"
    p3 = win_out / "w2d19_ui_800x480.png"
    h1 = _check_png(p1, (1280, 720), min_colors=12)
    h2 = _check_png(p2, (1280, 720), min_colors=12)
    h3 = _check_png(p3, (800, 480), min_colors=12)
    assert len({h1, h2, h3}) == 3, "expected 3 distinct engine UI screenshots"

    if save_shots:
        save_shots.mkdir(parents=True, exist_ok=True)
        for src in (p1, p2, p3):
            shutil.copy2(src, save_shots / src.name)

    print(
        f"[PASS] Engine UiTree2d .pck gate verified (focused={rep['ui_focused_id']}, "
        f"actions={rep['ui_actions_triggered']}, viewports=1280x720 & 800x480)"
    )


def _verify_windrest_ui_pck(
    auto_ui: Path,
    tmp_path: Path,
    save_shots: Path | None,
) -> None:
    exe_src = WINDREST_ROOT / "WindRestHaven.exe"
    if not exe_src.is_file():
        exe_src = WINDREST_ROOT / "runner" / "target" / "release" / "windrest-haven-runner.exe"
    assert exe_src.is_file(), f"missing WindRestHaven.exe at {exe_src}"

    build_pck_py = WINDREST_ROOT / "tools" / "build_pck.py"
    assert build_pck_py.is_file(), f"missing {build_pck_py}"

    pck_out = tmp_path / "wr_pck_build" / "WindRestHaven.pck"
    man_out = tmp_path / "wr_pck_build" / "WindRestHaven.manifest.json"
    proc_pack = subprocess.run(
        [
            sys.executable,
            str(build_pck_py),
            "--project",
            str(WINDREST_ROOT),
            "--auto-ui",
            str(auto_ui),
            "--out-pck",
            str(pck_out),
            "--out-manifest",
            str(man_out),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_pack.returncode != 0:
        raise AssertionError(
            f"build_pck.py failed ({proc_pack.returncode}):\n{proc_pack.stdout}\n{proc_pack.stderr}"
        )

    isolated = tmp_path / "isolated_windrest"
    isolated.mkdir(parents=True, exist_ok=True)
    iso_exe = isolated / "WindRestHaven.exe"
    iso_pck = isolated / "WindRestHaven.pck"
    shutil.copy2(exe_src, iso_exe)
    shutil.copy2(pck_out, iso_pck)

    shots_json = isolated / "w2d19_wr_shots.json"
    shots_json.write_text(
        json.dumps(
            [
                {
                    "name": "w2d19_windrest_title.png",
                    "x": 18.0,
                    "foot_y": 12.2,
                    "facing": "south",
                    "screen": "title",
                    "menu_move": [0, 0],
                },
                {
                    "name": "w2d19_windrest_save_slots.png",
                    "x": 18.0,
                    "foot_y": 12.2,
                    "facing": "south",
                    "save_slot": 1,
                    "screen": "save_slots",
                    "menu_move": [0, 1],
                },
                {
                    "name": "w2d19_windrest_quest_log.png",
                    "x": 18.2,
                    "foot_y": 12.1,
                    "facing": "south",
                    "screen": "quest_log",
                    "menu_move": [0, 1],
                },
            ],
            indent=2,
        ),
        encoding="utf-8",
    )

    out_dir = isolated / "shots"
    rep_path = isolated / "report.json"
    proc_game = subprocess.run(
        [
            str(iso_exe),
            "--pck",
            str(iso_pck),
            "--capture-dir",
            str(out_dir),
            "--script",
            str(shots_json),
            "--report",
            str(rep_path),
        ],
        cwd=str(isolated),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_game.returncode != 0:
        raise AssertionError(
            f"WindRestHaven --pck failed ({proc_game.returncode}):\n{proc_game.stdout}\n{proc_game.stderr}"
        )

    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    assert rep.get("vfs_source_kind") == "pck", f"expected pck VFS: {rep}"
    assert rep.get("shots_written") == 3, f"expected 3 shots: {rep}"

    names = [
        "w2d19_windrest_title.png",
        "w2d19_windrest_save_slots.png",
        "w2d19_windrest_quest_log.png",
    ]
    hashes = [_check_png(out_dir / n, (1280, 720), min_colors=12) for n in names]
    assert len(set(hashes)) == 3, f"expected 3 distinct WindRest UI PNGs: {hashes}"

    if save_shots:
        save_shots.mkdir(parents=True, exist_ok=True)
        for n in names:
            shutil.copy2(out_dir / n, save_shots / n)

    print(
        f"[PASS] WindRestHaven UiTree2d overlays verified "
        f"(entries={rep['vfs_entry_count']}, shots={rep['shots_written']})"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")

    with tempfile.TemporaryDirectory(prefix="w2d_19_") as tmp:
        tmp_path = Path(tmp)
        print("[1/2] Verifying engine UiTree2d (.pck VFS, focus/click, 1280x720 & 800x480)...")
        _verify_engine_ui_pck(studio_exe, window_exe, tmp_path, args.save_shots)

        print("[2/2] Verifying WindRestHaven UiTree2d overlays via single-PCK...")
        _verify_windrest_ui_pck(args.auto_ui, tmp_path, args.save_shots)

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_18.py"
        if prev_gate.is_file():
            print("[CHAIN] Running verify_w2d_18.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_18 failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_18")

    print("ALL W2D-19 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
