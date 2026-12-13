#!/usr/bin/env python3
"""AAA Rigged & Animated CT SWAT, Desert Terrorist & Heavy Boss Builder (PLAN-080).

Two-phase execution:
  System Python (`python tools/build_fps_characters.py`):
    1. Generates 512px/128px/64px COD/CS2-grade PBR texture sets (`ct_navy_bdu`,
       `kevlar_weave`, `desert_camo_cloth`, `crimson_shemagh`, `juggernaut_armor`,
       `olive_drab_metal`, `tactical_leather`, `gunmetal_worn`, `visor_cyan`,
       `visor_crimson`) into `artifacts/plan_080_tex/`.
    2. Invokes headless Blender 5.3 (`--blender`) to sculpt, weight, rig (19-bone
       humanoid armature), animate (`Idle`, `Patrol`, `Crouch`, `Fire`, `Death`),
       and export into `showcases/ai-3d-games/arena_fps_bot/assets/`:
         - `ct-police.glb`       (faces +Y / glTF -Z for 3P OTS player view)
         - `terrorist.glb`       (faces -Y / glTF +Z toward player spawn)
         - `terrorist-heavy.glb` (faces -Y / glTF +Z toward player spawn, ~2.08m)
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
DEFAULT_TEX_DIR = Path(r"D:\autostack\age-examples\artifacts\plan_080_tex")


# ---------------------------------------------------------------------------
# Phase 1: System-Python PBR texture preparation
# ---------------------------------------------------------------------------

def _save_triplet(out_dir: Path, name: str, alb_u8, nrm_u8, orm_u8) -> None:
    from PIL import Image  # noqa: PLC0415

    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(alb_u8, mode="RGBA").save(out_dir / f"{name}_albedo.png", optimize=True)
    Image.fromarray(nrm_u8, mode="RGB").save(out_dir / f"{name}_normal.png", optimize=True)
    Image.fromarray(orm_u8, mode="RGB").save(out_dir / f"{name}_orm.png", optimize=True)


def _generate_custom_char_pbr(out_dir: Path, name: str, size: int, seed: int) -> None:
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

    if name == "ct_navy_bdu":
        gu = np.clip((0.055 - np.minimum(np.mod(u * 20.0, 1.0), 1.0 - np.mod(u * 20.0, 1.0))) / 0.055, 0.0, 1.0)
        gv = np.clip((0.055 - np.minimum(np.mod(v * 20.0, 1.0), 1.0 - np.mod(v * 20.0, 1.0))) / 0.055, 0.0, 1.0)
        rip = np.maximum(gu, gv)
        twill = 0.5 + 0.5 * np.sin((u * 80.0 + v * 80.0) * math.pi)
        albedo = painter._mix_rgb((0.075, 0.115, 0.195), (0.14, 0.20, 0.32), 0.45 * rip + 0.35 * twill + 0.20 * n_macro)
        height = 0.42 * rip + 0.38 * twill + 0.20 * n_fine
        ao = np.clip(0.80 + 0.20 * twill - 0.10 * rip, 0.52, 1.0)
        roughness = np.clip(0.78 - 0.12 * rip + 0.08 * n_med, 0.56, 0.92)
        metallic = np.full((size, size), 0.02, dtype=np.float32)
        nrm_strength = 2.4
    elif name == "crimson_shemagh":
        # Classic Middle-Eastern houndstooth/checkered keffiyeh weave in crimson + bone-sand
        cu = np.abs(np.sin(u * math.pi * 16.0))
        cv = np.abs(np.sin(v * math.pi * 16.0))
        diag = 0.5 + 0.5 * np.sin((u * 48.0 + v * 48.0) * math.pi)
        pattern = np.clip(0.55 * (cu * cv) + 0.45 * diag, 0.0, 1.0)
        albedo = painter._mix_rgb((0.46, 0.07, 0.08), (0.82, 0.72, 0.62), pattern * 0.75 + n_med * 0.25)
        height = 0.60 * diag + 0.25 * pattern + 0.15 * n_fine
        ao = np.clip(0.76 + 0.24 * pattern - 0.08 * (1.0 - n_macro), 0.48, 1.0)
        roughness = np.clip(0.86 - 0.10 * diag + 0.06 * n_fine, 0.68, 0.96)
        metallic = np.zeros((size, size), dtype=np.float32)
        nrm_strength = 2.5
    else:  # juggernaut_armor: olive-gunmetal EOD ballistic plate with chipped edge metal + stencil
        chip = np.clip((n_med - 0.66) * 3.6, 0.0, 1.0)
        olive = painter._mix_rgb((0.18, 0.22, 0.15), (0.28, 0.33, 0.22), 0.6 * n_macro + 0.4 * n_med)
        steel = painter._mix_rgb((0.42, 0.45, 0.48), (0.58, 0.60, 0.64), n_fine)
        albedo = olive * (1.0 - chip[..., None]) + steel * chip[..., None]
        height = 0.62 * (1.0 - chip) + 0.23 * n_med + 0.15 * n_fine
        ao = np.clip(0.84 - 0.22 * chip - 0.10 * (1.0 - n_macro), 0.46, 1.0)
        roughness = np.clip(0.52 - 0.24 * chip + 0.08 * n_fine, 0.22, 0.78)
        metallic = np.clip(0.24 + 0.68 * chip, 0.12, 0.92)
        nrm_strength = 2.4

    alb_u8 = np.concatenate(
        [np.clip(albedo * 255.0, 0.0, 255.0).astype(np.uint8), np.clip(alpha * 255.0, 0.0, 255.0)[..., None].astype(np.uint8)],
        axis=-1,
    )
    nrm_u8 = painter._height_to_normal(height, strength=nrm_strength)
    orm_u8 = np.stack(
        [np.clip(ao * 255.0, 0.0, 255.0), np.clip(roughness * 255.0, 0.0, 255.0), np.clip(metallic * 255.0, 0.0, 255.0)],
        axis=-1,
    ).astype(np.uint8)
    _save_triplet(out_dir, name, alb_u8, nrm_u8, orm_u8)


def prepare_textures(tex_root: Path) -> None:
    import numpy as np  # noqa: PLC0415

    sys.path.insert(0, str(PIPELINE_DIR))
    import age_pbr_painter as painter  # noqa: E402, PLC0415

    dir_512 = tex_root / "512"
    dir_128 = tex_root / "128"
    dir_64 = tex_root / "64"

    # Hero 512px triplets (2 per character -> ~6.0 MiB)
    _generate_custom_char_pbr(dir_512, "ct_navy_bdu", 512, 401)
    _generate_custom_char_pbr(dir_512, "crimson_shemagh", 512, 402)
    _generate_custom_char_pbr(dir_512, "juggernaut_armor", 512, 403)
    painter.generate_pbr_triplet("kevlar_weave", dir_512, name="kevlar_weave", size=512, seed=404)
    painter.generate_pbr_triplet("desert_camo_cloth", dir_512, name="desert_camo_cloth", size=512, seed=405)
    painter.generate_pbr_triplet("olive_drab_metal", dir_512, name="olive_drab_metal", size=512, seed=406)

    # Compact 128px triplets for boots, gloves, metal accessories & chest rigs (~0.19 MiB each)
    for preset, seed in (
        ("kevlar_weave", 501),
        ("tactical_leather", 502),
        ("gunmetal_worn", 503),
    ):
        painter.generate_pbr_triplet(preset, dir_128, name=preset, size=128, seed=seed)

    # Minimal 64px solid PBR maps for glowing visors/goggles (~0.047 MiB each)
    for ename, rgb in (
        ("visor_cyan", (36, 212, 248)),
        ("visor_crimson", (245, 72, 24)),
    ):
        alb = np.tile(np.array([rgb[0], rgb[1], rgb[2], 255], dtype=np.uint8), (64, 64, 1))
        nrm = np.tile(np.array([128, 128, 255], dtype=np.uint8), (64, 64, 1))
        orm = np.tile(np.array([255, 42, 40], dtype=np.uint8), (64, 64, 1))
        _save_triplet(dir_64, ename, alb, nrm, orm)


# ---------------------------------------------------------------------------
# Phase 2: Blender 5.3 Sculpted Anatomical Character + 19-Bone Rig Exporter
# ---------------------------------------------------------------------------

def _blender_main(tex_root: Path, out_dir: Path) -> None:
    import bmesh  # noqa: PLC0415
    import bpy  # noqa: PLC0415
    from mathutils import Euler, Vector  # noqa: PLC0415

    sys.path.insert(0, str(PIPELINE_DIR))
    import age_rig_anim_kit as kit  # noqa: E402, PLC0415

    def tex(tier: str, name: str) -> dict[str, Path]:
        base = tex_root / tier
        return {
            "albedo": base / f"{name}_albedo.png",
            "normal": base / f"{name}_normal.png",
            "orm": base / f"{name}_orm.png",
        }

    def mat_from(name: str, tier: str, tex_name: str, rough: float = 0.65, metal: float = 0.0, emissive=None, emit_s: float = 2.4):
        t = tex(tier, tex_name)
        return kit.make_pbr_material(
            name,
            albedo_path=t["albedo"],
            normal_path=t["normal"],
            orm_path=t["orm"],
            roughness=rough,
            metallic=metal,
            emissive=emissive or (0.0, 0.0, 0.0),
            emissive_strength=emit_s if emissive else 0.0,
        )

    def bake_and_tag(obj, bone_a: str, bone_b: str | None = None, blend_z: tuple[float, float] | None = None):
        """Bake world transforms into mesh data and assign clean per-part vertex weights."""
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        obj.select_set(False)

        vga = obj.vertex_groups.get(bone_a) or obj.vertex_groups.new(name=bone_a)
        if bone_b is None or blend_z is None:
            vga.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
            return obj

        vgb = obj.vertex_groups.get(bone_b) or obj.vertex_groups.new(name=bone_b)
        z0, z1 = blend_z
        span = max(abs(z1 - z0), 1e-4)
        for v in obj.data.vertices:
            t = max(0.0, min(1.0, (v.co.z - z0) / span))
            if t <= 0.01:
                vga.add([v.index], 1.0, "REPLACE")
            elif t >= 0.99:
                vgb.add([v.index], 1.0, "REPLACE")
            else:
                vga.add([v.index], 1.0 - t, "REPLACE")
                vgb.add([v.index], t, "REPLACE")
        return obj

    def tapered_limb(name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, mat, scale_xy=(1.0, 1.0), segs: int = 12):
        """Create an organic tapered elliptical limb segment cleanly oriented between p0 and p1."""
        v0, v1 = Vector(p0), Vector(p1)
        vec = v1 - v0
        length = vec.length
        r_mid = (r0 + r1) * 0.54
        obj = kit.lathe_profile(
            name,
            [(0.001, 0.0), (r0, 0.004), (r_mid, length * 0.5), (r1, length - 0.004), (0.001, length)],
            mat,
            axis="Z",
            segments=segs,
            uv_scale=3.0,
        )
        # Apply slight anatomical oval cross-section before rotating into limb vector
        for v in obj.data.vertices:
            v.co.x *= scale_xy[0]
            v.co.y *= scale_xy[1]
        rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = rot_q
        obj.location = v0
        return obj

    def build_character(
        out_path: Path,
        variant: str,  # "ct", "terrorist", "heavy"
    ) -> None:
        bpy.ops.wm.read_factory_settings(use_empty=True)

        # Facing sign: CT faces +Y (glTF -Z) for 3P OTS view; Terrorists face -Y (glTF +Z) toward player.
        f = 1.0 if variant == "ct" else -1.0
        s = 1.18 if variant == "heavy" else 1.0
        arm_name = f"Armature_{variant}"

        if variant == "ct":
            m_bdu = mat_from("CT_BDU", "512", "ct_navy_bdu", rough=0.76, metal=0.02)
            m_armor = mat_from("CT_Kevlar", "512", "kevlar_weave", rough=0.58, metal=0.06)
            m_leather = mat_from("CT_Leather", "128", "tactical_leather", rough=0.56, metal=0.04)
            m_steel = mat_from("CT_Steel", "128", "gunmetal_worn", rough=0.34, metal=0.88)
            m_visor = mat_from("CT_Visor", "64", "visor_cyan", rough=0.14, metal=0.22, emissive=(0.14, 0.86, 0.98), emit_s=2.4)
            m_accent = m_armor
        elif variant == "terrorist":
            m_bdu = mat_from("T_Camo", "512", "desert_camo_cloth", rough=0.82, metal=0.0)
            m_armor = mat_from("T_Gear", "128", "kevlar_weave", rough=0.64, metal=0.05)
            m_leather = mat_from("T_Boots", "128", "tactical_leather", rough=0.62, metal=0.03)
            m_steel = mat_from("T_Steel", "128", "gunmetal_worn", rough=0.34, metal=0.88)
            m_accent = mat_from("T_Shemagh", "512", "crimson_shemagh", rough=0.84, metal=0.0)
            m_visor = m_steel
        else:  # heavy
            m_bdu = mat_from("H_Under", "512", "olive_drab_metal", rough=0.72, metal=0.14)
            m_armor = mat_from("H_Armor", "512", "juggernaut_armor", rough=0.46, metal=0.36)
            m_leather = mat_from("H_Leather", "128", "tactical_leather", rough=0.60, metal=0.04)
            m_steel = mat_from("H_Steel", "128", "gunmetal_worn", rough=0.32, metal=0.88)
            m_visor = mat_from("H_Visor", "64", "visor_crimson", rough=0.18, metal=0.25, emissive=(0.98, 0.28, 0.08), emit_s=2.8)
            m_accent = m_armor

        parts: list = []

        def add(obj, ba: str, bb: str | None = None, bz=None):
            parts.append(bake_and_tag(obj, ba, bb, bz))

        # --- Anatomical Joint Anchors (feet at Z=0, realistic standing proportions) ---
        hip_z = 0.93 * s
        knee_z = 0.50 * s
        ankle_z = 0.11 * s
        waist_z = 1.04 * s
        chest_z = 1.24 * s
        sh_z = 1.43 * s
        neck_z = 1.50 * s
        head_z = 1.62 * s

        # 1) Legs, Boots, Knee Pads, Drop-leg Holster, Heavy Greaves
        for side, sx in (("l", -1.0), ("r", 1.0)):
            hip_x = 0.105 * sx * s
            # Thigh (bloused cargo profile)
            add(
                tapered_limb(f"thigh_{side}", (hip_x, 0.0, hip_z + 0.03 * s), (hip_x, f * 0.01 * s, knee_z - 0.02 * s), 0.095 * s, 0.072 * s, m_bdu, scale_xy=(1.0, 1.1)),
                f"thigh_{side}",
                "hips",
                (hip_z - 0.04 * s, hip_z + 0.04 * s),
            )
            # Shin / calf
            add(
                tapered_limb(f"shin_{side}", (hip_x, f * 0.01 * s, knee_z + 0.02 * s), (hip_x, -f * 0.008 * s, ankle_z + 0.06 * s), 0.070 * s, 0.056 * s, m_bdu, scale_xy=(0.95, 1.08)),
                f"shin_{side}",
                f"thigh_{side}",
                (knee_z - 0.03 * s, knee_z + 0.03 * s),
            )
            # Hard-shell knee pad
            add(
                kit.bevel_box(f"knee_{side}", (hip_x, f * 0.074 * s, knee_z), (0.092 * s, 0.044 * s, 0.115 * s), m_armor, bevel=0.014 * s, segments=2, uv_scale=4.0),
                f"shin_{side}",
            )
            # Lugged combat boot (upper + toe + sole heel)
            add(
                kit.bevel_box(f"boot_cuff_{side}", (hip_x, -f * 0.004 * s, ankle_z + 0.045 * s), (0.105 * s, 0.115 * s, 0.135 * s), m_leather, bevel=0.015 * s, segments=2, uv_scale=4.0),
                f"shin_{side}",
            )
            add(
                kit.bevel_box(f"boot_foot_{side}", (hip_x, f * 0.055 * s, 0.048 * s), (0.108 * s, 0.255 * s, 0.096 * s), m_leather, bevel=0.018 * s, segments=2, uv_scale=4.0),
                f"foot_{side}",
            )
            if variant == "heavy":
                # Heavy armored shin greave + thigh plate + armored boot spat
                add(
                    kit.bevel_box(f"greave_{side}", (hip_x, f * 0.062 * s, 0.30 * s), (0.118 * s, 0.068 * s, 0.31 * s), m_armor, bevel=0.015 * s, segments=2, uv_scale=3.0),
                    f"shin_{side}",
                )
                add(
                    kit.bevel_box(f"thigh_plate_{side}", (hip_x + 0.04 * sx * s, 0.0, 0.72 * s), (0.095 * s, 0.165 * s, 0.21 * s), m_armor, bevel=0.012 * s, segments=2, uv_scale=3.5),
                    f"thigh_{side}",
                )
            elif side == "r":
                # Drop-leg tactical pistol holster on right thigh (as seen in both concept sheets!)
                add(
                    kit.bevel_box("holster", (hip_x + 0.088 * s, 0.0, 0.73 * s), (0.055 * s, 0.096 * s, 0.165 * s), m_leather, bevel=0.010 * s, segments=1, uv_scale=4.0),
                    "thigh_r",
                )

        # 2) Pelvis, Tactical Utility Belt & Pouches
        add(
            kit.lathe_profile(
                "pelvis",
                [(0.01, hip_z - 0.08 * s), (0.165 * s, hip_z - 0.03 * s), (0.175 * s, waist_z + 0.02 * s), (0.01, waist_z + 0.04 * s)],
                m_bdu,
                axis="Z",
                segments=14,
                uv_scale=2.5,
            ),
            "hips",
            "spine",
            (waist_z - 0.04 * s, waist_z + 0.04 * s),
        )
        # Scale pelvis slightly wider X than Y for realistic hips
        for v in parts[-1].data.vertices:
            v.co.y *= 0.74
        add(kit.bevel_box("belt", (0.0, 0.0, waist_z), (0.36 * s, 0.27 * s, 0.065 * s), m_leather, bevel=0.012 * s, segments=2, uv_scale=4.0), "hips")
        add(kit.bevel_box("belt_buckle", (0.0, f * 0.140 * s, waist_z), (0.075 * s, 0.022 * s, 0.055 * s), m_steel, bevel=0.005 * s, segments=1), "hips")
        if variant == "heavy":
            add(kit.bevel_box("groin_armor", (0.0, f * 0.138 * s, hip_z - 0.04 * s), (0.21 * s, 0.048 * s, 0.18 * s), m_armor, bevel=0.012 * s, segments=2, uv_scale=3.5), "hips")

        # 3) Anatomical Torso, MOLLE Plate Carrier, Mag Pouches, Assault Pack & Radio
        torso_obj = kit.lathe_profile(
            "torso",
            [
                (0.01, waist_z - 0.02 * s),
                (0.162 * s, waist_z + 0.03 * s),
                (0.186 * s, chest_z),
                (0.205 * s, sh_z - 0.03 * s),
                (0.135 * s, neck_z),
                (0.01, neck_z + 0.01 * s),
            ],
            m_bdu,
            axis="Z",
            segments=16,
            uv_scale=2.2,
        )
        for v in torso_obj.data.vertices:
            v.co.y *= 0.68
        add(torso_obj, "spine", "chest", (chest_z - 0.08 * s, chest_z + 0.08 * s))

        # Sculpted Plate Carrier / Chest Rig
        carrier_w = 0.35 * s if variant == "heavy" else 0.31 * s
        carrier_d = 0.29 * s if variant == "heavy" else 0.25 * s
        add(kit.bevel_box("plate_carrier", (0.0, f * 0.01 * s, chest_z + 0.03 * s), (carrier_w, carrier_d, 0.36 * s), m_armor, bevel=0.022 * s, segments=2, uv_scale=2.8), "chest")
        # 3 vertical triple rifle mag pouches across front belly
        for mi in (-1, 0, 1):
            add(
                kit.bevel_box(f"mag_pouch_{mi}", (mi * 0.085 * s, f * (carrier_d * 0.54), chest_z - 0.06 * s), (0.072 * s, 0.056 * s, 0.145 * s), m_armor, bevel=0.008 * s, segments=1, uv_scale=4.0),
                "chest",
            )
        # Shoulder straps & comms/radio on left shoulder
        for sx in (-1.0, 1.0):
            add(kit.bevel_box(f"strap_{sx}", (0.105 * sx * s, 0.0, sh_z + 0.012 * s), (0.062 * s, 0.18 * s, 0.045 * s), m_armor, bevel=0.008 * s, segments=1), "chest")
        add(kit.bevel_box("chest_radio", (-0.115 * s, f * (carrier_d * 0.50), chest_z + 0.08 * s), (0.052 * s, 0.042 * s, 0.105 * s), m_steel, bevel=0.006 * s, segments=1), "chest")

        # Assault / EOD Backpack + Radio Whip Antenna (prominently visible in 3P OTS view!)
        pack_d = 0.17 * s if variant == "heavy" else 0.125 * s
        add(kit.bevel_box("backpack", (0.0, -f * (carrier_d * 0.52 + pack_d * 0.42), chest_z + 0.02 * s), (0.26 * s, pack_d, 0.34 * s), m_armor, bevel=0.020 * s, segments=2, uv_scale=3.0), "chest")
        add(kit.bevel_box("pack_pocket", (0.0, -f * (carrier_d * 0.52 + pack_d * 0.88), chest_z - 0.05 * s), (0.20 * s, 0.045 * s, 0.16 * s), m_leather, bevel=0.010 * s, segments=1, uv_scale=4.0), "chest")
        add(
            tapered_limb("radio_ant", (-0.11 * s, -f * (carrier_d * 0.55 + pack_d * 0.3), chest_z + 0.18 * s), (-0.125 * s, -f * (carrier_d * 0.62 + pack_d * 0.3), chest_z + 0.48 * s), 0.008 * s, 0.004 * s, m_steel, segs=8),
            "chest",
        )

        # Variant-specific Torso Gear
        if variant == "terrorist":
            # Crimson keffiyeh scarf draped around neck + slung carbine silhouette across chest
            add(kit.bevel_box("shemagh_neck", (0.0, f * 0.02 * s, neck_z - 0.02 * s), (0.21 * s, 0.21 * s, 0.11 * s), m_accent, bevel=0.028 * s, segments=2, uv_scale=5.0), "chest")
            add(kit.bevel_box("slung_ak_body", (0.02 * s, f * (carrier_d * 0.65), chest_z + 0.02 * s), (0.48 * s, 0.055 * s, 0.075 * s), m_steel, rot=(0.0, 0.58, 0.0), bevel=0.006 * s, segments=1, uv_scale=4.0), "chest")
            add(kit.bevel_box("slung_ak_mag", (0.05 * s, f * (carrier_d * 0.67), chest_z - 0.08 * s), (0.045 * s, 0.045 * s, 0.12 * s), m_accent, rot=(0.0, 0.22, 0.0), bevel=0.005 * s, segments=1), "chest")
        elif variant == "heavy":
            # Heavy EOD ballistic blast collar wrapping neck
            add(
                kit.lathe_profile("eod_collar", [(0.135 * s, sh_z - 0.02 * s), (0.165 * s, sh_z + 0.02 * s), (0.145 * s, neck_z + 0.06 * s), (0.11 * s, neck_z + 0.065 * s)], m_armor, axis="Z", segments=16, uv_scale=3.5),
                "chest",
            )

        # 4) Sculpted Arms, Elbow Pads, Heavy Pauldrons & Gloved Hands (natural weapon-ready stance)
        for side, sx in (("l", -1.0), ("r", 1.0)):
            sh_p = (0.22 * sx * s, 0.0, sh_z - 0.02 * s)
            elb_p = (0.27 * sx * s, f * 0.06 * s, 1.15 * s)
            hand_p = (0.16 * sx * s, f * 0.26 * s, 1.12 * s)

            add(tapered_limb(f"upper_arm_{side}", sh_p, elb_p, 0.068 * s, 0.056 * s, m_bdu), f"upper_arm_{side}", "chest", (sh_z - 0.05 * s, sh_z + 0.05 * s))
            add(tapered_limb(f"forearm_{side}", elb_p, hand_p, 0.055 * s, 0.045 * s, m_bdu), f"forearm_{side}", f"upper_arm_{side}", (1.13 * s, 1.21 * s))
            # Hard-shell elbow pad
            add(kit.bevel_box(f"elbow_pad_{side}", (0.285 * sx * s, f * 0.03 * s, 1.15 * s), (0.075 * s, 0.082 * s, 0.095 * s), m_armor, bevel=0.015 * s, segments=2), f"upper_arm_{side}")
            # Armored leather glove
            add(kit.bevel_box(f"glove_{side}", (hand_p[0], hand_p[1] + f * 0.04 * s, hand_p[2]), (0.068 * s, 0.095 * s, 0.058 * s), m_leather, bevel=0.012 * s, segments=2, uv_scale=4.0), f"hand_{side}")

            if variant == "heavy":
                # Multi-tiered beveled shoulder pauldrons + forearm bracer plates
                add(kit.bevel_box(f"pauldron_{side}", (0.255 * sx * s, 0.0, sh_z - 0.04 * s), (0.115 * s, 0.19 * s, 0.16 * s), m_armor, rot=(0.0, -0.22 * sx, 0.0), bevel=0.016 * s, segments=2, uv_scale=2.5), f"upper_arm_{side}")
                add(kit.bevel_box(f"bracer_{side}", ((elb_p[0] + hand_p[0]) * 0.5 + 0.02 * sx * s, (elb_p[1] + hand_p[1]) * 0.5, (elb_p[2] + hand_p[2]) * 0.5), (0.095 * s, 0.14 * s, 0.095 * s), m_armor, rot=(0.0, 0.0, -0.45 * sx), bevel=0.010 * s, segments=2, uv_scale=3.0), f"forearm_{side}")

        # 5) Head, Balaclava, Ballistic Helmet, Comms / Shemagh / EOD Blast Visor
        add(tapered_limb("neck", (0.0, 0.0, neck_z - 0.03 * s), (0.0, 0.0, head_z - 0.02 * s), 0.068 * s, 0.060 * s, m_leather, segs=12), "neck")
        # Balaclava head volume
        head_obj = kit.lathe_profile(
            "head_balaclava",
            [(0.001, head_z - 0.09 * s), (0.088 * s, head_z - 0.05 * s), (0.106 * s, head_z + 0.01 * s), (0.096 * s, head_z + 0.09 * s), (0.001, head_z + 0.125 * s)],
            m_leather,
            axis="Z",
            segments=16,
            uv_scale=3.5,
        )
        for v in head_obj.data.vertices:
            v.co.y *= 1.12
        add(head_obj, "head")

        if variant == "ct":
            # Contoured FAST ballistic helmet dome + ARC side rails + NVG front mount + Peltor headset + cyan goggles
            helm = kit.lathe_profile(
                "fast_helmet",
                [(0.120 * s, head_z + 0.015 * s), (0.128 * s, head_z + 0.055 * s), (0.110 * s, head_z + 0.105 * s), (0.055 * s, head_z + 0.135 * s), (0.001, head_z + 0.142 * s)],
                m_armor,
                axis="Z",
                segments=18,
                uv_scale=3.0,
            )
            for v in helm.data.vertices:
                v.co.y *= 1.14
            add(helm, "head")
            add(kit.bevel_box("nvg_shroud", (0.0, f * 0.132 * s, head_z + 0.070 * s), (0.048 * s, 0.025 * s, 0.054 * s), m_steel, bevel=0.004 * s, segments=1), "head")
            for sx in (-1.0, 1.0):
                add(kit.bevel_box(f"peltor_cup_{sx}", (0.118 * sx * s, 0.0, head_z - 0.005 * s), (0.036 * s, 0.078 * s, 0.086 * s), m_steel, bevel=0.010 * s, segments=1), "head")
            add(kit.bevel_box("goggles_frame", (0.0, f * 0.112 * s, head_z + 0.012 * s), (0.155 * s, 0.042 * s, 0.054 * s), m_steel, bevel=0.008 * s, segments=2), "head")
            add(kit.bevel_box("goggles_lens", (0.0, f * 0.128 * s, head_z + 0.012 * s), (0.138 * s, 0.018 * s, 0.040 * s), m_visor, bevel=0.004 * s, segments=1), "head")

        elif variant == "terrorist":
            # Crimson keffiyeh headband wrap + tactical polarized eye-pro
            wrap = kit.lathe_profile(
                "headband_shemagh",
                [(0.108 * s, head_z + 0.025 * s), (0.116 * s, head_z + 0.058 * s), (0.106 * s, head_z + 0.090 * s)],
                m_accent,
                axis="Z",
                segments=16,
                uv_scale=4.5,
            )
            for v in wrap.data.vertices:
                v.co.y *= 1.12
            add(wrap, "head")
            add(kit.bevel_box("t_goggles", (0.0, f * 0.112 * s, head_z + 0.014 * s), (0.148 * s, 0.036 * s, 0.048 * s), m_visor, bevel=0.008 * s, segments=1), "head")

        else:  # heavy
            # Full Juggernaut blast helmet + mandible faceguard + glowing amber-crimson visor slit
            helm = kit.lathe_profile(
                "blast_helmet",
                [(0.132 * s, head_z - 0.05 * s), (0.144 * s, head_z + 0.02 * s), (0.138 * s, head_z + 0.08 * s), (0.095 * s, head_z + 0.13 * s), (0.001, head_z + 0.152 * s)],
                m_armor,
                axis="Z",
                segments=18,
                uv_scale=2.8,
            )
            for v in helm.data.vertices:
                v.co.y *= 1.12
            add(helm, "head")
            add(kit.bevel_box("mandible_guard", (0.0, f * 0.125 * s, head_z - 0.045 * s), (0.175 * s, 0.068 * s, 0.088 * s), m_armor, bevel=0.012 * s, segments=2, uv_scale=3.0), "head")
            add(kit.bevel_box("visor_slit", (0.0, f * 0.146 * s, head_z + 0.015 * s), (0.148 * s, 0.024 * s, 0.034 * s), m_visor, bevel=0.004 * s, segments=1), "head")

        # Join all tagged parts into ONE multi-material CharacterMesh (`parts <= 6 << 16`)
        body_obj = kit.join_objects(f"{variant}_CharacterMesh", parts)

        # Build 19-bone humanoid armature oriented consistently along `f`
        bpy.ops.object.armature_add(enter_editmode=True, location=(0.0, 0.0, 0.0))
        arm_obj = bpy.context.active_object
        arm_obj.name = arm_name
        eb = arm_obj.data.edit_bones
        for b in list(eb):
            eb.remove(b)

        def add_b(bname: str, head_co, tail_co, parent=None):
            b = eb.new(bname)
            b.head = Vector(head_co)
            b.tail = Vector(tail_co)
            if parent:
                b.parent = eb[parent]

        add_b("hips", (0.0, 0.0, hip_z), (0.0, 0.0, waist_z))
        add_b("spine", (0.0, 0.0, waist_z), (0.0, 0.0, chest_z), "hips")
        add_b("chest", (0.0, 0.0, chest_z), (0.0, 0.0, neck_z), "spine")
        add_b("neck", (0.0, 0.0, neck_z), (0.0, 0.0, head_z - 0.02 * s), "chest")
        add_b("head", (0.0, 0.0, head_z - 0.02 * s), (0.0, 0.0, head_z + 0.14 * s), "neck")

        for side, sx in (("l", -1.0), ("r", 1.0)):
            add_b(f"shoulder_{side}", (0.06 * sx * s, 0.0, sh_z), (0.22 * sx * s, 0.0, sh_z - 0.02 * s), "chest")
            add_b(f"upper_arm_{side}", (0.22 * sx * s, 0.0, sh_z - 0.02 * s), (0.27 * sx * s, f * 0.06 * s, 1.15 * s), f"shoulder_{side}")
            add_b(f"forearm_{side}", (0.27 * sx * s, f * 0.06 * s, 1.15 * s), (0.16 * sx * s, f * 0.26 * s, 1.12 * s), f"upper_arm_{side}")
            add_b(f"hand_{side}", (0.16 * sx * s, f * 0.26 * s, 1.12 * s), (0.15 * sx * s, f * 0.34 * s, 1.11 * s), f"forearm_{side}")

            add_b(f"thigh_{side}", (0.105 * sx * s, 0.0, hip_z), (0.105 * sx * s, f * 0.01 * s, knee_z), "hips")
            add_b(f"shin_{side}", (0.105 * sx * s, f * 0.01 * s, knee_z), (0.105 * sx * s, -f * 0.008 * s, ankle_z), f"thigh_{side}")
            add_b(f"foot_{side}", (0.105 * sx * s, -f * 0.008 * s, ankle_z), (0.105 * sx * s, f * 0.14 * s, 0.02 * s), f"shin_{side}")

        bpy.ops.object.mode_set(mode="OBJECT")
        mod = body_obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj
        body_obj.parent = arm_obj

        # Exact 5 tactical NLA clips (`Idle`, `Patrol`, `Crouch`, `Fire`, `Death`) — <= 32 channels total (< 128!)
        def clip_idle(a):
            hp = a.pose.bones["hips"]
            ch = a.pose.bones["chest"]
            kit._key(hp, 1, loc=(0, 0, 0), rot_deg=(0, 0, 0))
            kit._key(hp, 24, loc=(0, 0, -0.016 * s), rot_deg=(0, 0, 2.0))
            kit._key(hp, 48, loc=(0, 0, 0), rot_deg=(0, 0, 0))
            kit._key(ch, 1, rot_deg=(0, 0, 0))
            kit._key(ch, 24, rot_deg=(f * 2.5, 0, -2.0))
            kit._key(ch, 48, rot_deg=(0, 0, 0))

        def clip_patrol(a):
            hp = a.pose.bones["hips"]
            tl, tr = a.pose.bones["thigh_l"], a.pose.bones["thigh_r"]
            sl, sr = a.pose.bones["shin_l"], a.pose.bones["shin_r"]
            al, ar = a.pose.bones["upper_arm_l"], a.pose.bones["upper_arm_r"]
            kit._key(hp, 1, loc=(0, 0, 0.018 * s))
            kit._key(hp, 7, loc=(0, 0, -0.028 * s))
            kit._key(hp, 13, loc=(0, 0, 0.018 * s))
            kit._key(hp, 19, loc=(0, 0, -0.028 * s))
            kit._key(hp, 25, loc=(0, 0, 0.018 * s))
            # Forward thigh swing = +f * deg; backward knee bend = -f * deg
            for fr, s_l, s_r, k_l, k_r in (
                (1, f * 24.0, -f * 20.0, -f * 10.0, -f * 28.0),
                (13, -f * 20.0, f * 24.0, -f * 28.0, -f * 10.0),
                (25, f * 24.0, -f * 20.0, -f * 10.0, -f * 28.0),
            ):
                kit._key(tl, fr, rot_deg=(s_l, 0, 0))
                kit._key(tr, fr, rot_deg=(s_r, 0, 0))
                kit._key(sl, fr, rot_deg=(k_l, 0, 0))
                kit._key(sr, fr, rot_deg=(k_r, 0, 0))
                kit._key(al, fr, rot_deg=(-s_l * 0.40, 0, 0))
                kit._key(ar, fr, rot_deg=(-s_r * 0.40, 0, 0))

        def clip_crouch(a):
            kit._key(a.pose.bones["hips"], 1, loc=(0, 0, -0.34 * s), rot_deg=(f * 8.0, 0, 0))
            kit._key(a.pose.bones["hips"], 12, loc=(0, 0, -0.352 * s), rot_deg=(f * 8.0, 0, 0))
            kit._key(a.pose.bones["hips"], 24, loc=(0, 0, -0.34 * s), rot_deg=(f * 8.0, 0, 0))
            kit._key(a.pose.bones["thigh_l"], 1, rot_deg=(f * 56.0, 0, 0))
            kit._key(a.pose.bones["thigh_r"], 1, rot_deg=(f * 50.0, 0, 0))
            kit._key(a.pose.bones["shin_l"], 1, rot_deg=(-f * 84.0, 0, 0))
            kit._key(a.pose.bones["shin_r"], 1, rot_deg=(-f * 80.0, 0, 0))
            kit._key(a.pose.bones["chest"], 1, rot_deg=(-f * 10.0, 0, 0))
            kit._key(a.pose.bones["chest"], 12, rot_deg=(-f * 8.0, 0, 0))
            kit._key(a.pose.bones["chest"], 24, rot_deg=(-f * 10.0, 0, 0))

        def clip_fire(a):
            ch = a.pose.bones["chest"]
            ar = a.pose.bones["upper_arm_r"]
            al = a.pose.bones["upper_arm_l"]
            kit._key(ch, 1, rot_deg=(0, 0, -6.0))
            kit._key(ch, 4, rot_deg=(-f * 6.0, 0, -4.0))
            kit._key(ch, 10, rot_deg=(0, 0, -6.0))
            kit._key(ar, 1, rot_deg=(f * 32.0, 0, -12.0))
            kit._key(ar, 4, rot_deg=(f * 40.0, 0, -12.0))
            kit._key(ar, 10, rot_deg=(f * 32.0, 0, -12.0))
            kit._key(al, 1, rot_deg=(f * 36.0, 0, 18.0))
            kit._key(al, 10, rot_deg=(f * 36.0, 0, 18.0))

        def clip_death(a):
            kit._key(a.pose.bones["hips"], 1, loc=(0, 0, 0), rot_deg=(0, 0, 0))
            kit._key(a.pose.bones["hips"], 18, loc=(0, -f * 0.36 * s, -0.82 * s), rot_deg=(-f * 82.0, 0, 12.0))
            kit._key(a.pose.bones["chest"], 1, rot_deg=(0, 0, 0))
            kit._key(a.pose.bones["chest"], 18, rot_deg=(-f * 16.0, 0, 8.0))
            kit._key(a.pose.bones["head"], 1, rot_deg=(0, 0, 0))
            kit._key(a.pose.bones["head"], 18, rot_deg=(-f * 22.0, 0, -14.0))

        kit._stash_action_nla(arm_obj, "Idle", clip_idle, 48)
        kit._stash_action_nla(arm_obj, "Patrol", clip_patrol, 25)
        kit._stash_action_nla(arm_obj, "Crouch", clip_crouch, 24)
        kit._stash_action_nla(arm_obj, "Fire", clip_fire, 10)
        kit._stash_action_nla(arm_obj, "Death", clip_death, 18)

        kit.export_age_glb(out_path, skinned=True)

    build_character(out_dir / "ct-police.glb", "ct")
    build_character(out_dir / "terrorist.glb", "terrorist")
    build_character(out_dir / "terrorist-heavy.glb", "heavy")
    print("PLAN-080: exported ct-police.glb, terrorist.glb, terrorist-heavy.glb into", out_dir)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if ("--blender" in sys.argv and "--" in sys.argv) else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Build AAA CT SWAT, Desert Terrorist & Heavy Boss GLBs")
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
