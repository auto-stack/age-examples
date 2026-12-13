"""Verify generated Blender car and wheel GLBs against Decision 3 hardpoints and AGE admission rules."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.rally.car_specs import CAR_SPECS, CarSpec

WHEEL_HUBS = (
    (0.88, -0.13, 1.32),
    (-0.88, -0.13, 1.32),
    (0.88, -0.13, -1.32),
    (-0.88, -0.13, -1.32),
)
TOTAL_CARS_DIR_MAX_BYTES = 128 * 1024 * 1024
ALLOWED_SEMANTICS = {"POSITION", "NORMAL", "TEXCOORD_0"}
BENIGN_SCENE_EXTENSIONS = {
    "KHR_texture_transform",
    "KHR_materials_ior",
    "KHR_materials_specular",
    "KHR_materials_emissive_strength",
    "KHR_materials_unlit",
}
DEFAULT_BLENDER_CANDIDATES = (
    Path(r"E:\soft\Blender 5.3\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
    Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
)


def find_blender(explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit)
        if p.is_file():
            return p
        raise FileNotFoundError(f"Blender binary not found at --blender {explicit}")
    for candidate in DEFAULT_BLENDER_CANDIDATES:
        if candidate.is_file():
            return candidate
    which = shutil.which("blender")
    if which:
        return Path(which)
    raise FileNotFoundError("Could not locate blender.exe")


def _reject_features(val: object) -> None:
    if isinstance(val, dict):
        for k, v in val.items():
            if k == "extensions":
                if not isinstance(v, dict):
                    raise ValueError("unsupported: invalid glTF extensions object")
                bad = [ext for ext in v if ext not in BENIGN_SCENE_EXTENSIONS]
                if bad:
                    raise ValueError(f"unsupported: glTF extensions {bad}")
            elif k in ("extensionsUsed", "extensionsRequired"):
                if not isinstance(v, list):
                    raise ValueError(f"unsupported: invalid {k}")
                bad = [ext for ext in v if ext not in BENIGN_SCENE_EXTENSIONS]
                if bad:
                    raise ValueError(f"unsupported: {k} {bad}")
            elif k != "extras":
                _reject_features(v)
    elif isinstance(val, list):
        for item in val:
            _reject_features(item)


def parse_glb(path: Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    if len(data) < 28:
        raise ValueError(f"{path.name}: file too small ({len(data)} bytes)")
    magic, version, total_len = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2 or total_len != len(data):
        raise ValueError(f"{path.name}: invalid GLB v2 header")
    json_len, json_type = struct.unpack_from("<II", data, 12)
    if json_len % 4 != 0 or json_type != 0x4E4F534A or 20 + json_len + 8 > len(data):
        raise ValueError(f"{path.name}: invalid JSON chunk")
    jend = 20 + json_len
    bin_len, bin_type = struct.unpack_from("<II", data, jend)
    if bin_len % 4 != 0 or bin_type != 0x004E4942 or jend + 8 + bin_len != len(data):
        raise ValueError(f"{path.name}: invalid BIN chunk")
    doc = json.loads(data[20:jend].decode("utf-8"))
    bin_blob = data[jend + 8 :]
    return doc, bin_blob


def _read_accessor(doc: dict, bin_blob: bytes, idx: int) -> list[tuple[float, ...]]:
    acc = doc["accessors"][idx]
    bv = doc["bufferViews"][acc["bufferView"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    count = acc["count"]
    comp = acc["componentType"]
    acc_type = acc["type"]
    fmt_map = {
        (5126, "VEC3"): ("<3f", 12),
        (5126, "VEC2"): ("<2f", 8),
        (5123, "SCALAR"): ("<H", 2),
        (5125, "SCALAR"): ("<I", 4),
    }
    key = (comp, acc_type)
    if key not in fmt_map:
        raise ValueError(f"unsupported accessor format {key}")
    fmt, elem_size = fmt_map[key]
    stride = bv.get("byteStride", elem_size)
    out = []
    for i in range(count):
        out.append(struct.unpack_from(fmt, bin_blob, offset + i * stride))
    return out


def _compose_mat4(node: dict) -> list[float]:
    if "matrix" in node:
        return list(node["matrix"])
    tx, ty, tz = node.get("translation", (0.0, 0.0, 0.0))
    qx, qy, qz, qw = node.get("rotation", (0.0, 0.0, 0.0, 1.0))
    sx, sy, sz = node.get("scale", (1.0, 1.0, 1.0))
    xx, yy, zz = qx * qx, qy * qy, qz * qz
    xy, xz, yz = qx * qy, qx * qz, qy * qz
    wx, wy, wz = qw * qx, qw * qy, qw * qz
    # Column-major 4x4
    return [
        (1.0 - 2.0 * (yy + zz)) * sx,
        (2.0 * (xy + wz)) * sx,
        (2.0 * (xz - wy)) * sx,
        0.0,
        (2.0 * (xy - wz)) * sy,
        (1.0 - 2.0 * (xx + zz)) * sy,
        (2.0 * (yz + wx)) * sy,
        0.0,
        (2.0 * (xz + wy)) * sz,
        (2.0 * (yz - wx)) * sz,
        (1.0 - 2.0 * (xx + yy)) * sz,
        0.0,
        tx,
        ty,
        tz,
        1.0,
    ]


def _mul_mat4(a: list[float], b: list[float]) -> list[float]:
    out = [0.0] * 16
    for col in range(4):
        for row in range(4):
            out[col * 4 + row] = sum(a[k * 4 + row] * b[col * 4 + k] for k in range(4))
    return out


def _xform_point(m: list[float], p: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = p
    return (
        m[0] * x + m[4] * y + m[8] * z + m[12],
        m[1] * x + m[5] * y + m[9] * z + m[13],
        m[2] * x + m[6] * y + m[10] * z + m[14],
    )


def _mesh_world_matrices(doc: dict) -> dict[int, list[float]]:
    ident = [
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    ]
    nodes = doc.get("nodes", [])
    scenes = doc.get("scenes", [])
    roots = scenes[0].get("nodes", []) if scenes else []
    mesh_mats: dict[int, list[float]] = {}

    def walk(node_idx: int, parent: list[float]) -> None:
        node = nodes[node_idx]
        world = _mul_mat4(parent, _compose_mat4(node))
        if "mesh" in node:
            mesh_mats[node["mesh"]] = world
        for child in node.get("children", ()):
            walk(child, world)

    for root in roots:
        walk(root, ident)
    return mesh_mats


def inspect_glb_common(path: Path, max_primitives: int) -> tuple[list[tuple[float, float, float]], int, int, list[tuple[int, int]]]:
    doc, bin_blob = parse_glb(path)
    if doc.get("asset", {}).get("version") != "2.0":
        raise ValueError(f"{path.name}: glTF asset.version must be 2.0")
    _reject_features(doc)
    for key in ("animations", "skins"):
        val = doc.get(key)
        if val is not None and (not isinstance(val, list) or len(val) > 0):
            raise ValueError(f"{path.name}: unsupported non-empty {key}")
    image_sizes: list[tuple[int, int]] = []
    for idx, img_def in enumerate(doc.get("images") or []):
        bv_idx = img_def.get("bufferView")
        if bv_idx is None:
            raise ValueError(f"{path.name}: image {idx} must be embedded via bufferView")
        bv = doc["bufferViews"][bv_idx]
        off = bv.get("byteOffset", 0)
        ln = bv["byteLength"]
        raw = bin_blob[off : off + ln]
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ("PNG", "JPEG"):
                raise ValueError(f"{path.name}: image {idx} format {im.format} must be PNG or JPEG")
            w, h = im.size
            if w > 2048 or h > 2048:
                raise ValueError(f"{path.name}: image {idx} dimensions {w}x{h} exceed 2048x2048")
            image_sizes.append((w, h))
    buffers = doc.get("buffers", [])
    if len(buffers) != 1 or "uri" in buffers[0]:
        raise ValueError(f"{path.name}: expected 1 embedded buffer without uri")
    scenes = doc.get("scenes", [])
    if len(scenes) != 1:
        raise ValueError(f"{path.name}: expected exactly 1 scene, got {len(scenes)}")
    meshes = doc.get("meshes", [])
    if len(meshes) != 1:
        raise ValueError(f"{path.name}: expected exactly 1 mesh, got {len(meshes)}")
    materials = doc.get("materials", [])
    for idx, mat in enumerate(materials):
        if not str(mat.get("name", "")).strip():
            raise ValueError(f"{path.name}: material {idx} has empty name")

    mesh = meshes[0]
    prims = mesh.get("primitives", [])
    if not prims or len(prims) > max_primitives:
        raise ValueError(f"{path.name}: primitive count {len(prims)} outside 1..{max_primitives}")

    mesh_mats = _mesh_world_matrices(doc)
    world = mesh_mats.get(0)
    if world is None:
        raise ValueError(f"{path.name}: mesh 0 is not referenced by scene nodes")

    verts: list[tuple[float, float, float]] = []
    tris = 0
    for prim in prims:
        attrs = prim.get("attributes", {})
        bad_sem = set(attrs) - ALLOWED_SEMANTICS
        if bad_sem:
            raise ValueError(f"{path.name}: unsupported vertex semantics {sorted(bad_sem)}")
        if "POSITION" not in attrs or "NORMAL" not in attrs or "TEXCOORD_0" not in attrs:
            raise ValueError(f"{path.name}: primitive missing POSITION/NORMAL/TEXCOORD_0")
        pos = _read_accessor(doc, bin_blob, attrs["POSITION"])
        verts.extend(_xform_point(world, p) for p in pos)
        if "indices" in prim:
            ind_acc = doc["accessors"][prim["indices"]]
            if ind_acc["count"] % 3 != 0:
                raise ValueError(f"{path.name}: non-triangle index count {ind_acc['count']}")
            tris += ind_acc["count"] // 3
        else:
            tris += len(pos) // 3
    return verts, tris, len(prims), image_sizes


def verify_car_pair(cars_dir: Path, spec: CarSpec) -> dict:
    body_path = cars_dir / f"{spec.id}.glb"
    wheel_path = cars_dir / f"{spec.id}-wheel.glb"
    if not body_path.is_file():
        raise FileNotFoundError(f"missing car GLB: {body_path}")
    if not wheel_path.is_file():
        raise FileNotFoundError(f"missing wheel GLB: {wheel_path}")

    b_verts, b_tris, b_prims, b_imgs = inspect_glb_common(body_path, max_primitives=16)
    if not (8000 <= b_tris <= 60000):
        raise AssertionError(f"{spec.id}: body tris {b_tris} not in [8000, 60000]")
    if (2048, 2048) not in b_imgs:
        raise AssertionError(f"{spec.id}: expected >=1 embedded 2048x2048 texture, found {b_imgs}")

    xs = [v[0] for v in b_verts]
    ys = [v[1] for v in b_verts]
    zs = [v[2] for v in b_verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    length = max_z - min_z
    half_w = max(abs(min_x), abs(max_x))

    if not (4.10 <= length <= 4.70):
        raise AssertionError(f"{spec.id}: body length {length:.3f} outside [4.10, 4.70]")
    if abs(length - spec.length) > 0.12:
        raise AssertionError(f"{spec.id}: body length {length:.3f} differs from spec {spec.length:.3f}")
    if half_w > 1.025 or half_w < 0.72:
        raise AssertionError(f"{spec.id}: body half-width {half_w:.3f} outside [0.72, 1.025]")
    if max_y > 0.825:
        raise AssertionError(f"{spec.id}: body max_y {max_y:.3f} exceeds 0.825")
    if min_y < -0.425:
        raise AssertionError(f"{spec.id}: body min_y {min_y:.3f} below -0.425")

    arch_violations = 0
    worst_r = 999.0
    for vx, vy, vz in b_verts:
        if 0.74 <= abs(vx) <= 1.02:
            for hx, hy, hz in WHEEL_HUBS:
                if (vx >= 0.0) != (hx >= 0.0):
                    continue
                r = math.hypot(vy - hy, vz - hz)
                if r < worst_r:
                    worst_r = r
                if r < 0.365:
                    arch_violations += 1
    if arch_violations > 0:
        raise AssertionError(
            f"{spec.id}: {arch_violations} body vertices inside wheel arch cylinder (min_r={worst_r:.4f} < 0.365)"
        )

    w_verts, w_tris, w_prims, w_imgs = inspect_glb_common(wheel_path, max_primitives=5)
    if not (1500 <= w_tris <= 16000):
        raise AssertionError(f"{spec.id}-wheel: tris {w_tris} not in [1500, 16000]")
    if not w_imgs:
        raise AssertionError(f"{spec.id}-wheel: expected embedded PBR texture")
    wxs = [v[0] for v in w_verts]
    wys = [v[1] for v in w_verts]
    wzs = [v[2] for v in w_verts]
    w_half_x = max(abs(min(wxs)), abs(max(wxs)))
    if w_half_x > 0.135 or w_half_x < 0.105:
        raise AssertionError(f"{spec.id}-wheel: half width {w_half_x:.4f} outside [0.105, 0.135]")
    w_rad = max(math.hypot(vy, vz) for _, vy, vz in w_verts)
    if not (0.34 <= w_rad <= 0.36):
        raise AssertionError(f"{spec.id}-wheel: radius {w_rad:.4f} outside [0.34, 0.36]")
    cy = 0.5 * (min(wys) + max(wys))
    cz = 0.5 * (min(wzs) + max(wzs))
    if abs(cy) > 0.015 or abs(cz) > 0.015:
        raise AssertionError(f"{spec.id}-wheel: wheel not centered at origin (cy={cy:.4f}, cz={cz:.4f})")

    return {
        "id": spec.id,
        "body_tris": b_tris,
        "body_prims": b_prims,
        "body_bytes": body_path.stat().st_size,
        "body_max_tex": list(max(b_imgs)),
        "length": round(length, 3),
        "half_w": round(half_w, 3),
        "min_y": round(min_y, 3),
        "max_y": round(max_y, 3),
        "arch_min_r": round(worst_r, 4),
        "wheel_tris": w_tris,
        "wheel_prims": w_prims,
        "wheel_bytes": wheel_path.stat().st_size,
        "wheel_max_tex": list(max(w_imgs)),
        "wheel_radius": round(w_rad, 4),
        "wheel_half_x": round(w_half_x, 4),
    }


def verify_studio_glb(studio_path: Path) -> dict:
    s_verts, s_tris, s_prims, _ = inspect_glb_common(studio_path, max_primitives=16)
    size_bytes = studio_path.stat().st_size
    if size_bytes >= 1024 * 1024:
        raise AssertionError(f"{studio_path.name}: size {size_bytes} >= 1 MB")
    xs = [v[0] for v in s_verts]
    ys = [v[1] for v in s_verts]
    zs = [v[2] for v in s_verts]
    min_r = min(min(xs), min(zs))
    max_r = max(max(xs), max(zs))
    if max_r < 3.0 or min_r > -3.0:
        raise AssertionError(f"{studio_path.name}: radius bounds [{min_r:.2f}, {max_r:.2f}] too small for turntable")
    if min(ys) > 0.01 or max(ys) < 4.5:
        raise AssertionError(f"{studio_path.name}: height bounds [{min(ys):.2f}, {max(ys):.2f}] invalid")
    return {
        "file": studio_path.name,
        "tris": s_tris,
        "prims": s_prims,
        "bytes": size_bytes,
        "min_y": round(min(ys), 3),
        "max_y": round(max(ys), 3),
        "max_r": round(max_r, 3),
    }


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_repro(cars_dir: Path, blender_exe: Path, car_id: str = "coral_arrow") -> dict[str, str]:
    repo_root = Path(__file__).resolve().parents[2]
    script = repo_root / "tools" / "rally" / "blender_cars_hd.py"
    if not script.is_file():
        raise FileNotFoundError(f"missing {script}")
    with tempfile.TemporaryDirectory(prefix="rally-car-repro-") as tmp:
        cmd = [
            str(blender_exe),
            "--background",
            "--factory-startup",
            "--python",
            str(script),
            "--",
            "--out",
            tmp,
            "--car",
            car_id,
        ]
        res = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Blender repro failed ({res.returncode}):\n{res.stdout}\n{res.stderr}")
        out_hashes = {}
        for suffix in (".glb", "-wheel.glb"):
            orig = cars_dir / f"{car_id}{suffix}"
            regen = Path(tmp) / f"{car_id}{suffix}"
            h1, h2 = _sha256(orig), _sha256(regen)
            if h1 != h2:
                raise AssertionError(f"non-deterministic GLB for {car_id}{suffix}: {h1} != {h2}")
            out_hashes[f"{car_id}{suffix}"] = h1
        return out_hashes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dir",
        default="showcases/ai-3d-games/arcade_rally_3d/assets/cars",
        help="Directory containing generated car and wheel GLBs",
    )
    parser.add_argument("--studio", default=None, help="Optional path to garage-studio.glb")
    parser.add_argument("--repro", action="store_true", help="Re-export coral_arrow via Blender and verify SHA-256")
    parser.add_argument("--blender", default=None, help="Explicit path to blender.exe")
    args = parser.parse_args()

    cars_dir = Path(args.dir)
    if not cars_dir.is_dir():
        raise FileNotFoundError(f"cars directory does not exist: {cars_dir}")

    results = []
    total_bytes = 0
    for spec in CAR_SPECS:
        info = verify_car_pair(cars_dir, spec)
        results.append(info)
        total_bytes += info["body_bytes"] + info["wheel_bytes"]

    if total_bytes > TOTAL_CARS_DIR_MAX_BYTES:
        raise AssertionError(
            f"total GLB size {total_bytes} bytes exceeds 128 MB budget ({TOTAL_CARS_DIR_MAX_BYTES})"
        )

    studio_path = Path(args.studio) if args.studio else cars_dir.parent / "garage-studio.glb"
    studio_info = verify_studio_glb(studio_path) if studio_path.is_file() else None

    repro_hashes = None
    if args.repro:
        blender_exe = find_blender(args.blender)
        repro_hashes = check_repro(cars_dir, blender_exe)

    summary = {
        "schema": "ag-examples.rally-cars-verify/1",
        "ok": True,
        "count": len(results),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 3),
        "studio": studio_info,
        "cars": results,
        "repro_sha256": repro_hashes,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
