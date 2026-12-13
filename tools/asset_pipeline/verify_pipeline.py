#!/usr/bin/env python3
"""End-to-End Verification Suite for AGE Asset Pipeline (`verify_pipeline.py`).

Tests all PLAN-078 tools together:
  1. `age_pbr_painter.py` 1K tileable PBR presets + weathered industrial stencil
  2. `age_rig_anim_kit.py` weapon+arm & humanoid skeletal GLBs with 4-channel PBR + NLA clips
  3. `age_asset_doctor.py --strict-pbr` JSON & limit checks (including Spirit_Deer_HD overflow check)
  4. `age_auto_lod.py` decimation from >30k tris down to <=5k tris
  5. `age_turnaround.py` 2x2 studio turnaround contact sheets
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

BLENDER_EXE = Path(r"E:\soft\Blender 5.3\blender.exe")
PIPELINE_DIR = Path(__file__).resolve().parent


def run(cmd: list[str], allow_fail: bool = False) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not allow_fail and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def blender_cmd(script: Path, script_args: list[str]) -> list[str]:
    return [
        str(BLENDER_EXE),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(script),
        "--",
        *script_args,
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify AGE Asset Pipeline end-to-end")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(r"D:\autostack\age-examples\artifacts\pipeline_verify"),
    )
    args = parser.parse_args(argv)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    # 1. PBR Painter verification
    tex_dir = out / "pbr_samples"
    for preset, stencil, bars in (
        ("gunmetal_worn", None, False),
        ("polymer_tactical", None, False),
        ("tactical_leather", None, False),
        ("kevlar_weave", None, False),
        ("desert_camo_cloth", None, False),
        ("sandstone_plaster", None, False),
        ("military_crate_wood", "A-SITE // 7.62", True),
    ):
        cmd = [
            sys.executable,
            str(PIPELINE_DIR / "age_pbr_painter.py"),
            "--preset",
            preset,
            "--size",
            "1024",
            "--out",
            str(tex_dir),
        ]
        if stencil:
            cmd.extend(["--stencil", stencil])
        if bars:
            cmd.append("--hazard-bars")
        run(cmd)
        alb = np.asarray(Image.open(tex_dir / f"{preset}_albedo.png"))
        nrm = np.asarray(Image.open(tex_dir / f"{preset}_normal.png"))
        orm = np.asarray(Image.open(tex_dir / f"{preset}_orm.png"))
        assert alb.shape == (1024, 1024, 4) and alb.std() > 4.0, f"bad albedo for {preset}"
        assert nrm.shape == (1024, 1024, 3) and abs(nrm[..., 2].mean() - 255.0) < 40.0, f"bad normal for {preset}"
        assert orm.shape == (1024, 1024, 3) and orm[..., 0].mean() > 120.0, f"bad orm for {preset}"
    print("[1/5] age_pbr_painter 1K PBR + stencil check PASS")

    # 2. Rig & Anim Kit self-test in Blender 5.3
    rig_dir = out / "rigs"
    run(blender_cmd(PIPELINE_DIR / "age_rig_anim_kit.py", ["--self-test-dir", str(rig_dir), "--tex-dir", str(tex_dir)]))
    weapon_glb = rig_dir / "test_weapon_rig.glb"
    human_glb = rig_dir / "test_humanoid_rig.glb"
    assert weapon_glb.exists() and human_glb.exists()
    print("[2/5] age_rig_anim_kit Blender 5.3 GLB export PASS")

    # 3. Doctor strict PBR + animation + Spirit_Deer_HD overflow check
    doc_proc = run([
        sys.executable,
        str(PIPELINE_DIR / "age_asset_doctor.py"),
        str(rig_dir),
        "--strict-pbr",
        "--json",
    ])
    reports = json.loads(doc_proc.stdout)
    by_name = {Path(r["path"]).name: r for r in reports}
    w_rep = by_name["test_weapon_rig.glb"]
    h_rep = by_name["test_humanoid_rig.glb"]
    assert not w_rep["errors"], f"weapon errors: {w_rep['errors']}"
    assert not h_rep["errors"], f"human errors: {h_rep['errors']}"
    assert {c["name"] for c in w_rep["animation_clips"]} == {"idle", "fire", "reload", "equip"}
    assert {c["name"] for c in h_rep["animation_clips"]} == {"idle", "walk", "crouch", "fire", "death"}
    assert h_rep["max_skin_joints"] >= 10
    assert all(m["baseColor"] and m["normal"] and m["metallicRoughness"] for m in w_rep["materials"])
    assert all(m["baseColor"] and m["normal"] and m["metallicRoughness"] for m in h_rep["materials"])

    deer_glb = Path(r"D:\autostack\age-examples\showcases\ai-3d-games\xianxia_cloud_realm\modeling\spirit_deer_hd\Spirit_Deer_HD.glb")
    if deer_glb.exists():
        deer_proc = run(
            [sys.executable, str(PIPELINE_DIR / "age_asset_doctor.py"), str(deer_glb), "--json"],
            allow_fail=True,
        )
        assert deer_proc.returncode == 1
        deer_rep = json.loads(deer_proc.stdout)[0]
        assert any("4096x4096" in e for e in deer_rep["errors"])
        assert any("vertices=190858" in e for e in deer_rep["errors"])
    print("[3/5] age_asset_doctor strict PBR + clip + overflow audit PASS")

    # 4. Auto-LOD check (create ~32k tri sphere -> decimate to <=5k tris)
    hi_glb = out / "high_poly_sphere.glb"
    lod_glb = out / "lod0_sphere.glb"
    run([
        str(BLENDER_EXE),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python-expr",
        f"import bpy; bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=128); bpy.ops.export_scene.gltf(filepath=r'{hi_glb}', export_format='GLB')",
    ])
    run(blender_cmd(PIPELINE_DIR / "age_auto_lod.py", ["--in", str(hi_glb), "--out", str(lod_glb), "--target-tris", "4000"]))
    lod_rep = json.loads(run([sys.executable, str(PIPELINE_DIR / "age_asset_doctor.py"), str(lod_glb), "--json"]).stdout)[0]
    assert not lod_rep["errors"] and lod_rep["triangles"] <= 5000, f"unexpected LOD result: {lod_rep}"
    print(f"[4/5] age_auto_lod 32k -> {lod_rep['triangles']} tris PASS")

    # 5. Turnaround 2x2 renders
    ta_weapon = out / "turnaround_weapon.png"
    ta_human = out / "turnaround_humanoid.png"
    run(blender_cmd(PIPELINE_DIR / "age_turnaround.py", ["--in", str(weapon_glb), "--out", str(ta_weapon), "--size", "1024"]))
    run(blender_cmd(PIPELINE_DIR / "age_turnaround.py", ["--in", str(human_glb), "--out", str(ta_human), "--size", "1024"]))
    for ta in (ta_weapon, ta_human):
        im = Image.open(ta)
        assert im.size == (1024, 1024)
        assert np.asarray(im).std() > 15.0
    print("[5/5] age_turnaround 2x2 studio sheet render PASS")
    print("PASS: ALL PLAN-078 PIPELINE CHECKS SUCCEEDED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
