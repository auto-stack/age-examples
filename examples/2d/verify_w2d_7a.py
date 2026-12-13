#!/usr/bin/env python3
"""Automated W2D-7A verification gate:
  1) Runs age-2d-window on examples/2d/shader_postfx_gpu_particles_2d
  2) Verifies custom_material_sprites_drawn >= 3, gpu_particle_count >= 4096,
     vector_primitives_drawn >= 2, postfx_enabled, and 3 distinct non-blank captures
  3) Optionally chains verify_w2d_6b.py unless --skip-6b is passed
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
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "debug" / "age-2d-window.exe",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build autographics-auto-driver --bin age-2d-window --release")


def sample_rgb(im: Image.Image, wx: float, wy: float, cam_left: float = 0.0, cam_w: float = 12.0, cam_h: float = 7.0):
    px = max(0, min(im.width - 1, int(round((wx - cam_left) / cam_w * im.width))))
    py = max(0, min(im.height - 1, int(round(wy / cam_h * im.height))))
    return im.getpixel((px, py))[:3]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-6b", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "shader_postfx_gpu_particles_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_7a_") as tmp:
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
            raise AssertionError(f"shader_postfx_gpu_particles_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["custom_material_sprites_drawn"] >= 3, f"expected >= 3 custom materials, got {rep['custom_material_sprites_drawn']}"
        assert rep["gpu_particle_count"] >= 4096, f"expected >= 4096 GPU particles, got {rep['gpu_particle_count']}"
        assert rep["vector_primitives_drawn"] >= 2, f"expected >= 2 vector primitives, got {rep['vector_primitives_drawn']}"
        assert rep["postfx_enabled"] is True, "expected postfx_enabled == True"

        caps = {c["label"]: c for c in rep["captures"]}
        labels = ("frame_base", "frame_dissolve_trail", "frame_bloom_reflection")
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        # Verify shrine reflection in water below (x=6.0, y=5.55 when cam_left=1.4) is warmer/brighter than far dark water
        im_refl = Image.open(caps["frame_bloom_reflection"]["path"]).convert("RGBA")
        shrine_water = sample_rgb(im_refl, 6.0, 5.55, cam_left=1.4)
        far_water = sample_rgb(im_refl, 11.8, 6.6, cam_left=1.4)
        assert sum(shrine_water) > sum(far_water) + 30, (
            f"expected lake reflection below shrine ({shrine_water}) brighter than far corner ({far_water})"
        )

        print(
            f"[PASS] shader_postfx_gpu_particles_2d (mats={rep['custom_material_sprites_drawn']}, "
            f"gpu_particles={rep['gpu_particle_count']}, vecs={rep['vector_primitives_drawn']}, "
            f"refl={shrine_water} vs {far_water})"
        )

    if not args.skip_6b:
        v6b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_6b.py"
        proc = subprocess.run(
            [sys.executable, str(v6b), "--auto-ui", str(args.auto_ui)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_6b chain failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] W2D-6B regression chain verified")

    print("W2D-7A GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
