#!/usr/bin/env python3
"""AAA First-Person Firearms & Tactical Gloved Arms Builder (PLAN-079).

Two-phase execution:
  System Python (`python tools/build_fps_weapons.py`):
    1. Generates 512px/256px COD/Saltline-grade PBR texture sets (`gunmetal_worn`,
       `wood_rifle`, `tactical_leather`, `polymer_tactical`, `olive_drab_metal`,
       `chrome_brushed`, `bakelite_mag`, `awp_olive`, `ct_sleeve`) into `artifacts/plan_079_tex/`.
    2. Invokes headless Blender 5.3 (`--blender`) to sculpt & rig all 5 weapons:
         - First-person viewmodels with CT tactical gloved arms & 4 NLA clips:
             `vm-rifle.glb`, `vm-awp.glb`, `vm-deagle.glb`, `vm-knife.glb`, `vm-grenade.glb`
         - Static weapon-only world / 3P / pickup models:
             `weapon-rifle.glb`, `weapon-awp.glb`, `weapon-deagle.glb`,
             `weapon-knife.glb`, `weapon-grenade.glb`
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIPELINE_DIR = ROOT / "tools" / "asset_pipeline"
ASSETS_DIR = ROOT / "showcases" / "ai-3d-games" / "arena_fps_bot" / "assets"
DEFAULT_BLENDER = Path(r"E:\soft\Blender 5.3\blender.exe")
DEFAULT_TEX_DIR = Path(r"D:\autostack\age-examples\artifacts\plan_079_tex")


# ---------------------------------------------------------------------------
# Phase 1: System-Python PBR texture preparation (uses numpy + scipy + PIL)
# ---------------------------------------------------------------------------

def _save_triplet_arrays(out_dir: Path, name: str, alb_u8, nrm_u8, orm_u8) -> None:
    from PIL import Image  # noqa: PLC0415

    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(alb_u8, mode="RGBA").save(out_dir / f"{name}_albedo.png", optimize=True)
    Image.fromarray(nrm_u8, mode="RGB").save(out_dir / f"{name}_normal.png", optimize=True)
    Image.fromarray(orm_u8, mode="RGB").save(out_dir / f"{name}_orm.png", optimize=True)


def _generate_custom_pbr(out_dir: Path, name: str, size: int, seed: int) -> None:
    import numpy as np  # noqa: PLC0415
    sys.path.insert(0, str(PIPELINE_DIR))
    import age_pbr_painter as painter  # noqa: E402, PLC0415

    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[:, None]
    n_macro = painter._fbm(rng, size, ((4, 0.5), (8, 0.3), (16, 0.2)))
    n_med = painter._fbm(rng, size, ((16, 0.45), (32, 0.35), (64, 0.20)))
    n_fine = painter._fbm(rng, size, ((64, 0.4), (128, 0.35), (min(size, 256), 0.25)))
    alpha = np.full((size, size), 1.0, dtype=np.float32)

    if name == "chrome_brushed":
        brush = painter._directional_streak(rng, size, max(24, size // 6), sigma_x=max(10.0, size / 24.0))
        albedo = painter._mix_rgb((0.68, 0.71, 0.75), (0.88, 0.90, 0.94), 0.72 * brush + 0.28 * n_med)
        height = 0.70 * brush + 0.30 * n_fine
        ao = np.clip(0.90 + 0.10 * brush, 0.72, 1.0)
        roughness = np.clip(0.16 + 0.12 * (1.0 - brush) + 0.04 * n_fine, 0.12, 0.34)
        metallic = np.full((size, size), 0.96, dtype=np.float32)
        nrm_strength = 1.15
    elif name == "bakelite_mag":
        fibers = painter._directional_streak(rng, size, max(16, size // 10), sigma_x=max(6.0, size / 40.0))
        mottle = np.clip(0.55 * fibers + 0.45 * n_macro, 0.0, 1.0)
        albedo = painter._mix_rgb((0.30, 0.10, 0.038), (0.58, 0.22, 0.075), mottle)
        height = 0.50 * fibers + 0.30 * n_med + 0.20 * n_fine
        ao = np.clip(0.84 + 0.16 * fibers, 0.62, 1.0)
        roughness = np.clip(0.32 + 0.22 * (1.0 - mottle) + 0.08 * n_fine, 0.24, 0.60)
        metallic = np.full((size, size), 0.04, dtype=np.float32)
        nrm_strength = 1.6
    elif name == "awp_olive":
        stipple = np.clip(0.55 * n_fine + 0.45 * n_med, 0.0, 1.0)
        edge_scuff = np.clip((n_macro - 0.68) * 3.0, 0.0, 1.0)
        olive = painter._mix_rgb((0.18, 0.25, 0.14), (0.28, 0.36, 0.21), 0.6 * stipple + 0.4 * n_macro)
        albedo = olive * (1.0 - edge_scuff[..., None] * 0.25) + np.array([0.38, 0.42, 0.34], dtype=np.float32) * edge_scuff[..., None] * 0.25
        height = 0.60 * stipple + 0.40 * (1.0 - edge_scuff)
        ao = np.clip(0.84 + 0.16 * stipple - 0.10 * edge_scuff, 0.55, 1.0)
        roughness = np.clip(0.48 - 0.16 * edge_scuff + 0.10 * n_fine, 0.28, 0.68)
        metallic = np.full((size, size), 0.08, dtype=np.float32)
        nrm_strength = 1.9
    else:  # ct_sleeve: dark navy ripstop weave
        grid_u = np.clip((0.06 - np.minimum(np.mod(u * 24.0, 1.0), 1.0 - np.mod(u * 24.0, 1.0))) / 0.06, 0.0, 1.0)
        grid_v = np.clip((0.06 - np.minimum(np.mod(v * 24.0, 1.0), 1.0 - np.mod(v * 24.0, 1.0))) / 0.06, 0.0, 1.0)
        ripstop = np.maximum(grid_u, grid_v)
        twill = 0.5 + 0.5 * np.sin((u * 96.0 + v * 96.0) * math.pi)
        albedo = painter._mix_rgb((0.075, 0.105, 0.165), (0.13, 0.175, 0.265), 0.45 * ripstop + 0.35 * twill + 0.20 * n_macro)
        height = 0.45 * ripstop + 0.35 * twill + 0.20 * n_fine
        ao = np.clip(0.78 + 0.22 * twill - 0.12 * ripstop, 0.5, 1.0)
        roughness = np.clip(0.76 - 0.14 * ripstop + 0.08 * n_med, 0.54, 0.90)
        metallic = np.full((size, size), 0.02, dtype=np.float32)
        nrm_strength = 2.2

    alb_u8 = np.concatenate(
        [np.clip(albedo * 255.0, 0.0, 255.0).astype(np.uint8), np.clip(alpha * 255.0, 0.0, 255.0)[..., None].astype(np.uint8)],
        axis=-1,
    )
    nrm_u8 = painter._height_to_normal(height, strength=nrm_strength)
    orm_u8 = np.stack(
        [np.clip(ao * 255.0, 0.0, 255.0), np.clip(roughness * 255.0, 0.0, 255.0), np.clip(metallic * 255.0, 0.0, 255.0)],
        axis=-1,
    ).astype(np.uint8)
    _save_triplet_arrays(out_dir, name, alb_u8, nrm_u8, orm_u8)


def prepare_textures(tex_root: Path) -> None:
    sys.path.insert(0, str(PIPELINE_DIR))
    import age_pbr_painter as painter  # noqa: E402, PLC0415

    dir_512 = tex_root / "512"
    dir_256 = tex_root / "256"
    dir_128 = tex_root / "128"
    dir_64 = tex_root / "64"

    for preset, seed in (
        ("gunmetal_worn", 101),
        ("wood_rifle", 102),
    ):
        painter.generate_pbr_triplet(preset, dir_512, name=preset, size=512, seed=seed)
    _generate_custom_pbr(dir_512, "awp_olive", 512, 103)
    _generate_custom_pbr(dir_512, "chrome_brushed", 512, 104)

    for preset, seed in (
        ("gunmetal_worn", 201),
        ("wood_rifle", 202),
        ("polymer_tactical", 203),
        ("tactical_leather", 204),
        ("olive_drab_metal", 205),
    ):
        painter.generate_pbr_triplet(preset, dir_256, name=preset, size=256, seed=seed)
    for cname, seed in (
        ("bakelite_mag", 206),
        ("awp_olive", 207),
        ("chrome_brushed", 208),
        ("ct_sleeve", 209),
    ):
        _generate_custom_pbr(dir_256, cname, 256, seed)

    # Compact 128px PBR maps for secondary trim & ripstop sleeves to leave >= 38 MiB deform headroom for PLAN-080
    painter.generate_pbr_triplet("polymer_tactical", dir_128, name="polymer_tactical", size=128, seed=303)
    painter.generate_pbr_triplet("tactical_leather", dir_128, name="tactical_leather", size=128, seed=304)
    _generate_custom_pbr(dir_128, "ct_sleeve", 128, 309)

    # Minimal 64px solid PBR maps for emissive sights/lenses so `--strict-pbr` passes with zero errors
    import numpy as np  # noqa: PLC0415
    for ename, rgb in (
        ("emit_red", (250, 42, 26)),
        ("emit_tritium", (46, 245, 115)),
        ("emit_cyan", (32, 198, 245)),
        ("emit_gold", (240, 184, 42)),
    ):
        alb = np.tile(np.array([rgb[0], rgb[1], rgb[2], 255], dtype=np.uint8), (64, 64, 1))
        nrm = np.tile(np.array([128, 128, 255], dtype=np.uint8), (64, 64, 1))
        orm = np.tile(np.array([255, 56, 12], dtype=np.uint8), (64, 64, 1))
        _save_triplet_arrays(dir_64, ename, alb, nrm, orm)


# ---------------------------------------------------------------------------
# Phase 2: Blender 5.3 Hard-Surface CAD & CT Gloved Arms Builder
# ---------------------------------------------------------------------------

def _blender_main(tex_root: Path, out_dir: Path) -> None:
    import bpy  # noqa: PLC0415

    sys.path.insert(0, str(PIPELINE_DIR))
    import age_rig_anim_kit as kit  # noqa: E402, PLC0415

    def tex(tier: str, name: str) -> dict[str, Path]:
        base = tex_root / tier
        return {
            "albedo": base / f"{name}_albedo.png",
            "normal": base / f"{name}_normal.png",
            "orm": base / f"{name}_orm.png",
        }

    def make_emissive_mat(name: str, tex_name: str, rgb: tuple[float, float, float], emit: float = 2.6):
        t = tex("64", tex_name)
        return kit.make_pbr_material(
            name,
            albedo_path=t["albedo"],
            normal_path=t["normal"],
            orm_path=t["orm"],
            metallic=0.05,
            roughness=0.22,
            emissive=rgb,
            emissive_strength=emit,
        )

    def mat_from(name: str, tier: str, tex_name: str, rough: float = 0.45, metal: float = 0.0):
        t = tex(tier, tex_name)
        return kit.make_pbr_material(
            name,
            albedo_path=t["albedo"],
            normal_path=t["normal"],
            orm_path=t["orm"],
            roughness=rough,
            metallic=metal,
        )

    def bake_transforms(objs: list) -> list:
        bpy.ops.object.select_all(action="DESELECT")
        clean = []
        for obj in objs:
            if obj is None or obj.type != "MESH":
                continue
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            obj.select_set(False)
            clean.append(obj)
        return clean

    def build_ct_gloved_arms(
        hand_l_pos: tuple[float, float, float],
        hand_r_pos: tuple[float, float, float],
        m_glove,
        m_sleeve,
        m_trim,
        left_present: bool = True,
        left_grip_pinch: bool = True,
        right_pistol_grip: bool = True,
        arm_reach: float = 1.0,
    ) -> dict[str, list]:
        """Sculpt Counter-Terrorist navy ripstop sleeves + armored matte-leather gloved hands."""
        arm_l_parts: list = []
        arm_r_parts: list = []

        def add_arm(
            side: str,
            wrist: tuple[float, float, float],
            elbow: tuple[float, float, float],
            grip_pinch: bool,
            pistol_grip: bool,
        ) -> list:
            parts = []
            parts.append(
                kit.tube_curve(
                    f"sleeve_{side}",
                    [elbow, ((elbow[0] + wrist[0]) * 0.5, (elbow[1] + wrist[1]) * 0.5, (elbow[2] + wrist[2]) * 0.5 - 0.008), wrist],
                    radius=0.040,
                    mat=m_sleeve,
                    resolution=8,
                    bevel_res=4,
                    uv_scale=4.0,
                )
            )
            # Velcro tactical cuff band at wrist
            cuff_pos = (
                wrist[0] * 0.85 + elbow[0] * 0.15,
                wrist[1] * 0.85 + elbow[1] * 0.15,
                wrist[2] * 0.85 + elbow[2] * 0.15,
            )
            parts.append(kit.bevel_box(f"cuff_{side}", cuff_pos, (0.068, 0.034, 0.060), m_trim, bevel=0.004, segments=1, uv_scale=4.0))

            wx, wy, wz = wrist
            sx = -1.0 if side == "l" else 1.0
            # Palm core
            parts.append(kit.bevel_box(f"palm_{side}", (wx, wy + 0.036, wz), (0.060, 0.074, 0.040), m_glove, bevel=0.007, segments=2, uv_scale=4.0))
            # Armored Kevlar knuckle bar
            parts.append(kit.bevel_box(f"knuckle_{side}", (wx - sx * 0.014, wy + 0.056, wz + 0.017), (0.054, 0.032, 0.016), m_trim, bevel=0.004, segments=1, uv_scale=5.0))

            if grip_pinch:
                for fi in range(4):
                    fy = wy + 0.042 + fi * 0.016
                    parts.append(kit.bevel_box(f"f_prox_{side}_{fi}", (wx + sx * 0.012, fy, wz - 0.012), (0.014, 0.013, 0.032), m_glove, rot=(0.0, sx * 0.52, 0.0), bevel=0.003, segments=1))
                    parts.append(kit.bevel_box(f"f_dist_{side}_{fi}", (wx - sx * 0.012, fy, wz - 0.018), (0.013, 0.012, 0.026), m_glove, rot=(0.0, -sx * 0.72, 0.0), bevel=0.003, segments=1))
                parts.append(kit.bevel_box(f"thumb_{side}", (wx + sx * 0.024, wy + 0.052, wz + 0.016), (0.016, 0.044, 0.016), m_glove, rot=(0.15, 0.0, sx * 0.25), bevel=0.003, segments=1))
            elif pistol_grip:
                parts.append(kit.bevel_box(f"idx_f_{side}", (wx - 0.018, wy + 0.066, wz + 0.008), (0.013, 0.046, 0.013), m_glove, rot=(0.08, 0.0, 0.22), bevel=0.003, segments=1))
                for fi in range(1, 4):
                    fz = wz - 0.008 - fi * 0.016
                    parts.append(kit.bevel_box(f"wrap_f_{side}_{fi}", (wx - 0.016, wy + 0.048, fz), (0.038, 0.034, 0.013), m_glove, rot=(0.0, 0.0, -0.30), bevel=0.003, segments=1))
                parts.append(kit.bevel_box(f"thumb_r_{side}", (wx - 0.024, wy + 0.022, wz + 0.018), (0.016, 0.042, 0.016), m_glove, rot=(0.18, 0.0, -0.30), bevel=0.003, segments=1))
            else:
                for fi in range(4):
                    fy = wy + 0.058 + fi * 0.011
                    parts.append(kit.bevel_box(f"open_f_{side}_{fi}", (wx - sx * 0.008, fy, wz + 0.002), (0.013, 0.034, 0.013), m_glove, rot=(-0.35, 0.0, 0.0), bevel=0.003, segments=1))
                parts.append(kit.bevel_box(f"thumb_open_{side}", (wx + sx * 0.026, wy + 0.046, wz + 0.012), (0.015, 0.036, 0.014), m_glove, bevel=0.003, segments=1))
            return bake_transforms(parts)

        arm_r_parts = add_arm(
            "r",
            wrist=hand_r_pos,
            elbow=(0.22 * arm_reach, -0.26 * arm_reach, -0.20 * arm_reach),
            grip_pinch=not right_pistol_grip,
            pistol_grip=right_pistol_grip,
        )
        if left_present:
            arm_l_parts = add_arm(
                "l",
                wrist=hand_l_pos,
                elbow=(-0.26 * arm_reach, -0.26 * arm_reach, -0.20 * arm_reach),
                grip_pinch=left_grip_pinch,
                pistol_grip=False,
            )
        return {"arm_l": arm_l_parts, "arm_r": arm_r_parts}

    def export_static_and_vm(
        name_slug: str,
        build_gun_fn,
        vm_tier: str,
        static_tier: str,
        hand_l_pos,
        hand_r_pos,
        *,
        left_present: bool = True,
        left_grip_pinch: bool = True,
        right_pistol_grip: bool = True,
        arm_reach: float = 1.0,
        bolt_names: tuple[str, ...] = ("BoltCarrier", "ChargingHandle", "Slide"),
        mag_names: tuple[str, ...] = ("MagBody", "MagFloor", "MagUpper", "MagLower"),
    ) -> None:
        # 1) Static weapon-only GLB (256px textures)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        part_map_static = build_gun_fn(static_tier)
        all_parts = []
        for objs in part_map_static.values():
            all_parts.extend(objs)
        bake_transforms(all_parts)
        # Group by material slot so static parts stay <= 8 (< 16)
        by_mat: dict[str, list] = {}
        for obj in all_parts:
            mname = obj.data.materials[0].name if obj.data.materials else "default"
            by_mat.setdefault(mname, []).append(obj)
        for mname, group in by_mat.items():
            if len(group) > 1:
                kit.join_objects(f"{name_slug}_{mname}", group)
        kit.export_age_glb(out_dir / f"weapon-{name_slug}.glb", skinned=False)

        # 2) Skinned 1P Viewmodel GLB with CT gloved arms + 4 NLA clips
        bpy.ops.wm.read_factory_settings(use_empty=True)
        part_map_vm = build_gun_fn(vm_tier)
        # Reclassify into skeletal bone buckets (`receiver`, `bolt`, `magazine`)
        bone_buckets: dict[str, list] = {"receiver": [], "bolt": [], "magazine": []}
        for part_key, objs in part_map_vm.items():
            if part_key in bolt_names:
                bone_buckets["bolt"].extend(objs)
            elif part_key in mag_names:
                bone_buckets["magazine"].extend(objs)
            else:
                bone_buckets["receiver"].extend(objs)

        m_glove = mat_from("CT_Glove", "128", "tactical_leather", rough=0.58, metal=0.02)
        m_sleeve = mat_from("CT_Sleeve", "128", "ct_sleeve", rough=0.78, metal=0.02)
        m_trim = mat_from("CT_Trim", "128", "polymer_tactical", rough=0.62, metal=0.04)
        arm_buckets = build_ct_gloved_arms(
            hand_l_pos,
            hand_r_pos,
            m_glove,
            m_sleeve,
            m_trim,
            left_present=left_present,
            left_grip_pinch=left_grip_pinch,
            right_pistol_grip=right_pistol_grip,
            arm_reach=arm_reach,
        )
        bone_buckets["arm_l"] = arm_buckets["arm_l"]
        bone_buckets["arm_r"] = arm_buckets["arm_r"]

        for key, objs in bone_buckets.items():
            bone_buckets[key] = bake_transforms(objs)

        kit.build_weapon_rig_and_actions(bone_buckets, armature_name=f"{name_slug}_vm_rig")
        kit.export_age_glb(out_dir / f"vm-{name_slug}.glb", skinned=True)

    # ------------------------------------------------------------------
    # Weapon 1: Tactical AK-47 (Blueprint: ak47_tactical_4view)
    # ------------------------------------------------------------------
    def build_ak47(tier: str) -> dict[str, list]:
        m_steel = mat_from("AK_Steel", tier, "gunmetal_worn", rough=0.32, metal=0.88)
        m_wood = mat_from("AK_Walnut", tier, "wood_rifle", rough=0.44, metal=0.0)
        m_poly = mat_from("AK_Polymer", "128", "polymer_tactical", rough=0.64, metal=0.04)
        m_bakelite = mat_from("AK_Bakelite", "256", "bakelite_mag", rough=0.38, metal=0.04)
        m_reticle = make_emissive_mat("AK_HoloReticle", "emit_red", (0.98, 0.16, 0.10), emit=3.8)
        m_tritium = make_emissive_mat("AK_Tritium", "emit_tritium", (0.18, 0.96, 0.45), emit=2.6)

        rec = [
            kit.bevel_box("ReceiverMain", (0.0, 0.04, -0.002), (0.044, 0.28, 0.056), m_steel, bevel=0.004, segments=2, uv_scale=4.0),
            # Ribbed top dust cover
            kit.bevel_box("DustCover", (0.0, 0.035, 0.032), (0.038, 0.24, 0.022), m_steel, bevel=0.006, segments=2, uv_scale=4.0),
            # Side rivets & selector
            kit.bevel_box("SafetySelector", (0.025, 0.00, 0.006), (0.006, 0.095, 0.014), m_steel, rot=(0.08, 0.0, 0.0), bevel=0.001, segments=1),
            kit.bevel_box("FrontTrunnion", (0.0, 0.19, 0.004), (0.048, 0.045, 0.056), m_steel, bevel=0.003, segments=1),
            # Barrel + cleaning rod + gas tube + gas block + front sight + slant brake
            kit.lathe_profile("Barrel", [(0.012, 0.18), (0.011, 0.46), (0.0095, 0.66), (0.013, 0.675), (0.013, 0.72), (0.004, 0.722)], m_steel, axis="Y", segments=18, uv_scale=6.0),
            kit.lathe_profile("CleaningRod", [(0.0035, 0.22), (0.0035, 0.62)], m_steel, axis="Y", location=(0.0, 0.0, -0.015), segments=8),
            kit.lathe_profile("GasTube", [(0.010, 0.19), (0.0105, 0.42), (0.013, 0.44), (0.013, 0.465)], m_steel, axis="Y", location=(0.0, 0.0, 0.030), segments=14),
            kit.bevel_box("GasBlock", (0.0, 0.455, 0.018), (0.024, 0.036, 0.044), m_steel, bevel=0.002, segments=1),
            kit.bevel_box("FrontSightBase", (0.0, 0.615, 0.022), (0.022, 0.032, 0.056), m_steel, bevel=0.002, segments=1),
            kit.bevel_box("FrontSightHoodL", (-0.011, 0.615, 0.062), (0.004, 0.018, 0.028), m_steel, rot=(0.0, 0.14, 0.0), bevel=0.0008, segments=1),
            kit.bevel_box("FrontSightHoodR", (0.011, 0.615, 0.062), (0.004, 0.018, 0.028), m_steel, rot=(0.0, -0.14, 0.0), bevel=0.0008, segments=1),
            kit.bevel_box("FrontTritiumPin", (0.0, 0.615, 0.064), (0.0035, 0.005, 0.018), m_tritium, bevel=0.0005, segments=1),
            # Picatinny 1913 top rail + compact holographic sight (open window so crosshair stays clear!)
            kit.picatinny_rail("TopRail", -0.055, 0.155, 0.043, m_poly, width=0.021),
            kit.bevel_box("HoloBase", (0.0, 0.055, 0.054), (0.034, 0.088, 0.015), m_poly, bevel=0.002, segments=1),
            kit.bevel_box("HoloHoodL", (-0.018, 0.055, 0.078), (0.005, 0.072, 0.036), m_poly, bevel=0.002, segments=1),
            kit.bevel_box("HoloHoodR", (0.018, 0.055, 0.078), (0.005, 0.072, 0.036), m_poly, bevel=0.002, segments=1),
            kit.bevel_box("HoloRoof", (0.0, 0.055, 0.095), (0.041, 0.072, 0.006), m_poly, bevel=0.002, segments=1),
            kit.bevel_box("HoloDot", (0.0, 0.055, 0.077), (0.003, 0.002, 0.003), m_reticle, bevel=0.0, segments=1),
            # Trigger guard + trigger
            kit.bevel_box("TriggerGuard", (0.0, 0.00, -0.046), (0.014, 0.054, 0.005), m_steel, bevel=0.001, segments=1),
            kit.bevel_box("Trigger", (0.0, -0.005, -0.034), (0.005, 0.008, 0.022), m_steel, rot=(0.35, 0.0, 0.0), bevel=0.001, segments=1),
            # Pistol grip + ribbed walnut handguard + contoured walnut stock + steel buttplate
            kit.extrude_2d_profile("PistolGrip", [(-0.020, 0.0), (0.022, 0.0), (0.006, -0.096), (-0.036, -0.092)], 0.032, m_poly, axis="X", center=(0.0, -0.068, -0.024), bevel=0.004, uv_scale=6.0),
            kit.bevel_box("HandguardLower", (0.0, 0.305, -0.002), (0.046, 0.19, 0.038), m_wood, bevel=0.007, segments=2, uv_scale=4.0),
            kit.bevel_box("HandguardUpper", (0.0, 0.305, 0.028), (0.040, 0.175, 0.026), m_wood, bevel=0.006, segments=2, uv_scale=4.0),
            kit.bevel_box("StockTang", (0.0, -0.105, 0.004), (0.038, 0.045, 0.048), m_steel, bevel=0.003, segments=1),
            kit.extrude_2d_profile("WalnutStock", [(0.0, 0.024), (-0.23, 0.008), (-0.235, -0.096), (0.0, -0.026)], 0.038, m_wood, axis="X", center=(0.0, -0.115, -0.002), bevel=0.006, uv_scale=3.5),
            kit.bevel_box("ButtPlate", (0.0, -0.350, -0.046), (0.042, 0.012, 0.106), m_steel, bevel=0.003, segments=1),
        ]
        bolt = [
            kit.bevel_box("BoltCarrier", (0.019, 0.075, 0.016), (0.012, 0.092, 0.016), m_steel, bevel=0.002, segments=1),
            kit.bevel_box("ChargingHandle", (0.034, 0.038, 0.016), (0.024, 0.012, 0.010), m_steel, rot=(0.0, 0.0, 0.25), bevel=0.002, segments=1),
        ]
        mag = [
            kit.extrude_2d_profile("MagUpper", [(-0.026, 0.0), (0.028, 0.0), (0.040, -0.088), (-0.012, -0.092)], 0.028, m_bakelite, axis="X", center=(0.0, 0.095, -0.022), bevel=0.003, uv_scale=5.0),
            kit.extrude_2d_profile("MagLower", [(-0.012, -0.090), (0.040, -0.086), (0.068, -0.172), (0.018, -0.184)], 0.028, m_bakelite, axis="X", center=(0.0, 0.095, -0.022), bevel=0.003, uv_scale=5.0),
            kit.bevel_box("MagFloor", (0.0, 0.138, -0.200), (0.031, 0.056, 0.010), m_steel, rot=(-0.28, 0.0, 0.0), bevel=0.002, segments=1),
        ]
        return {"receiver": rec, "BoltCarrier": bolt, "MagBody": mag}

    # ------------------------------------------------------------------
    # Weapon 2: AWP Magnum Sniper (Blueprint: awp_deagle_kit_4view)
    # ------------------------------------------------------------------
    def build_awp(tier: str) -> dict[str, list]:
        m_olive = mat_from("AWP_Olive", tier, "awp_olive", rough=0.50, metal=0.08)
        m_steel = mat_from("AWP_Steel", tier, "gunmetal_worn", rough=0.28, metal=0.90)
        m_poly = mat_from("AWP_Poly", "128", "polymer_tactical", rough=0.66, metal=0.04)
        m_lens = make_emissive_mat("AWP_CyanLens", "emit_cyan", (0.12, 0.78, 0.96), emit=1.6)

        rec = [
            kit.bevel_box("ChassisMain", (0.0, 0.09, -0.008), (0.048, 0.44, 0.064), m_olive, bevel=0.006, segments=2, uv_scale=3.5),
            kit.bevel_box("ForendExt", (0.0, 0.34, -0.002), (0.044, 0.14, 0.050), m_olive, bevel=0.005, segments=2),
            # Thumbhole rear chassis + cheek riser + buttpad
            kit.bevel_box("ThumbholeTop", (0.0, -0.20, 0.016), (0.044, 0.19, 0.032), m_olive, bevel=0.005, segments=2),
            kit.bevel_box("ThumbholeBot", (0.0, -0.24, -0.054), (0.042, 0.24, 0.028), m_olive, bevel=0.005, segments=2),
            kit.bevel_box("ThumbholeRear", (0.0, -0.34, -0.020), (0.046, 0.075, 0.102), m_olive, bevel=0.005, segments=2),
            kit.bevel_box("PistolNeck", (0.0, -0.10, -0.052), (0.036, 0.046, 0.084), m_olive, rot=(0.24, 0.0, 0.0), bevel=0.006, segments=2),
            kit.bevel_box("CheekRiser", (0.0, -0.29, 0.042), (0.042, 0.12, 0.020), m_poly, bevel=0.005, segments=2),
            kit.bevel_box("ButtPad", (0.0, -0.385, -0.020), (0.046, 0.024, 0.104), m_poly, bevel=0.004, segments=1),
            # Free-floating heavy fluted barrel + rectangular multi-port brake
            kit.lathe_profile("SniperBarrel", [(0.016, 0.04), (0.014, 0.36), (0.0125, 0.78), (0.016, 0.79), (0.005, 0.795)], m_steel, axis="Y", location=(0.0, 0.0, 0.022), segments=18, uv_scale=6.0),
            kit.bevel_box("MuzzleBrakeBody", (0.0, 0.82, 0.022), (0.034, 0.072, 0.032), m_steel, bevel=0.003, segments=1),
            # Folded front bipod legs under forend
            kit.lathe_profile("BipodLegL", [(0.009, 0.38), (0.007, 0.57), (0.012, 0.59)], m_steel, axis="Y", location=(-0.026, 0.0, -0.038), segments=10),
            kit.lathe_profile("BipodLegR", [(0.009, 0.38), (0.007, 0.57), (0.012, 0.59)], m_steel, axis="Y", location=(0.026, 0.0, -0.038), segments=10),
            # Receiver bridge, rail, rings, flared scope, elevation/windage turrets, cyan front coating
            kit.bevel_box("ActionReceiver", (0.0, 0.04, 0.026), (0.044, 0.19, 0.034), m_steel, bevel=0.005, segments=2),
            kit.picatinny_rail("ScopeRail", -0.04, 0.13, 0.044, m_steel, width=0.021),
            kit.bevel_box("RingFront", (0.0, 0.11, 0.064), (0.034, 0.024, 0.036), m_steel, bevel=0.003, segments=1),
            kit.bevel_box("RingRear", (0.0, -0.01, 0.064), (0.034, 0.024, 0.036), m_steel, bevel=0.003, segments=1),
            kit.lathe_profile(
                "ScopeBody",
                [(0.022, -0.11), (0.022, -0.05), (0.016, -0.03), (0.016, 0.12), (0.027, 0.18), (0.028, 0.25), (0.024, 0.25)],
                m_steel,
                axis="Y",
                location=(0.0, 0.0, 0.084),
                segments=20,
                uv_scale=5.0,
            ),
            kit.lathe_profile("TurretTop", [(0.011, 0.0), (0.011, 0.018)], m_steel, axis="Z", location=(0.0, 0.048, 0.098), segments=12),
            kit.lathe_profile("TurretSide", [(0.010, 0.0), (0.010, 0.016)], m_steel, axis="X", location=(0.014, 0.048, 0.084), segments=12),
            kit.lathe_profile("ScopeFrontLens", [(0.001, 0.244), (0.022, 0.246)], m_lens, axis="Y", location=(0.0, 0.0, 0.084), segments=16),
        ]
        bolt = [
            kit.bevel_box("BoltArm", (0.022, -0.015, 0.028), (0.032, 0.010, 0.010), m_steel, rot=(0.0, 0.55, 0.0), bevel=0.002, segments=1),
            kit.bevel_box("BoltKnob", (0.040, -0.015, 0.012), (0.018, 0.018, 0.018), m_steel, bevel=0.005, segments=2),
        ]
        mag = [
            kit.bevel_box("MagBody", (0.0, 0.09, -0.062), (0.032, 0.082, 0.064), m_steel, bevel=0.003, segments=1),
            kit.bevel_box("MagFloor", (0.0, 0.09, -0.095), (0.036, 0.088, 0.010), m_poly, bevel=0.002, segments=1),
        ]
        return {"receiver": rec, "BoltArm": bolt, "MagBody": mag}

    # ------------------------------------------------------------------
    # Weapon 3: Desert Eagle .50 AE (Blueprint: awp_deagle_kit_4view)
    # ------------------------------------------------------------------
    def build_deagle(tier: str) -> dict[str, list]:
        m_chrome = mat_from("Deagle_Chrome", tier, "chrome_brushed", rough=0.20, metal=0.96)
        m_grip = mat_from("Deagle_Grip", "128", "polymer_tactical", rough=0.68, metal=0.04)
        m_tritium = make_emissive_mat("Deagle_Tritium", "emit_tritium", (0.18, 0.96, 0.45), emit=2.6)

        rec = [
            kit.bevel_box("FrameLower", (0.0, 0.055, -0.012), (0.034, 0.21, 0.024), m_chrome, bevel=0.003, segments=2, uv_scale=5.0),
            kit.bevel_box("TriggerGuard", (0.0, 0.048, -0.036), (0.014, 0.048, 0.026), m_chrome, bevel=0.002, segments=1),
            kit.bevel_box("Trigger", (0.0, 0.042, -0.032), (0.005, 0.008, 0.018), m_grip, rot=(0.25, 0.0, 0.0)),
            kit.bevel_box("Beavertail", (0.0, -0.055, -0.002), (0.026, 0.032, 0.012), m_chrome, bevel=0.003, segments=1),
            kit.extrude_2d_profile("PistolGrip", [(-0.024, 0.0), (0.024, 0.0), (0.002, -0.105), (-0.042, -0.098)], 0.034, m_grip, axis="X", center=(0.0, -0.028, -0.022), bevel=0.005, uv_scale=6.0),
            kit.bevel_box("BoreHole", (0.0, 0.228, 0.022), (0.016, 0.010, 0.016), m_grip, bevel=0.004, segments=1),
        ]
        bolt = [
            # Iconic triangular heavy Desert Eagle barrel + reciprocating rear slide + Weaver cuts + tritium sights
            kit.bevel_box("BarrelShroud", (0.0, 0.145, 0.020), (0.032, 0.16, 0.042), m_chrome, bevel=0.005, segments=2, uv_scale=5.0),
            kit.bevel_box("SlideRear", (0.0, 0.00, 0.022), (0.036, 0.145, 0.040), m_chrome, bevel=0.004, segments=2, uv_scale=5.0),
            kit.picatinny_rail("WeaverTop", 0.068, 0.215, 0.039, m_chrome, width=0.018),
            kit.bevel_box("FrontSightBlade", (0.0, 0.215, 0.047), (0.005, 0.014, 0.012), m_chrome, bevel=0.001, segments=1),
            kit.bevel_box("FrontTritium", (0.0, 0.210, 0.049), (0.004, 0.004, 0.004), m_tritium, bevel=0.0),
            kit.bevel_box("RearSightL", (-0.008, -0.056, 0.046), (0.005, 0.012, 0.010), m_chrome),
            kit.bevel_box("RearSightR", (0.008, -0.056, 0.046), (0.005, 0.012, 0.010), m_chrome),
            kit.bevel_box("RearDotL", (-0.008, -0.061, 0.047), (0.003, 0.003, 0.003), m_tritium),
            kit.bevel_box("RearDotR", (0.008, -0.061, 0.047), (0.003, 0.003, 0.003), m_tritium),
        ]
        mag = [
            kit.bevel_box("MagFloor", (0.0, -0.044, -0.125), (0.032, 0.044, 0.012), m_chrome, rot=(0.24, 0.0, 0.0), bevel=0.002, segments=1),
        ]
        return {"receiver": rec, "SlideRear": bolt, "MagFloor": mag}

    # ------------------------------------------------------------------
    # Weapon 4: M9 Tactical Combat Knife (Blueprint: awp_deagle_kit_4view)
    # ------------------------------------------------------------------
    def build_knife(_tier: str) -> dict[str, list]:
        m_blade = mat_from("Knife_Steel", "256", "chrome_brushed", rough=0.22, metal=0.95)
        m_handle = mat_from("Knife_Grip", "256", "olive_drab_metal", rough=0.60, metal=0.10)
        m_guard = mat_from("Knife_Guard", "256", "gunmetal_worn", rough=0.38, metal=0.88)

        rec = [
            # Clip-point tactical blade with dorsal sawtooth spine
            kit.extrude_2d_profile(
                "Blade",
                [(0.04, 0.016), (0.21, 0.014), (0.265, 0.002), (0.20, -0.018), (0.04, -0.018)],
                0.005,
                m_blade,
                axis="X",
                center=(0.0, 0.0, 0.0),
                bevel=0.0012,
                uv_scale=6.0,
            ),
            kit.bevel_box("Crossguard", (0.0, 0.036, 0.004), (0.022, 0.010, 0.066), m_guard, bevel=0.002, segments=1),
            kit.lathe_profile(
                "Handle",
                [
                    (0.017, -0.095), (0.019, -0.090), (0.015, -0.082),
                    (0.017, -0.065), (0.014, -0.055), (0.017, -0.035),
                    (0.014, -0.025), (0.017, -0.005), (0.017, 0.032),
                ],
                m_handle,
                axis="Y",
                segments=16,
                uv_scale=6.0,
            ),
            kit.lathe_profile("Pommel", [(0.002, -0.106), (0.019, -0.102), (0.019, -0.094)], m_guard, axis="Y", segments=16),
        ]
        return {"receiver": rec}

    # ------------------------------------------------------------------
    # Weapon 5: M67 Frag Grenade (Blueprint: awp_deagle_kit_4view)
    # ------------------------------------------------------------------
    def build_grenade(_tier: str) -> dict[str, list]:
        m_body = mat_from("Grenade_Olive", "256", "olive_drab_metal", rough=0.52, metal=0.22)
        m_fuse = mat_from("Grenade_Steel", "256", "gunmetal_worn", rough=0.34, metal=0.88)
        m_ring = make_emissive_mat("Grenade_FuseMark", "emit_gold", (0.94, 0.72, 0.16), emit=0.9)

        rec = [
            kit.lathe_profile(
                "GrenadeBody",
                [
                    (0.001, -0.044), (0.022, -0.038), (0.036, -0.020),
                    (0.040, -0.003), (0.0425, 0.0), (0.040, 0.003),
                    (0.038, 0.019), (0.025, 0.036),
                    (0.014, 0.044), (0.014, 0.056), (0.002, 0.058),
                ],
                m_body,
                axis="Z",
                segments=26,
                uv_scale=6.0,
            ),
            kit.bevel_box("FuseHead", (0.0, 0.0, 0.062), (0.024, 0.032, 0.018), m_fuse, bevel=0.002, segments=1),
            kit.bevel_box("SafetyMark", (0.0, 0.015, 0.062), (0.016, 0.004, 0.008), m_ring),
            kit.bevel_box("SpoonTop", (0.0, -0.019, 0.068), (0.013, 0.028, 0.004), m_body, bevel=0.001, segments=1),
            kit.bevel_box("SpoonLever", (0.0, -0.041, 0.026), (0.012, 0.004, 0.066), m_body, rot=(-0.18, 0.0, 0.0), bevel=0.001, segments=1),
            kit.tube_curve(
                "PullRing",
                [(0.014, 0.012, 0.064), (0.028, 0.018, 0.056), (0.030, 0.010, 0.040), (0.022, -0.002, 0.042), (0.014, 0.012, 0.064)],
                radius=0.0022,
                mat=m_fuse,
                resolution=8,
                bevel_res=4,
            ),
        ]
        return {"receiver": rec}

    export_static_and_vm(
        "rifle",
        build_ak47,
        vm_tier="512",
        static_tier="256",
        hand_l_pos=(-0.035, 0.245, -0.028),
        hand_r_pos=(0.020, -0.085, -0.060),
        left_present=True,
        left_grip_pinch=True,
        right_pistol_grip=True,
    )
    export_static_and_vm(
        "awp",
        build_awp,
        vm_tier="512",
        static_tier="256",
        hand_l_pos=(-0.032, 0.235, -0.032),
        hand_r_pos=(0.018, -0.105, -0.058),
        left_present=True,
        left_grip_pinch=True,
        right_pistol_grip=True,
        bolt_names=("BoltArm", "BoltKnob"),
    )
    export_static_and_vm(
        "deagle",
        build_deagle,
        vm_tier="512",
        static_tier="256",
        hand_l_pos=(-0.032, -0.035, -0.065),
        hand_r_pos=(0.022, -0.045, -0.058),
        left_present=True,
        left_grip_pinch=True,
        right_pistol_grip=True,
    )
    export_static_and_vm(
        "knife",
        build_knife,
        vm_tier="256",
        static_tier="256",
        hand_l_pos=(-0.130, -0.075, -0.085),
        hand_r_pos=(0.020, -0.055, -0.015),
        left_present=True,
        left_grip_pinch=False,
        right_pistol_grip=True,
        arm_reach=0.68,
        bolt_names=(),
        mag_names=(),
    )
    export_static_and_vm(
        "grenade",
        build_grenade,
        vm_tier="256",
        static_tier="256",
        hand_l_pos=(-0.105, -0.055, -0.068),
        hand_r_pos=(0.022, -0.018, -0.018),
        left_present=True,
        left_grip_pinch=False,
        right_pistol_grip=False,
        arm_reach=0.64,
        bolt_names=(),
        mag_names=(),
    )
    print("PLAN-079: exported all 10 AAA FPS weapon GLBs into", out_dir)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if ("--blender" in sys.argv and "--" in sys.argv) else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Build AAA FPS firearms + CT gloved arms GLBs")
    parser.add_argument("--blender", action="store_true", help="Internal Blender 5.3 execution mode")
    parser.add_argument("--blender-bin", type=Path, default=DEFAULT_BLENDER)
    parser.add_argument("--tex-dir", type=Path, default=DEFAULT_TEX_DIR)
    parser.add_argument("--out-dir", type=Path, default=ASSETS_DIR)
    args = parser.parse_args(argv)

    if args.blender:
        _blender_main(args.tex_dir, args.out_dir)
        return 0

    prepare_textures(args.tex_dir)
    cmd = [
        str(args.blender_bin),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(Path(__file__).resolve()),
        "--",
        "--blender",
        "--tex-dir",
        str(args.tex_dir),
        "--out-dir",
        str(args.out_dir),
    ]
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
