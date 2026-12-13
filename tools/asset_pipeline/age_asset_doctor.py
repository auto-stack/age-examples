#!/usr/bin/env python3
"""AGE Engine GLB Contract & PBR Budget Validator (`age_asset_doctor.py`).

Inspects .glb binary files directly (header JSON + BIN image payloads via Pillow) against
AGE's hard runtime contracts (`autographics-auto-driver/src/authoring/assets.rs` and
`autographics-prototype/src/assets/node_animation.rs`).

Usage:
  python tools/asset_pipeline/age_asset_doctor.py <glb_or_dir> [--profile auto|scene|weapon|character|prop] [--strict-pbr] [--json]
"""

from __future__ import annotations

import argparse
import io
import json
import struct
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image

GLTF_MAGIC = 0x46546C67
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942

# Hard limits mirrored from AGE runtime
MAX_ITEM_RAW_BYTES = 8 * 1024 * 1024
MAX_SCENE_RAW_BYTES = 24 * 1024 * 1024
MAX_ITEM_VERTICES = 65_536
MAX_SCENE_VERTICES = 262_144
MAX_SCENE_INDICES = 786_432
MAX_ITEM_PARTS = 16
MAX_SCENE_PARTS = 64
MAX_STATIC_NODES = 128
MAX_DEFORM_NODES = 512
MAX_SKIN_JOINTS = 128
MAX_MORPH_TARGETS = 8
MAX_ANIM_CLIPS = 16
MAX_ANIM_CHANNELS = 128
MAX_ANIM_SAMPLES = 8192
MAX_IMAGE_SIDE = 2048
MAX_IMAGE_DECODED = 16 * 1024 * 1024

RECOMMENDED_TRIS = {
    "weapon": 24_000,
    "character": 25_000,
    "prop": 10_000,
    "scene": 200_000,
}


@dataclass
class AssetReport:
    path: str
    profile: str
    file_bytes: int = 0
    deformable: bool = False
    nodes: int = 0
    meshes: int = 0
    parts: int = 0
    vertices: int = 0
    indices: int = 0
    triangles: int = 0
    skins: int = 0
    max_skin_joints: int = 0
    max_morph_targets: int = 0
    animation_clips: list[dict[str, Any]] = field(default_factory=list)
    animation_channels: int = 0
    animation_samples: int = 0
    images: list[dict[str, Any]] = field(default_factory=list)
    materials: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def parse_glb(path: Path) -> tuple[dict[str, Any], bytes, int]:
    raw = path.read_bytes()
    if len(raw) < 20:
        raise ValueError(f"{path}: file too small to be valid GLB ({len(raw)} bytes)")
    magic, version, total_len = struct.unpack_from("<III", raw, 0)
    if magic != GLTF_MAGIC or version != 2:
        raise ValueError(f"{path}: invalid GLB header magic=0x{magic:08x} version={version}")
    if total_len > len(raw):
        raise ValueError(f"{path}: truncated GLB (declared {total_len}, got {len(raw)})")

    offset = 12
    json_doc: dict[str, Any] | None = None
    bin_chunk = b""
    while offset + 8 <= total_len:
        chunk_len, chunk_type = struct.unpack_from("<II", raw, offset)
        offset += 8
        payload = raw[offset : offset + chunk_len]
        offset += chunk_len
        if chunk_type == CHUNK_JSON and json_doc is None:
            json_doc = json.loads(payload.decode("utf-8"))
        elif chunk_type == CHUNK_BIN and not bin_chunk:
            bin_chunk = payload

    if json_doc is None:
        raise ValueError(f"{path}: missing GLB JSON chunk")
    return json_doc, bin_chunk, len(raw)


def infer_profile(path: Path) -> str:
    stem = path.stem.lower()
    if any(k in stem for k in ("weapon", "ak", "awp", "deagle", "knife", "grenade", "rifle", "pistol", "arms")):
        return "weapon"
    if any(k in stem for k in ("ct", "terrorist", "swat", "character", "police", "bot", "humanoid", "deer")):
        return "character"
    if any(k in stem for k in ("dust2", "arena", "range", "citadel", "foundry", "bastion", "scene", "level")):
        return "scene"
    return "prop"


def _accessor_count(doc: dict[str, Any], idx: int | None) -> int:
    if idx is None:
        return 0
    accs = doc.get("accessors", [])
    if 0 <= idx < len(accs):
        return int(accs[idx].get("count", 0))
    return 0


def _read_f32_minmax(doc: dict[str, Any], bin_chunk: bytes, idx: int | None) -> tuple[float, float] | None:
    if idx is None:
        return None
    accs = doc.get("accessors", [])
    bvs = doc.get("bufferViews", [])
    if not (0 <= idx < len(accs)):
        return None
    acc = accs[idx]
    if "min" in acc and "max" in acc and acc["min"] and acc["max"]:
        return float(acc["min"][0]), float(acc["max"][0])
    bv_idx = acc.get("bufferView")
    if bv_idx is None or not (0 <= bv_idx < len(bvs)):
        return None
    bv = bvs[bv_idx]
    offset = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
    count = int(acc.get("count", 0))
    if acc.get("componentType") != 5126 or count <= 0:
        return None
    stride = int(bv.get("byteStride", 4))
    vals = []
    for i in range(count):
        pos = offset + i * stride
        if pos + 4 <= len(bin_chunk):
            vals.append(struct.unpack_from("<f", bin_chunk, pos)[0])
    return (min(vals), max(vals)) if vals else None


def inspect_glb(path: Path, profile: str = "auto", strict_pbr: bool = False) -> AssetReport:
    if profile == "auto":
        profile = infer_profile(path)
    report = AssetReport(path=str(path), profile=profile)
    try:
        doc, bin_chunk, file_bytes = parse_glb(path)
    except Exception as exc:  # noqa: BLE001
        report.errors.append(str(exc))
        return report

    report.file_bytes = file_bytes
    is_scene = profile == "scene"

    nodes = doc.get("nodes", [])
    meshes = doc.get("meshes", [])
    skins = doc.get("skins", [])
    anims = doc.get("animations", [])
    images = doc.get("images", [])
    materials = doc.get("materials", [])
    buffer_views = doc.get("bufferViews", [])

    report.nodes = len(nodes)
    report.meshes = len(meshes)
    report.skins = len(skins)
    report.deformable = bool(skins) or any("skin" in n for n in nodes) or any(
        "targets" in prim for m in meshes for prim in m.get("primitives", [])
    )

    # Size & node budget checks
    max_raw = MAX_SCENE_RAW_BYTES if is_scene else MAX_ITEM_RAW_BYTES
    if file_bytes > max_raw:
        report.errors.append(f"file size {file_bytes / (1024*1024):.2f} MiB exceeds {max_raw // (1024*1024)} MiB ({profile})")

    max_nodes = MAX_DEFORM_NODES if report.deformable else MAX_STATIC_NODES
    if report.nodes > max_nodes:
        report.errors.append(f"nodes={report.nodes} exceeds {max_nodes} ({'deformable' if report.deformable else 'static'})")

    # Mesh / primitive / attribute checks
    max_parts = MAX_SCENE_PARTS if is_scene else MAX_ITEM_PARTS
    max_verts = MAX_SCENE_VERTICES if is_scene else MAX_ITEM_VERTICES
    for m_idx, mesh in enumerate(meshes):
        for p_idx, prim in enumerate(mesh.get("primitives", [])):
            report.parts += 1
            attrs = prim.get("attributes", {})
            pos_count = _accessor_count(doc, attrs.get("POSITION"))
            norm_count = _accessor_count(doc, attrs.get("NORMAL"))
            uv_count = _accessor_count(doc, attrs.get("TEXCOORD_0"))
            if pos_count == 0:
                report.errors.append(f"mesh[{m_idx}].prim[{p_idx}] missing POSITION")
            if norm_count != pos_count:
                report.errors.append(f"mesh[{m_idx}].prim[{p_idx}] NORMAL count {norm_count} != POSITION count {pos_count}")
            if "TEXCOORD_0" not in attrs:
                msg = f"mesh[{m_idx}].prim[{p_idx}] has no TEXCOORD_0 (needed for PBR maps)"
                (report.errors if strict_pbr else report.warnings).append(msg)
            elif uv_count != pos_count:
                report.errors.append(f"mesh[{m_idx}].prim[{p_idx}] TEXCOORD_0 count {uv_count} != POSITION {pos_count}")

            idx_acc = prim.get("indices")
            idx_count = _accessor_count(doc, idx_acc) if idx_acc is not None else pos_count
            if idx_count % 3 != 0:
                report.errors.append(f"mesh[{m_idx}].prim[{p_idx}] index count {idx_count} is not divisible by 3")
            report.vertices += pos_count
            report.indices += idx_count
            report.triangles += idx_count // 3

            targets = prim.get("targets", [])
            report.max_morph_targets = max(report.max_morph_targets, len(targets))
            if len(targets) > MAX_MORPH_TARGETS:
                report.errors.append(f"mesh[{m_idx}].prim[{p_idx}] morph targets={len(targets)} > {MAX_MORPH_TARGETS}")

    if report.parts > max_parts:
        report.errors.append(f"primitive parts={report.parts} exceeds {max_parts} ({profile})")
    if report.vertices > max_verts:
        report.errors.append(f"vertices={report.vertices} exceeds {max_verts} ({profile})")
    if report.indices > MAX_SCENE_INDICES:
        report.errors.append(f"indices={report.indices} exceeds {MAX_SCENE_INDICES}")

    rec_tris = RECOMMENDED_TRIS.get(profile, 24_000)
    if report.triangles > rec_tris:
        report.warnings.append(f"triangles={report.triangles} exceeds recommended {rec_tris} for '{profile}' (consider LOD)")

    # Skins check
    for s_idx, skin in enumerate(skins):
        j_count = len(skin.get("joints", []))
        report.max_skin_joints = max(report.max_skin_joints, j_count)
        if not (1 <= j_count <= MAX_SKIN_JOINTS):
            report.errors.append(f"skin[{s_idx}] joints={j_count} outside [1, {MAX_SKIN_JOINTS}]")
    skinned_mesh_indices = {n["mesh"] for n in nodes if "skin" in n and "mesh" in n}
    for m_idx in skinned_mesh_indices:
        for p_idx, prim in enumerate(meshes[m_idx].get("primitives", [])):
            attrs = prim.get("attributes", {})
            if "JOINTS_0" not in attrs or "WEIGHTS_0" not in attrs:
                report.errors.append(f"skinned mesh[{m_idx}].prim[{p_idx}] missing JOINTS_0/WEIGHTS_0")
            if "JOINTS_1" in attrs or "WEIGHTS_1" in attrs:
                report.warnings.append(f"skinned mesh[{m_idx}].prim[{p_idx}] has >4 bone weights (JOINTS_1 ignored by AGE GPU skinning)")

    # Animations check
    if len(anims) > MAX_ANIM_CLIPS:
        report.errors.append(f"animation clips={len(anims)} exceeds {MAX_ANIM_CLIPS}")
    for a_idx, anim in enumerate(anims):
        channels = anim.get("channels", [])
        samplers = anim.get("samplers", [])
        report.animation_channels += len(channels)
        clip_samples = 0
        max_time = 0.0
        for s in samplers:
            in_acc = s.get("input")
            cnt = _accessor_count(doc, in_acc)
            clip_samples += cnt
            mm = _read_f32_minmax(doc, bin_chunk, in_acc)
            if mm is not None:
                max_time = max(max_time, mm[1])
        report.animation_samples += clip_samples
        report.animation_clips.append({
            "name": anim.get("name") or f"clip_{a_idx}",
            "channels": len(channels),
            "samples": clip_samples,
            "duration_s": round(max_time, 3),
        })
    if report.animation_channels > MAX_ANIM_CHANNELS:
        report.errors.append(f"total animation channels={report.animation_channels} exceeds {MAX_ANIM_CHANNELS}")
    if report.animation_samples > MAX_ANIM_SAMPLES:
        report.errors.append(f"total animation samples={report.animation_samples} exceeds {MAX_ANIM_SAMPLES}")

    # Embedded image inspection
    for i_idx, img in enumerate(images):
        bv_idx = img.get("bufferView")
        if bv_idx is None:
            uri = img.get("uri", "")
            report.errors.append(f"image[{i_idx}] uses external URI {uri!r}; AGE requires embedded GLB images")
            continue
        if not (0 <= bv_idx < len(buffer_views)):
            report.errors.append(f"image[{i_idx}] invalid bufferView {bv_idx}")
            continue
        bv = buffer_views[bv_idx]
        off = int(bv.get("byteOffset", 0))
        ln = int(bv.get("byteLength", 0))
        img_bytes = bin_chunk[off : off + ln]
        try:
            with Image.open(io.BytesIO(img_bytes)) as im:
                w, h = im.size
        except Exception as exc:  # noqa: BLE001
            report.errors.append(f"image[{i_idx}] failed PIL decode: {exc}")
            continue
        decoded = w * h * 4
        if w > MAX_IMAGE_SIDE or h > MAX_IMAGE_SIDE:
            report.errors.append(f"image[{i_idx}] size {w}x{h} exceeds MAX_IMAGE_SIDE={MAX_IMAGE_SIDE}")
        if decoded > MAX_IMAGE_DECODED:
            report.errors.append(f"image[{i_idx}] decoded RGBA {decoded} exceeds {MAX_IMAGE_DECODED}")
        report.images.append({
            "index": i_idx,
            "name": img.get("name") or f"img_{i_idx}",
            "width": w,
            "height": h,
            "bytes": ln,
        })

    # Material PBR channel check
    for m_idx, mat in enumerate(materials):
        pbr = mat.get("pbrMetallicRoughness", {})
        has_alb = "baseColorTexture" in pbr
        has_mr = "metallicRoughnessTexture" in pbr
        has_nrm = "normalTexture" in mat
        has_ems = "emissiveTexture" in mat
        has_occ = "occlusionTexture" in mat
        info = {
            "name": mat.get("name") or f"mat_{m_idx}",
            "baseColor": has_alb,
            "normal": has_nrm,
            "metallicRoughness": has_mr,
            "occlusion": has_occ,
            "emissive": has_ems,
        }
        report.materials.append(info)
        if not (has_alb and (has_nrm or has_mr)):
            msg = f"material[{m_idx}] ({info['name']}) missing PBR textures (alb={has_alb}, nrm={has_nrm}, mr={has_mr})"
            (report.errors if strict_pbr else report.warnings).append(msg)

    return report


def format_report(r: AssetReport) -> str:
    status = "PASS" if r.ok else "FAIL"
    lines = [
        f"[{status}] {r.path} (profile={r.profile}, deformable={r.deformable})",
        f"  size={r.file_bytes / 1024:.1f} KiB | parts={r.parts} | verts={r.vertices} | tris={r.triangles} | nodes={r.nodes}",
    ]
    if r.skins or r.animation_clips:
        clips_str = ", ".join(f"{c['name']}({c['duration_s']}s/{c['samples']}k)" for c in r.animation_clips) or "none"
        lines.append(
            f"  skins={r.skins} (max_joints={r.max_skin_joints}) | clips=[{clips_str}] | ch={r.animation_channels}/{MAX_ANIM_CHANNELS} | samples={r.animation_samples}/{MAX_ANIM_SAMPLES}"
        )
    if r.images:
        imgs = ", ".join(f"{im['name']}({im['width']}x{im['height']})" for im in r.images)
        lines.append(f"  images({len(r.images)}): {imgs}")
    if r.materials:
        mats = ", ".join(
            f"{m['name']}[A:{int(m['baseColor'])} N:{int(m['normal'])} MR:{int(m['metallicRoughness'])}]"
            for m in r.materials
        )
        lines.append(f"  materials({len(r.materials)}): {mats}")
    for w in r.warnings:
        lines.append(f"  WARN : {w}")
    for e in r.errors:
        lines.append(f"  ERROR: {e}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate GLB files against AGE Engine limits & PBR standards")
    parser.add_argument("target", type=Path, help="Path to a .glb file or directory of .glb files")
    parser.add_argument("--profile", choices=["auto", "scene", "weapon", "character", "prop"], default="auto")
    parser.add_argument("--strict-pbr", action="store_true", help="Fail if any material lacks Albedo + Normal/ORM textures")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    paths = sorted(args.target.rglob("*.glb")) if args.target.is_dir() else [args.target]
    if not paths:
        print(f"No .glb files found in {args.target}", file=sys.stderr)
        return 1

    reports = [inspect_glb(p, profile=args.profile, strict_pbr=args.strict_pbr) for p in paths]
    if args.json:
        print(json.dumps([asdict(r) for r in reports], indent=2))
    else:
        for r in reports:
            print(format_report(r))

    return 0 if all(r.ok for r in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
