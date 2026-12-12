#!/usr/bin/env python3
"""Automated W2D-2A verification gate (Lighting, Particles, Camera2D, PaperDoll, AnimNotify, WindRest Haven, W2D-1B regression)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
_BASE_ROOT = AGE_EXAMPLES.parents[2] if AGE_EXAMPLES.parent.name == ".worktree" else AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = _BASE_ROOT / "auto-ui"


def find_win2d(auto_ui_root: Path) -> Path:
    for profile in ("release", "debug"):
        p = auto_ui_root / "crates" / "autographics-auto-driver" / "target" / profile / "age-2d-window.exe"
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build autographics-auto-driver first")


def mean_luma(img: Image.Image, cx: int, cy: int, r: int = 6) -> float:
    total = 0.0
    n = 0
    for y in range(max(0, cy - r), min(img.height, cy + r + 1)):
        for x in range(max(0, cx - r), min(img.width, cx + r + 1)):
            pr, pg, pb, _ = img.getpixel((x, y))
            total += 0.299 * pr + 0.587 * pg + 0.114 * pb
            n += 1
    return total / max(n, 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-windrest", action="store_true")
    parser.add_argument("--skip-1b", action="store_true")
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    with tempfile.TemporaryDirectory(prefix="w2d_2a_") as tmp:
        # 1. lighting_particles_2d
        lp_out = Path(tmp) / "lighting_particles_2d"
        lp_rep = lp_out / "report.json"
        lp_proj = AGE_EXAMPLES / "examples" / "2d" / "lighting_particles_2d"
        proc = subprocess.run(
            [str(exe), "--project", str(lp_proj), "--out-dir", str(lp_out), "--report", str(lp_rep)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"lighting_particles_2d failed:\n{proc.stdout}\n{proc.stderr}")
        rep_lp = json.loads(lp_rep.read_text(encoding="utf-8"))
        assert rep_lp["active_particles"] > 0, f"expected active particles > 0, got {rep_lp['active_particles']}"
        caps = {c["label"]: c for c in rep_lp["captures"]}
        assert len({caps["noon"]["sha256"], caps["dusk"]["sha256"], caps["shake"]["sha256"]}) == 3

        noon_im = Image.open(caps["noon"]["path"]).convert("RGBA")
        dusk_im = Image.open(caps["dusk"]["path"]).convert("RGBA")
        noon_corner = mean_luma(noon_im, 20, 20)
        dusk_corner = mean_luma(dusk_im, 20, 20)
        # Camera top=0.625, height=6.75; lantern world=[8.5, 3.5] -> pixel ~(453, 153)
        dusk_lantern = mean_luma(dusk_im, 453, 153)
        assert dusk_corner < noon_corner - 20.0, f"dusk corner ({dusk_corner:.1f}) not darker than noon ({noon_corner:.1f})"
        assert dusk_lantern > dusk_corner + 30.0, f"lantern ({dusk_lantern:.1f}) not brighter than dusk corner ({dusk_corner:.1f})"
        print(f"[PASS] lighting_particles_2d (noon={noon_corner:.1f}, dusk_corner={dusk_corner:.1f}, lantern={dusk_lantern:.1f}, particles={rep_lp['active_particles']})")

        # 2. paperdoll_anim_notify
        pd_out = Path(tmp) / "paperdoll_anim_notify"
        pd_rep = pd_out / "report.json"
        pd_proj = AGE_EXAMPLES / "examples" / "2d" / "paperdoll_anim_notify"
        proc = subprocess.run(
            [str(exe), "--project", str(pd_proj), "--out-dir", str(pd_out), "--report", str(pd_rep)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"paperdoll_anim_notify failed:\n{proc.stdout}\n{proc.stderr}")
        rep_pd = json.loads(pd_rep.read_text(encoding="utf-8"))
        assert rep_pd["paper_doll_layers_drawn"] == 6, f"expected 6 layers, got {rep_pd['paper_doll_layers_drawn']}"
        notify_names = [n["event"] for n in rep_pd["anim_notifies"]]
        assert "hoe_strike" in notify_names, f"expected hoe_strike notify, got {notify_names}"
        assert rep_pd["active_particles"] > 0, f"expected soil burst particles, got {rep_pd['active_particles']}"
        pd_caps = {c["label"]: c for c in rep_pd["captures"]}
        assert len({pd_caps["idle"]["sha256"], pd_caps["tool_strike"]["sha256"], pd_caps["recolored_flash"]["sha256"]}) == 3
        print(f"[PASS] paperdoll_anim_notify (layers={rep_pd['paper_doll_layers_drawn']}, notifies={notify_names})")

    if not args.skip_windrest:
        manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
        proc = subprocess.run(["cargo", "test", "--manifest-path", str(manifest)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"windrest-haven cargo test failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] windrest-haven cargo test")

    if not args.skip_1b:
        v1b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_1b.py"
        proc = subprocess.run([sys.executable, str(v1b), "--auto-ui", str(args.auto_ui), "--skip-windrest"], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_1b regression failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] verify_w2d_1b + 1a regression")

    print("ALL W2D-2A GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
