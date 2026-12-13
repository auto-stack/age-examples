#!/usr/bin/env python3
"""AAA Dust2 Sandstone Architecture, 1K PBR Surfaces & Tactical Props (PLAN-081).

Two-phase execution:
  System Python (`python tools/build_fps_environments.py`):
    1. Generates pre-tiled PBR textures for arena `primitive3d` floors, sandstone walls,
       slatted military crates, and concrete range slabs into:
         `showcases/ai-3d-games/arena_fps_bot/assets/tex/`
       and architectural prop/backdrop PBR sets into `artifacts/plan_081_tex/`.
    2. Invokes headless Blender 5.3 (`--blender`) to sculpt & export 6 static GLBs into
       `showcases/ai-3d-games/arena_fps_bot/assets/`:
         - `dust2-long-a.glb`
         - `dust2-b-tunnels.glb`
         - `dust2-citadel.glb`
         - `shooting-range.glb`
         - `range-target-static.glb`
         - `range-target-moving.glb`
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
STAGE_TEX_DIR = ASSETS_DIR / "tex"
DEFAULT_BLENDER = Path(r"E:\soft\Blender 5.3\blender.exe")
DEFAULT_TEX_DIR = Path(r"D:\autostack\age-examples\artifacts\plan_081_tex")


# ---------------------------------------------------------------------------
# Phase 1: System-Python Pre-tiled Stage PBR & Backdrop Prop PBR Generator
# ---------------------------------------------------------------------------

def _save_triplet(out_dir: Path, name: str, alb_u8, nrm_u8, orm_u8) -> None:
    from PIL import Image  # noqa: PLC0415

    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(alb_u8, mode="RGBA").save(out_dir / f"{name}_albedo.png", optimize=True)
    Image.fromarray(nrm_u8, mode="RGB").save(out_dir / f"{name}_normal.png", optimize=True)
    Image.fromarray(orm_u8, mode="RGB").save(out_dir / f"{name}_orm.png", optimize=True)


def _tile_arrays(alb_u8, nrm_u8, orm_u8, rep_x: int, rep_y: int, target_size: int):
    """Pre-tile seamless PBR patches into a target_size x target_size atlas for 1:1 UV boxes."""
    import numpy as np  # noqa: PLC0415
    from PIL import Image  # noqa: PLC0415

    px = max(64, target_size // rep_x)
    py = max(64, target_size // rep_y)
    a_tile = np.asarray(Image.fromarray(alb_u8, "RGBA").resize((px, py), Image.Resampling.BILINEAR), dtype=np.uint8)
    n_tile = np.asarray(Image.fromarray(nrm_u8, "RGB").resize((px, py), Image.Resampling.BILINEAR), dtype=np.uint8)
    o_tile = np.asarray(Image.fromarray(orm_u8, "RGB").resize((px, py), Image.Resampling.BILINEAR), dtype=np.uint8)
    a_full = np.tile(a_tile, (rep_y, rep_x, 1))[:target_size, :target_size]
    n_full = np.tile(n_tile, (rep_y, rep_x, 1))[:target_size, :target_size]
    o_full = np.tile(o_tile, (rep_y, rep_x, 1))[:target_size, :target_size]
    return a_full, n_full, o_full


def _make_site_marking(out_dir: Path, name: str, label: str, seed: int) -> None:
    import numpy as np  # noqa: PLC0415

    sys.path.insert(0, str(PIPELINE_DIR))
    import age_pbr_painter as painter  # noqa: E402, PLC0415

    alb, nrm, orm = painter._build_preset_arrays("dust2_asphalt_ground", 256, seed)
    alb, orm = painter.stamp_stencil(alb, orm, label, color=(228, 178, 44), hazard_bars=True, seed=seed + 5)
    _save_triplet(out_dir, name, alb, nrm, orm)


def _make_target_sheet(out_dir: Path, name: str, moving: bool, seed: int) -> None:
    import numpy as np  # noqa: PLC0415
    from PIL import Image, ImageDraw  # noqa: PLC0415

    sys.path.insert(0, str(PIPELINE_DIR))
    import age_pbr_painter as painter  # noqa: E402, PLC0415

    sz = 512
    img = Image.new("RGBA", (sz, sz), (218, 212, 198, 255))
    draw = ImageDraw.Draw(img)
    # Dark tactical silhouette body + scoring rings
    bg_trim = (38, 42, 48, 255)
    accent = (224, 154, 34, 255) if moving else (206, 46, 40, 255)
    draw.rectangle([18, 18, sz - 18, sz - 18], outline=(48, 52, 58, 255), width=8)
    # Head circle + chest silhouette zone
    draw.ellipse([196, 54, 316, 174], fill=bg_trim)
    draw.ellipse([226, 84, 286, 144], fill=accent)
    draw.ellipse([244, 102, 268, 126], fill=(240, 236, 224, 255))
    draw.rounded_rectangle([108, 188, 404, 468], radius=34, fill=bg_trim)
    # Concentric bullseye scoring rings on chest
    for r, col in ((118, (186, 192, 198, 255)), (86, bg_trim), (54, accent), (24, (242, 238, 228, 255))):
        draw.ellipse([256 - r, 312 - r, 256 + r, 312 + r], outline=col, width=7 if r > 30 else 0, fill=col if r <= 54 else None)

    rng = np.random.default_rng(seed)
    grit = painter._fbm(rng, sz, ((16, 0.5), (64, 0.5)))
    alb = np.asarray(img, dtype=np.float32)
    alb[..., :3] *= (0.86 + 0.16 * grit[..., None])
    alb_u8 = np.clip(alb, 0, 255).astype(np.uint8)
    nrm_u8 = painter._height_to_normal(grit, strength=1.4)
    orm_u8 = np.stack(
        [
            np.clip((0.86 + 0.14 * grit) * 255.0, 0, 255),
            np.clip((0.76 - 0.12 * grit) * 255.0, 0, 255),
            np.full((sz, sz), 10.0),
        ],
        axis=-1,
    ).astype(np.uint8)
    _save_triplet(out_dir, name, alb_u8, nrm_u8, orm_u8)


def _add_micro_mineral_detail(painter, alb_u8, nrm_u8, orm_u8, seed: int, grain_amp: float = 0.08, nrm_amp: float = 1.35):
    """Inject high-frequency 1K mineral grit into albedo, normal, and AO so surfaces read crisply up close."""
    import numpy as np  # noqa: PLC0415

    sz = alb_u8.shape[0]
    rng = np.random.default_rng(seed)
    grit = painter._fbm(rng, sz, ((max(64, sz // 4), 0.35), (max(128, sz // 2), 0.40), (sz, 0.25)))
    delta = (grit - 0.5) * 2.0

    alb_f = alb_u8.astype(np.float32)
    alb_f[..., :3] *= (1.0 + delta[..., None] * grain_amp)
    alb_out = np.clip(alb_f, 0, 255).astype(np.uint8)

    micro_nrm = painter._height_to_normal(grit, strength=nrm_amp).astype(np.float32) / 255.0 * 2.0 - 1.0
    base_nrm = nrm_u8.astype(np.float32) / 255.0 * 2.0 - 1.0
    # Reoriented/UDN normal detail blend
    blended = np.stack(
        [base_nrm[..., 0] + micro_nrm[..., 0], base_nrm[..., 1] + micro_nrm[..., 1], base_nrm[..., 2]],
        axis=-1,
    )
    blended /= np.maximum(np.linalg.norm(blended, axis=-1, keepdims=True), 1e-5)
    nrm_out = np.clip((blended * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)

    orm_f = orm_u8.astype(np.float32)
    orm_f[..., 0] = np.clip(orm_f[..., 0] + delta * 14.0, 0, 255)
    orm_f[..., 1] = np.clip(orm_f[..., 1] - delta * 12.0, 20, 255)
    return alb_out, nrm_out, orm_f.astype(np.uint8)


def prepare_textures(stage_tex_dir: Path, prop_tex_dir: Path) -> None:
    import numpy as np  # noqa: PLC0415

    sys.path.insert(0, str(PIPELINE_DIR))
    import age_pbr_painter as painter  # noqa: E402, PLC0415

    # 1) Native seamless 1024x1024 stage PBR sets (`assets/tex/*`) for crisp World-Space GPU Triplanar tiling
    g_alb, g_nrm, g_orm = painter._build_preset_arrays("dust2_asphalt_ground", 1024, seed=601)
    g_alb, g_nrm, g_orm = _add_micro_mineral_detail(painter, g_alb, g_nrm, g_orm, seed=611, grain_amp=0.11, nrm_amp=1.55)
    _save_triplet(stage_tex_dir, "dust2_ground", g_alb, g_nrm, g_orm)

    s_alb, s_nrm, s_orm = painter._build_preset_arrays("sandstone_plaster", 1024, seed=602)
    s_alb, s_nrm, s_orm = _add_micro_mineral_detail(painter, s_alb, s_nrm, s_orm, seed=612, grain_amp=0.09, nrm_amp=1.40)
    _save_triplet(stage_tex_dir, "dust2_sandstone", s_alb, s_nrm, s_orm)

    # Crisp 512x512 military crate: galvanized dark-steel edge frame, recessed corner rivets, wood planks & weathered stencil
    from PIL import Image, ImageDraw, ImageFont  # noqa: PLC0415

    crate_sz = 512
    c_alb, c_nrm, c_orm = painter._build_preset_arrays("military_crate_wood", crate_sz, seed=603)
    border = 32
    steel_rgb = [52, 56, 62]
    trim_rgb = [32, 35, 40]
    c_alb[:border, :, :3] = steel_rgb
    c_alb[-border:, :, :3] = steel_rgb
    c_alb[:, :border, :3] = steel_rgb
    c_alb[:, -border:, :3] = steel_rgb
    # Inner bevel trim line
    c_alb[border:border + 4, border:-border, :3] = trim_rgb
    c_alb[-border - 4:-border, border:-border, :3] = trim_rgb
    c_alb[border:-border, border:border + 4, :3] = trim_rgb
    c_alb[border:-border, -border - 4:-border, :3] = trim_rgb
    # Steel frame ORM: high AO=235 at outer frame, lower roughness=110, metallic=215
    for y_sl, x_sl in (
        (slice(0, border), slice(None)),
        (slice(crate_sz - border, crate_sz), slice(None)),
        (slice(None), slice(0, border)),
        (slice(None), slice(crate_sz - border, crate_sz)),
    ):
        c_orm[y_sl, x_sl, 0] = 235
        c_orm[y_sl, x_sl, 1] = 112
        c_orm[y_sl, x_sl, 2] = 215
    # Recessed bevel AO
    for y_sl, x_sl in (
        (slice(border, border + 4), slice(border, crate_sz - border)),
        (slice(crate_sz - border - 4, crate_sz - border), slice(border, crate_sz - border)),
        (slice(border, crate_sz - border), slice(border, border + 4)),
        (slice(border, crate_sz - border), slice(crate_sz - border - 4, crate_sz - border)),
    ):
        c_orm[y_sl, x_sl, 0] = 95
        c_orm[y_sl, x_sl, 1] = 195
    # Corner rivets on steel frame
    riv_img = Image.fromarray(c_alb, "RGBA")
    riv_draw = ImageDraw.Draw(riv_img)
    riv_orm = Image.fromarray(c_orm, "RGB")
    riv_orm_d = ImageDraw.Draw(riv_orm)
    for rx in (16, 48, 128, 256, 384, crate_sz - 48, crate_sz - 16):
        for ry in (16, crate_sz - 16):
            riv_draw.ellipse([rx - 4, ry - 4, rx + 4, ry + 4], fill=(92, 96, 102, 255), outline=(28, 30, 34, 255))
            riv_orm_d.ellipse([rx - 4, ry - 4, rx + 4, ry + 4], fill=(245, 85, 235))
    for ry in (48, 128, 256, 384, crate_sz - 48):
        for rx in (16, crate_sz - 16):
            riv_draw.ellipse([rx - 4, ry - 4, rx + 4, ry + 4], fill=(92, 96, 102, 255), outline=(28, 30, 34, 255))
            riv_orm_d.ellipse([rx - 4, ry - 4, rx + 4, ry + 4], fill=(245, 85, 235))
    c_alb = np.asarray(riv_img, dtype=np.uint8).copy()
    c_orm = np.asarray(riv_orm, dtype=np.uint8).copy()
    # Smaller crisp tactical stencil + hazard stripe in lower band
    st_mask = Image.new("L", (crate_sz, crate_sz), 0)
    st_draw = ImageDraw.Draw(st_mask)
    try:
        font_lg = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
        font_sm = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
    except OSError:
        font_lg = font_sm = ImageFont.load_default()
    st_draw.rectangle([72, 348, 146, 360], fill=215)
    st_draw.text((160, 336), "AMMO 5.56", fill=235, font=font_lg)
    st_draw.text((162, 374), "PORT AUTH // LOT-B4", fill=195, font=font_sm)
    rng_st = np.random.default_rng(604)
    wear_n = painter._fbm(rng_st, crate_sz, ((8, 0.4), (24, 0.35), (64, 0.25)))
    sm = (np.asarray(st_mask, dtype=np.float32) / 255.0) * np.clip((wear_n - 0.25) * 1.9, 0.0, 1.0)
    c_alb_f = c_alb.astype(np.float32)
    c_alb_f[..., :3] = c_alb_f[..., :3] * (1.0 - sm[..., None]) + np.array([218.0, 174.0, 56.0]) * sm[..., None]
    c_alb = np.clip(c_alb_f, 0, 255).astype(np.uint8)
    _save_triplet(stage_tex_dir, "dust2_crate", c_alb, c_nrm, c_orm)

    # Shooting range slab: native 1024x1024 cooler clean concrete for Triplanar tiling
    r_alb, r_nrm, r_orm = painter._build_preset_arrays("dust2_asphalt_ground", 1024, seed=605)
    r_alb[..., 0] = np.clip(r_alb[..., 0].astype(np.float32) * 0.94 + 22, 0, 255).astype(np.uint8)
    r_alb[..., 1] = np.clip(r_alb[..., 1].astype(np.float32) * 0.96 + 22, 0, 255).astype(np.uint8)
    r_alb[..., 2] = np.clip(r_alb[..., 2].astype(np.float32) * 1.02 + 24, 0, 255).astype(np.uint8)
    r_alb, r_nrm, r_orm = _add_micro_mineral_detail(painter, r_alb, r_nrm, r_orm, seed=613, grain_amp=0.09, nrm_amp=1.35)
    _save_triplet(stage_tex_dir, "range_concrete", r_alb, r_nrm, r_orm)

    # 2) Backdrop & prop GLB texture sets (`artifacts/plan_081_tex/`)
    # Sized so full AC+AV scene closure stays < 64 MiB (`ac_asset.rs` union budget).
    painter.generate_pbr_triplet("sandstone_plaster", prop_tex_dir, name="sandstone_plaster", size=512, seed=701)
    painter.generate_pbr_triplet("dust2_asphalt_ground", prop_tex_dir, name="dust2_asphalt_ground", size=512, seed=702)
    for preset, seed in (
        ("military_crate_wood", 703),
        ("corrugated_steel", 704),
        ("sandbag_burlap", 705),
        ("olive_drab_metal", 706),
    ):
        painter.generate_pbr_triplet(preset, prop_tex_dir, name=preset, size=256, seed=seed)
    painter.generate_pbr_triplet("gunmetal_worn", prop_tex_dir, name="gunmetal_worn", size=128, seed=707)

    _make_site_marking(prop_tex_dir, "site_a_decal", "SITE A", 708)
    _make_site_marking(prop_tex_dir, "site_b_decal", "SITE B", 709)
    _make_target_sheet(prop_tex_dir, "target_static", moving=False, seed=710)
    _make_target_sheet(prop_tex_dir, "target_moving", moving=True, seed=711)


# ---------------------------------------------------------------------------
# Phase 2: Headless Blender 5.3 Architectural & Prop Builder
# ---------------------------------------------------------------------------

def _blender_main(prop_tex_dir: Path, out_dir: Path) -> None:
    import bmesh  # noqa: PLC0415
    import bpy  # noqa: PLC0415
    from mathutils import Euler, Matrix, Vector  # noqa: PLC0415

    sys.path.insert(0, str(PIPELINE_DIR))
    import age_rig_anim_kit as kit  # noqa: E402, PLC0415

    def mat_from(name: str, tex_name: str, rough: float = 0.72, metal: float = 0.0, emissive=None, emit_s: float = 1.6):
        return kit.make_pbr_material(
            name,
            albedo_path=prop_tex_dir / f"{tex_name}_albedo.png",
            normal_path=prop_tex_dir / f"{tex_name}_normal.png",
            orm_path=prop_tex_dir / f"{tex_name}_orm.png",
            roughness=rough,
            metallic=metal,
            emissive=emissive or (0.0, 0.0, 0.0),
            emissive_strength=emit_s if emissive else 0.0,
        )

    def bake_and_merge_by_material(objs: list) -> list:
        bpy.ops.object.select_all(action="DESELECT")
        by_mat: dict[str, list] = {}
        for obj in objs:
            if obj is None or obj.type != "MESH":
                continue
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            obj.select_set(False)
            mname = obj.data.materials[0].name if obj.data.materials else "default"
            by_mat.setdefault(mname, []).append(obj)
        merged = []
        for mname, group in by_mat.items():
            if len(group) > 1:
                merged.append(kit.join_objects(f"Grp_{mname}", group))
            else:
                merged.extend(group)
        return merged

    def add_moroccan_arch(parts: list, name: str, center_xyz, span_w: float, height: float, depth: float, m_sand, m_trim, rot_z: float = 0.0) -> None:
        """Build a beveled sandstone archway with column plinths, capitals & keystone voussoirs."""
        cx, cy, cz = center_xyz
        half_w = span_w * 0.5
        col_w = max(0.55, span_w * 0.16)
        pil_h = height * 0.62
        arch_r = half_w - col_w * 0.35

        local_objs = []
        for sx in (-1.0, 1.0):
            px = sx * (half_w - col_w * 0.5)
            local_objs.append(kit.bevel_box(f"{name}_plinth_{sx}", (px, 0.0, 0.18), (col_w * 1.18, depth * 1.16, 0.36), m_trim, bevel=0.03, segments=1, uv_scale=0.35))
            local_objs.append(kit.bevel_box(f"{name}_col_{sx}", (px, 0.0, pil_h * 0.5 + 0.18), (col_w, depth, pil_h), m_sand, bevel=0.04, segments=1, uv_scale=0.32))
            local_objs.append(kit.bevel_box(f"{name}_cap_{sx}", (px, 0.0, pil_h + 0.24), (col_w * 1.22, depth * 1.18, 0.24), m_trim, bevel=0.03, segments=1, uv_scale=0.35))

        # Segmented semicircular stone arch + center keystone
        n_segs = 9
        for i in range(n_segs):
            ang = math.pi * (i + 0.5) / n_segs
            ax = math.cos(ang) * arch_r
            az = pil_h + 0.28 + math.sin(ang) * arch_r
            is_key = (i == n_segs // 2)
            seg_len = (math.pi * arch_r / n_segs) * 1.08
            local_objs.append(
                kit.bevel_box(
                    f"{name}_voussoir_{i}",
                    (ax, 0.0, az),
                    (seg_len * (1.15 if is_key else 1.0), depth * (1.10 if is_key else 0.98), col_w * (0.95 if is_key else 0.78)),
                    m_trim if is_key else m_sand,
                    rot=(0.0, ang - math.pi * 0.5, 0.0),
                    bevel=0.03,
                    segments=1,
                    uv_scale=0.35,
                )
            )
        # Top cornice lintel spanning the arcade
        lintel_z = pil_h + 0.28 + arch_r + col_w * 0.45
        local_objs.append(kit.bevel_box(f"{name}_lintel", (0.0, 0.0, lintel_z), (span_w + 0.25, depth * 1.12, 0.46), m_trim, bevel=0.03, segments=1, uv_scale=0.30))

        # Apply group rotation around Z and translate into place
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        for o in local_objs:
            v_loc = rot_m @ Vector(o.location) + Vector((cx, cy, cz))
            o.location = v_loc
            o.rotation_euler = (o.rotation_euler[0], o.rotation_euler[1], o.rotation_euler[2] + rot_z)
            parts.append(o)

    def add_minaret(parts: list, name: str, x: float, y: float, height: float, m_sand, m_trim, m_steel) -> None:
        r = 2.6
        parts.append(kit.bevel_box(f"{name}_base", (x, y, height * 0.16), (r * 2.2, r * 2.2, height * 0.34), m_trim, bevel=0.10, segments=1, uv_scale=0.22))
        parts.append(
            kit.lathe_profile(
                f"{name}_shaft",
                [(r * 1.04, height * 0.30), (r * 0.94, height * 0.76), (r * 1.24, height * 0.78), (r * 1.24, height * 0.84), (r * 0.86, height * 0.85), (r * 0.86, height * 0.96), (0.01, height * 1.08)],
                m_sand,
                axis="Z",
                location=(x, y, 0.0),
                segments=16,
                uv_scale=0.25,
            )
        )
        parts.append(kit.lathe_profile(f"{name}_spire", [(0.14, height * 1.07), (0.02, height * 1.20)], m_steel, axis="Z", location=(x, y, 0.0), segments=10))

    def add_sandbag_bunker(parts: list, name: str, cx: float, cy: float, length: float, rot_z: float, m_burlap) -> None:
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        tiers = 4
        bags_per_row = max(3, int(length / 0.56))
        for t in range(tiers):
            z = 0.09 + t * 0.17
            shift = 0.24 if (t % 2 == 1) else 0.0
            for b in range(bags_per_row - (t % 2)):
                lx = -length * 0.5 + 0.32 + shift + b * 0.54
                obj = kit.bevel_box(f"{name}_bag_{t}_{b}", (0.0, 0.0, 0.0), (0.48, 0.34, 0.17), m_burlap, bevel=0.045, segments=2, uv_scale=1.6)
                obj.location = rot_m @ Vector((lx, (t % 2 - 0.5) * 0.04, z)) + Vector((cx, cy, 0.0))
                obj.rotation_euler = (0.0, 0.0, rot_z + ((b % 3) - 1) * 0.04)
                parts.append(obj)

    def add_oil_drum(parts: list, name: str, x: float, y: float, z: float, m_drum, m_steel) -> None:
        parts.append(
            kit.lathe_profile(
                f"{name}_body",
                [
                    (0.01, 0.0), (0.29, 0.01), (0.29, 0.28), (0.31, 0.30), (0.29, 0.32),
                    (0.29, 0.58), (0.31, 0.60), (0.29, 0.62), (0.29, 0.87), (0.305, 0.89), (0.01, 0.89),
                ],
                m_drum,
                axis="Z",
                location=(x, y, z),
                segments=18,
                uv_scale=1.5,
            )
        )
        parts.append(kit.lathe_profile(f"{name}_bung", [(0.04, 0.89), (0.04, 0.915)], m_steel, axis="Z", location=(x + 0.12, y, z), segments=10))

    def add_corrugated_barrier(parts: list, name: str, cx: float, cy: float, length: float, rot_z: float, m_corrug, m_steel) -> None:
        rot_m = Matrix.Rotation(rot_z, 4, "Z")
        objs = [
            kit.bevel_box(f"{name}_panel", (0.0, 0.0, 0.72), (length, 0.06, 1.18), m_corrug, bevel=0.01, segments=1, uv_scale=1.2),
            kit.bevel_box(f"{name}_top", (0.0, 0.0, 1.32), (length + 0.08, 0.09, 0.06), m_steel, bevel=0.01, segments=1),
        ]
        for sx in (-1.0, 1.0):
            px = sx * (length * 0.44)
            objs.append(kit.bevel_box(f"{name}_post_{sx}", (px, 0.0, 0.68), (0.08, 0.09, 1.36), m_steel, bevel=0.01, segments=1))
            objs.append(kit.bevel_box(f"{name}_foot_{sx}", (px, 0.0, 0.04), (0.09, 0.68, 0.07), m_steel, bevel=0.01, segments=1))
        for o in objs:
            o.location = rot_m @ Vector(o.location) + Vector((cx, cy, 0.0))
            o.rotation_euler = (0.0, 0.0, rot_z)
            parts.append(o)

    def add_site_decal_pad(parts: list, name: str, x: float, y: float, size_m: float, m_decal) -> None:
        parts.append(kit.bevel_box(name, (x, y, 0.008), (size_m, size_m, 0.008), m_decal, bevel=0.002, segments=1, uv_scale=1.0 / size_m))

    # Shared architectural materials builder inside scene
    def env_mats():
        return {
            "sand": mat_from("Env_Sandstone", "sandstone_plaster", rough=0.84, metal=0.0),
            "trim": mat_from("Env_TrimAsphalt", "dust2_asphalt_ground", rough=0.82, metal=0.02),
            "wood": mat_from("Env_Timber", "military_crate_wood", rough=0.76, metal=0.0),
            "corrug": mat_from("Env_Corrugated", "corrugated_steel", rough=0.52, metal=0.68),
            "burlap": mat_from("Env_Burlap", "sandbag_burlap", rough=0.90, metal=0.0),
            "drum": mat_from("Env_OliveDrum", "olive_drab_metal", rough=0.56, metal=0.35),
            "steel": mat_from("Env_Steel", "gunmetal_worn", rough=0.38, metal=0.85),
            "site_a": mat_from("Env_SiteA", "site_a_decal", rough=0.80, metal=0.0),
            "site_b": mat_from("Env_SiteB", "site_b_decal", rough=0.80, metal=0.0),
        }

    # ------------------------------------------------------------------
    # 1. Dust2 Long A (`dust2-long-a.glb`)
    # ------------------------------------------------------------------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = env_mats()
    parts = []
    # Perimeter stone pilasters & overhead market pergola trusses (Z >= 5.2m -> zero clash!)
    for z_g in (-10.0, -3.5, 3.0, 9.5):
        yb = -z_g
        for sx in (-1.0, 1.0):
            parts.append(kit.bevel_box(f"pil_{yb}_{sx}", (sx * 12.85, yb, 2.5), (0.65, 0.85, 5.0), m["trim"], bevel=0.04, segments=1, uv_scale=0.35))
        parts.append(kit.bevel_box(f"beam_{yb}", (0.0, yb, 6.8), (26.6, 0.48, 0.42), m["wood"], bevel=0.03, segments=1, uv_scale=0.4))
        for si in range(-10, 11, 4):
            parts.append(kit.bevel_box(f"slat_{yb}_{si}", (si * 1.1, yb + 1.5, 7.05), (0.28, 3.1, 0.12), m["wood"], bevel=0.015, segments=1, uv_scale=0.6))
    # 4 Moroccan colonnade arches along A-site north wall (Blender Y = 15.1)
    for x in (-9.0, -3.0, 3.0, 9.0):
        add_moroccan_arch(parts, f"archA_{x}", (x, 15.1, 0.0), span_w=4.8, height=5.8, depth=0.95, m_sand=m["sand"], m_trim=m["trim"])
    add_minaret(parts, "minaret_longa", -22.0, 28.0, 21.0, m["sand"], m["trim"], m["steel"])
    # Flush "SITE A" stencil decal cleanly on A-site approach floor (Blender Y = 9.2 -> glTF Z = -9.2? Wait: north wall is Y=15.1, A-site platform at glTF Z=-9.2 -> Blender Y=9.2, approach floor glTF Z=1.5 -> Blender Y=-1.5!)
    add_site_decal_pad(parts, "site_a_pad", -4.2, -1.5, 2.8, m["site_a"])
    # Perimeter sandbags, corrugated shields & weathered drums tucked strictly along |X| >= 11.6
    add_sandbag_bunker(parts, "sb_nw", -12.1, 11.8, 2.4, math.pi * 0.5, m["burlap"])
    add_sandbag_bunker(parts, "sb_se", 12.1, -11.5, 2.4, math.pi * 0.5, m["burlap"])
    add_corrugated_barrier(parts, "bar_w", -12.3, -2.5, 2.4, math.pi * 0.5, m["corrug"], m["steel"])
    add_corrugated_barrier(parts, "bar_e", 12.3, 1.5, 2.4, math.pi * 0.5, m["corrug"], m["steel"])
    add_oil_drum(parts, "drum_a1", -12.2, 6.2, 0.0, m["drum"], m["steel"])
    add_oil_drum(parts, "drum_a2", -12.2, 7.0, 0.0, m["drum"], m["steel"])
    add_oil_drum(parts, "drum_a3", 12.2, -6.2, 0.0, m["drum"], m["steel"])
    # Distant tiered desert skyline silhouettes
    for idx, (x, y_b, h, w) in enumerate((
        (-34.0, 36.0, 16.0, 9.0), (-8.0, 42.0, 19.0, 11.0),
        (16.0, 38.0, 22.0, 8.5), (32.0, 28.0, 15.0, 8.0),
        (-36.0, 6.0, 14.0, 7.5), (36.0, 4.0, 16.0, 7.5),
    )):
        parts.append(kit.bevel_box(f"sky_{idx}", (x, y_b, h * 0.5 - 2.0), (w, w, h), m["sand"], bevel=0.14, segments=1, uv_scale=0.18))
    bake_and_merge_by_material(parts)
    kit.export_age_glb(out_dir / "dust2-long-a.glb", skinned=False)

    # ------------------------------------------------------------------
    # 2. Dust2 B Tunnels (`dust2-b-tunnels.glb`)
    # ------------------------------------------------------------------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = env_mats()
    parts = []
    for z_g in (-8.0, -2.0, 4.0):
        add_moroccan_arch(parts, f"tunnel_{z_g}", (-11.8, -z_g, 0.0), span_w=5.0, height=5.4, depth=1.1, m_sand=m["trim"], m_trim=m["sand"], rot_z=math.pi * 0.5)
    for z_g in (-11.0, -4.5, 2.0, 8.5):
        parts.append(kit.bevel_box(f"rafter_{z_g}", (0.0, -z_g, 6.9), (26.6, 0.52, 0.44), m["wood"], bevel=0.03, segments=1, uv_scale=0.4))
    # B-site window arch + steel security bars
    parts.append(kit.bevel_box("b_win", (12.6, 6.0, 5.2), (1.3, 5.2, 2.0), m["sand"], bevel=0.05, segments=1, uv_scale=0.35))
    for bi in range(-2, 3):
        parts.append(kit.lathe_profile(f"b_bar_{bi}", [(0.035, 3.9), (0.035, 5.0)], m["steel"], axis="Z", location=(12.6, 6.0 + bi * 0.8, 0.0), segments=8))
    add_site_decal_pad(parts, "site_b_pad", 0.0, 0.0, 2.8, m["site_b"])
    add_sandbag_bunker(parts, "sb_b1", 12.1, -9.5, 2.4, math.pi * 0.5, m["burlap"])
    add_corrugated_barrier(parts, "bar_b1", 12.2, 2.0, 2.4, math.pi * 0.5, m["corrug"], m["steel"])
    add_oil_drum(parts, "drum_b1", -12.0, -11.5, 0.0, m["drum"], m["steel"])
    add_minaret(parts, "btower", 22.0, 26.0, 20.0, m["sand"], m["trim"], m["steel"])
    for idx, (x, y_b, h, w) in enumerate(((-28.0, 34.0, 18.0, 9.0), (0.0, 40.0, 24.0, 12.0), (28.0, 34.0, 19.0, 9.0))):
        parts.append(kit.bevel_box(f"fort_{idx}", (x, y_b, h * 0.5 - 2.0), (w, w, h), m["sand"], bevel=0.14, segments=1, uv_scale=0.18))
    bake_and_merge_by_material(parts)
    kit.export_age_glb(out_dir / "dust2-b-tunnels.glb", skinned=False)

    # ------------------------------------------------------------------
    # 3. Dust2 Mid Citadel (`dust2-citadel.glb`)
    # ------------------------------------------------------------------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = env_mats()
    parts = []
    for z_g in (-11.5, -4.5, 2.5, 9.5):
        yb = -z_g
        for sx in (-1.0, 1.0):
            parts.append(kit.bevel_box(f"c_pil_{yb}_{sx}", (sx * 12.9, yb, 2.8), (0.75, 0.85, 5.6), m["trim"], bevel=0.04, segments=1, uv_scale=0.35))
        parts.append(kit.bevel_box(f"c_beam_{yb}", (0.0, yb, 7.6), (27.2, 0.58, 0.48), m["wood"], bevel=0.03, segments=1, uv_scale=0.4))
    # Monumental Mid Courtyard Triumphal Arch above Mid Doors (clear height >= 3.2m)
    add_moroccan_arch(parts, "mid_arch", (0.0, -1.5, 0.0), span_w=9.2, height=7.4, depth=1.15, m_sand=m["sand"], m_trim=m["trim"])
    add_minaret(parts, "cit_min_l", -24.0, 38.0, 25.0, m["sand"], m["trim"], m["steel"])
    add_minaret(parts, "cit_min_r", 24.0, 38.0, 25.0, m["sand"], m["trim"], m["steel"])
    add_site_decal_pad(parts, "site_mid_pad", 0.0, -9.2, 2.6, m["site_a"])
    add_sandbag_bunker(parts, "sb_c1", -12.1, 11.2, 2.4, math.pi * 0.5, m["burlap"])
    add_sandbag_bunker(parts, "sb_c2", 12.1, 11.2, 2.4, math.pi * 0.5, m["burlap"])
    add_corrugated_barrier(parts, "bar_c1", -12.2, -9.5, 2.4, math.pi * 0.5, m["corrug"], m["steel"])
    add_oil_drum(parts, "drum_c1", 12.2, -9.8, 0.0, m["drum"], m["steel"])
    bake_and_merge_by_material(parts)
    kit.export_age_glb(out_dir / "dust2-citadel.glb", skinned=False)

    # ------------------------------------------------------------------
    # 4. CS Shooting Range (`shooting-range.glb`)
    # ------------------------------------------------------------------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = env_mats()
    parts = []
    # Firing-line industrial canopy (`glTF Z = +6.5..+11.5 -> Blender Y = -11.5..-6.5`), posts at perimeter flanks
    for x in (-11.2, 11.2):
        parts.append(kit.bevel_box(f"post_b_{x}", (x, -11.5, 2.4), (0.34, 0.34, 4.8), m["steel"], bevel=0.02, segments=1))
        parts.append(kit.bevel_box(f"post_f_{x}", (x, -6.5, 2.4), (0.34, 0.34, 4.8), m["steel"], bevel=0.02, segments=1))
    parts.append(kit.bevel_box("canopy_roof", (0.0, -9.0, 4.88), (23.4, 6.2, 0.24), m["corrug"], bevel=0.02, segments=1, uv_scale=0.35))
    parts.append(kit.bevel_box("canopy_beam", (0.0, -6.0, 4.66), (23.0, 0.24, 0.18), m["steel"], bevel=0.02, segments=1))
    # Bolted steel moving-target track rails flush at Z = 0.03
    parts.append(kit.bevel_box("rail_1", (-3.0, 6.5, 0.025), (6.8, 0.16, 0.05), m["steel"], bevel=0.008, segments=1))
    parts.append(kit.bevel_box("rail_2", (3.5, 10.5, 0.025), (7.6, 0.16, 0.05), m["steel"], bevel=0.008, segments=1))
    # Ballistic backstop berm & stacked perimeter sandbags + spare drums
    parts.append(kit.bevel_box("berm_wall", (0.0, 22.0, 4.8), (32.0, 4.2, 9.6), m["trim"], bevel=0.22, segments=1, uv_scale=0.2))
    add_sandbag_bunker(parts, "sb_r1", -11.3, 14.5, 2.4, math.pi * 0.5, m["burlap"])
    add_sandbag_bunker(parts, "sb_r2", 11.3, 14.5, 2.4, math.pi * 0.5, m["burlap"])
    add_corrugated_barrier(parts, "bar_r1", -11.4, -2.0, 2.4, math.pi * 0.5, m["corrug"], m["steel"])
    add_corrugated_barrier(parts, "bar_r2", 11.4, -2.0, 2.4, math.pi * 0.5, m["corrug"], m["steel"])
    add_oil_drum(parts, "drum_r1", -11.2, -10.8, 0.0, m["drum"], m["steel"])
    add_oil_drum(parts, "drum_r2", 11.2, -10.8, 0.0, m["drum"], m["steel"])
    bake_and_merge_by_material(parts)
    kit.export_age_glb(out_dir / "shooting-range.glb", skinned=False)

    # ------------------------------------------------------------------
    # 5 & 6. Shooting Range Silhouette Targets (`range-target-{static,moving}.glb`)
    # ------------------------------------------------------------------
    for fname, moving in (("range-target-static.glb", False), ("range-target-moving.glb", True)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        m_steel = mat_from("Tgt_Steel", "gunmetal_worn", rough=0.36, metal=0.88)
        m_board = mat_from("Tgt_Board", "target_moving" if moving else "target_static", rough=0.72, metal=0.04)
        t_parts = [
            kit.bevel_box("PostMain", (0.0, 0.03, 0.78), (0.06, 0.06, 1.56), m_steel, bevel=0.008, segments=1),
            kit.bevel_box("BaseCross", (0.0, 0.0, 0.04), (0.64, 0.42, 0.06), m_steel, bevel=0.01, segments=1),
            kit.bevel_box("TargetBacking", (0.0, -0.015, 1.18), (0.58, 0.024, 0.78), m_steel, bevel=0.006, segments=1),
        ]
        if moving:
            for sx in (-0.24, 0.24):
                for sy in (-0.15, 0.15):
                    t_parts.append(kit.lathe_profile(f"Wheel_{sx}_{sy}", [(0.045, -0.02), (0.045, 0.02)], m_steel, axis="X", location=(sx, sy, 0.045), segments=12))
        # High-contrast 1:1 UV target silhouette face on front (`-Y` / glTF `+Z`)
        board = kit.bevel_box("TargetFace", (0.0, -0.034, 1.18), (0.54, 0.012, 0.72), m_board, bevel=0.003, segments=1)
        # Override TargetFace UVs cleanly to [0, 1] x [0, 1] on the front face!
        me = board.data
        uv_layer = me.uv_layers.active.data
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                u = (co.x / 0.54) + 0.5
                v = (co.z / 0.72) + 0.5
                uv_layer[li].uv = (u, v)
        t_parts.append(board)
        bake_and_merge_by_material(t_parts)
        kit.export_age_glb(out_dir / fname, skinned=False)

    print("PLAN-081: exported 6 AAA Dust2/Shooting Range GLBs into", out_dir)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if ("--blender" in sys.argv and "--" in sys.argv) else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Build AAA Dust2 & Shooting Range textures + static GLBs")
    parser.add_argument("--blender", action="store_true", help="Internal Blender 5.3 mode")
    parser.add_argument("--blender-bin", type=Path, default=DEFAULT_BLENDER)
    parser.add_argument("--tex-dir", type=Path, default=DEFAULT_TEX_DIR)
    parser.add_argument("--stage-tex-dir", type=Path, default=STAGE_TEX_DIR)
    parser.add_argument("--out-dir", type=Path, default=ASSETS_DIR)
    parser.add_argument("--textures-only", action="store_true", help="Only regenerate PBR textures (skip Blender GLB export)")
    args = parser.parse_args(argv)

    if args.blender:
        _blender_main(args.tex_dir, args.out_dir)
        return 0

    prepare_textures(args.stage_tex_dir, args.tex_dir)
    if args.textures_only:
        print("PLAN-083: generated native 1024x1024 stage textures into", args.stage_tex_dir)
        return 0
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
