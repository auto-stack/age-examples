#!/usr/bin/env python3
"""Automated P16-B Gate: Studio 9.0 AutoTile 3x3 Live Preview, SHA-256 Asset Thumbnail Cache & Incremental Hot-Reload."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p16b_studio9_autotile_thumbs_hotreload"
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)

UPDATED_SCRIPT = """fn main() int {
    return 0
}

fn on_ready(ctx str) str {
    let me = node2d.self_id()
    let s1 = state.set_i32(me, "pulse", 42)
    let st = coro.set_stage(me, "idle", 1)
    if s1 >= 0 && st >= 0 {
        return ""
    }
    return ""
}
"""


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
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p16b_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        out_dir = tmp_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)

        print("[1/2] Checking AutoTile 3x3 Live Preview -> Stamp -> Asset Thumbnail Cache...")
        rep1 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "set_dock_sizes", "left_w": 236, "right_w": 268, "bottom_h": 162},
                {"op": "preview_auto_tile_brush", "layer": 0, "x": 8, "y": 6, "terrain_set": 1, "terrain_id": 1},
                {"op": "capture_workbench", "label": "p16b_01_autotile_live_preview", "width": 1280, "height": 760},
            ],
            out_dir,
            tmp_path / "rep1.json",
        )
        assert rep1.get("autotile_preview_count", 0) >= 3, rep1

        rep2 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "set_dock_sizes", "left_w": 236, "right_w": 268, "bottom_h": 162},
                {"op": "preview_auto_tile_brush", "layer": 0, "x": 8, "y": 6, "terrain_set": 1, "terrain_id": 1},
                {"op": "paint_auto_tile_brush", "layer": 0, "x": 8, "y": 6, "terrain_set": 1, "terrain_id": 1},
                {"op": "capture_workbench", "label": "p16b_02_autotile_stamped", "width": 1280, "height": 760},
                {"op": "build_asset_thumbnails", "open_assets_tab": False},
                {"op": "build_asset_thumbnails", "open_assets_tab": True},
                {"op": "capture_workbench", "label": "p16b_03_asset_thumbnail_gallery", "width": 1280, "height": 760},
                {"op": "doc_tab_new", "id": "alt_tab", "title": "AltTab"},
                {"op": "open_script_ide", "script_path": "scripts/hot_demo.at"},
                {"op": "save_script_file", "script_path": "scripts/hot_demo.at", "content": UPDATED_SCRIPT},
                {"op": "hot_reload_check"},
                {"op": "capture_workbench", "label": "p16b_04_hotreload_refreshed", "width": 1280, "height": 760},
            ],
            out_dir,
            tmp_path / "rep2.json",
        )
        assert rep2.get("autotile_preview_count") == 0, rep2
        assert rep2.get("thumbnail_count", 0) >= 6, rep2
        assert rep2.get("thumbnail_cache_misses", 0) >= 6, rep2
        assert rep2.get("thumbnail_cache_hits", 0) >= 6, rep2
        assert rep2.get("doc_tab_count") == 2, rep2
        assert rep2.get("hot_reload_count", 0) >= 1, rep2
        assert any(p.endswith("scripts/hot_demo.at") for p in rep2.get("hot_reloaded_scripts", [])), rep2
        assert rep2.get("lsp_diag_count") == 0, rep2

        print("[2/2] Verifying 4 distinct 1280x760 Studio 9.0 PNG captures...")
        shots = [
            out_dir / "p16b_01_autotile_live_preview.png",
            out_dir / "p16b_02_autotile_stamped.png",
            out_dir / "p16b_03_asset_thumbnail_gallery.png",
            out_dir / "p16b_04_hotreload_refreshed.png",
        ]
        hashes = [_check_png(s, (1280, 760)) for s in shots]
        assert len(set(hashes)) == 4, "All 4 P16-B Studio 9.0 screenshots must be distinct!"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: preview={rep1['autotile_preview_count']}, thumbs={rep2['thumbnail_count']} "
            f"(hits={rep2['thumbnail_cache_hits']}, misses={rep2['thumbnail_cache_misses']}), "
            f"hot_reloads={rep2['hot_reload_count']}, tabs={rep2['doc_tab_count']}, PNGs=4 (distinct=4)"
        )
    print("verify_p16b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
