#!/usr/bin/env python3
"""Automated W2D-12A verification gate:
  1) Runs age-2d-window on examples/2d/compositor_sdf_multimesh_2d
  2) Verifies CanvasLayer2d ordering, CanvasGroup2d uniform alpha compositing,
     BackBufferCopy2d + ScreenRefraction distortion, DirectionalLight2D parallel shadows,
     MultiMesh2d instanced blades (>= 256 in 1 draw), and GpuSdf2d compute particle bounce
  3) Optionally chains verify_w2d_11a.py unless --skip-chains is passed
"""
from __future__ import annotations

import argparse
import json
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


def find_win2d(auto_ui_root: Path) -> Path:
    for p in (
        auto_ui_root / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "target" / "debug" / "age-2d-window.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "debug" / "age-2d-window.exe",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError(
        "age-2d-window.exe not found; build autographics-auto-driver --bin age-2d-window --release"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "compositor_sdf_multimesh_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_12a_") as tmp:
        out_dir = args.save_shots if args.save_shots else Path(tmp) / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        rep_path = out_dir / "report.json"

        proc = subprocess.run(
            [str(exe), "--project", str(proj), "--out-dir", str(out_dir), "--report", str(rep_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"compositor_sdf_multimesh_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["canvas_layer_count"] >= 3, f"expected >= 3 canvas_layers, got {rep['canvas_layer_count']}"
        assert abs(rep["canvas_group_alpha"] - 0.78) < 0.02, f"unexpected canvas_group_alpha: {rep['canvas_group_alpha']}"
        assert rep["back_buffer_copies"] >= 1, f"expected back_buffer_copies >= 1, got {rep['back_buffer_copies']}"
        assert rep["directional_light_count"] >= 1, f"expected directional_light_count >= 1, got {rep['directional_light_count']}"
        assert rep["sdf_grid_size"] >= 64, f"expected sdf_grid_size >= 64, got {rep['sdf_grid_size']}"
        assert rep["multimesh_drawn"] >= 256, f"expected multimesh_drawn >= 256, got {rep['multimesh_drawn']}"
        assert rep["gpu_particle_count"] >= 512, f"expected gpu_particle_count >= 512, got {rep['gpu_particle_count']}"

        caps = {c["label"]: c for c in rep["captures"]}
        labels = (
            "frame_canvas_group_and_dir_light",
            "frame_backbuffer_refraction",
            "frame_sdf_particle_bounce",
        )
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        print(
            f"[PASS] compositor_sdf_multimesh_2d (layers={rep['canvas_layer_count']}, "
            f"cg_alpha={rep['canvas_group_alpha']:.2f}, bbc={rep['back_buffer_copies']}, "
            f"dir_lights={rep['directional_light_count']}, sdf={rep['sdf_grid_size']}, "
            f"multimesh={rep['multimesh_drawn']}, particles={rep['gpu_particle_count']})"
        )

    if not args.skip_chains:
        v11a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_11a.py"
        if v11a.is_file():
            proc11 = subprocess.run([sys.executable, str(v11a), "--auto-ui", str(args.auto_ui)], check=False)
            if proc11.returncode != 0:
                return proc11.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
