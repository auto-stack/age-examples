"""Low-level triangle mesh builders, procedural/baked PBR maps, and GLB serialization."""

from __future__ import annotations

import io
import math
import struct
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
TRACKS_PBR_DIR = REPO_ROOT / "showcases" / "ai-3d-games" / "arcade_rally_3d" / "assets" / "tracks_pbr"


def _pil_to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _tile_map(path: Path, width: int, height: int, repeats: int, resample) -> np.ndarray:
    sub_w = max(32, width // repeats)
    sub_h = max(32, height // repeats)
    sub = np.asarray(Image.open(path).convert("RGB").resize((sub_w, sub_h), resample), dtype=np.float32)
    tiled = np.tile(sub, (repeats, repeats, 1))
    return tiled[:height, :width]


def tarmac_pbr_maps(
    width: int = 512,
    height: int = 512,
    stripe_rgb=(242, 194, 58),
    wet_factor: float = 0.0,
) -> tuple[bytes, bytes, bytes]:
    """Composite crisp motorsport tarmac markings over fine-tiled GPU-baked `asphalt_wet` PBR maps."""
    p_alb = TRACKS_PBR_DIR / "asphalt_albedo.jpg"
    p_nrm = TRACKS_PBR_DIR / "asphalt_normal.png"
    p_orm = TRACKS_PBR_DIR / "asphalt_orm.png"

    if p_alb.is_file() and p_nrm.is_file() and p_orm.is_file():
        alb = _tile_map(p_alb, width, height, 4, Image.Resampling.LANCZOS)
        nrm_arr = _tile_map(p_nrm, width, height, 4, Image.Resampling.BILINEAR)
        orm = _tile_map(p_orm, width, height, 4, Image.Resampling.BILINEAR)
        # Convert Voronoi aggregate into subtle dark motorsport tarmac micro-grain (no giant pale puddles)
        mean_luma = float(np.mean(alb))
        alb = np.clip((alb - mean_luma) * 0.42 + 46.0, 26.0, 82.0)
        nrm_arr[:, :, 0] = np.clip((nrm_arr[:, :, 0] - 128.0) * 0.55 + 128.0, 64.0, 192.0)
        nrm_arr[:, :, 1] = np.clip((nrm_arr[:, :, 1] - 128.0) * 0.55 + 128.0, 64.0, 192.0)
        nrm_img = Image.fromarray(np.clip(nrm_arr, 0, 255).astype(np.uint8), mode="RGB")
        orm[:, :, 1] = np.clip(orm[:, :, 1] * 0.65 + 78.0, 110.0, 225.0)
    else:
        alb = np.full((height, width, 3), (48.0, 52.0, 58.0), dtype=np.float32)
        nrm_img = Image.new("RGB", (width, height), (128, 128, 255))
        orm = np.full((height, width, 3), (220.0, 200.0, 12.0), dtype=np.float32)

    yy, xx = np.mgrid[0:height, 0:width]
    u = xx / float(max(1, width - 1))

    # Rubberized dual racing-line tire grooves & slight sheen polish
    groove = np.maximum(
        np.exp(-((u - 0.30) / 0.11) ** 2),
        np.exp(-((u - 0.70) / 0.11) ** 2),
    )
    alb = np.clip(alb - (10.0 * groove)[:, :, None], 18.0, 255.0)
    orm[:, :, 1] = np.clip(orm[:, :, 1] * (1.0 - 0.24 * wet_factor) - 20.0 * groove, 34.0, 240.0)

    # Crisp white shoulder track limits + subtle red/white outer warning dashes
    shoulder = ((u >= 0.025) & (u <= 0.050)) | ((u >= 0.950) & (u <= 0.975))
    edge_band = ((u >= 0.008) & (u < 0.025)) | ((u > 0.975) & (u <= 0.992))
    dash_y = ((yy // 64) % 2) == 0
    center_dash = (u >= 0.491) & (u <= 0.509) & (((yy // 48) % 2) == 0)

    alb[shoulder] = (232.0, 236.0, 242.0)
    alb[edge_band & dash_y] = (196.0, 72.0, 64.0)
    alb[edge_band & (~dash_y)] = (232.0, 236.0, 240.0)
    alb[center_dash] = tuple(float(c) for c in stripe_rgb)
    # Paint stripes are slightly smoother than aggregate asphalt
    paint_mask = shoulder | edge_band | center_dash
    orm[paint_mask, 1] = 115.0

    alb_bytes = _pil_to_png_bytes(Image.fromarray(np.clip(alb, 0, 255).astype(np.uint8), mode="RGB"))
    nrm_bytes = _pil_to_png_bytes(nrm_img)
    orm_bytes = _pil_to_png_bytes(Image.fromarray(np.clip(orm, 0, 255).astype(np.uint8), mode="RGB"))
    return alb_bytes, nrm_bytes, orm_bytes


def concrete_pbr_maps(width: int = 512, height: int = 512) -> tuple[bytes, bytes, bytes]:
    """Load GPU-baked `weathered_concrete` PBR maps with 2x2 architectural tiling."""
    p_alb = TRACKS_PBR_DIR / "concrete_albedo.jpg"
    p_nrm = TRACKS_PBR_DIR / "concrete_normal.png"
    p_orm = TRACKS_PBR_DIR / "concrete_orm.png"
    if p_alb.is_file() and p_nrm.is_file() and p_orm.is_file():
        alb = Image.fromarray(np.clip(_tile_map(p_alb, width, height, 2, Image.Resampling.LANCZOS), 0, 255).astype(np.uint8), mode="RGB")
        nrm = Image.fromarray(np.clip(_tile_map(p_nrm, width, height, 2, Image.Resampling.BILINEAR), 0, 255).astype(np.uint8), mode="RGB")
        orm = Image.fromarray(np.clip(_tile_map(p_orm, width, height, 2, Image.Resampling.BILINEAR), 0, 255).astype(np.uint8), mode="RGB")
    else:
        alb = Image.new("RGB", (width, height), (196, 200, 204))
        nrm = Image.new("RGB", (width, height), (128, 128, 255))
        orm = Image.new("RGB", (width, height), (235, 210, 12))
    return _pil_to_png_bytes(alb), _pil_to_png_bytes(nrm), _pil_to_png_bytes(orm)

def encode_opaque_png(width: int, height: int, pixel_fn) -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))

    rows = b"".join(
        b"\0" + bytes(c for x in range(width) for c in (*pixel_fn(x, y), 255))
        for y in range(height)
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, 6))
        + chunk(b"IEND", b"")
    )


def tarmac_texture_png(width: int = 512, height: int = 512, stripe_rgb=(242, 194, 58)) -> bytes:
    def px(x: int, y: int):
        u = x / (width - 1)
        grain = ((x * 97 ^ y * 173 ^ x * y * 19) % 18) - 9
        g1 = math.exp(-((u - 0.30) / 0.11) ** 2)
        g2 = math.exp(-((u - 0.70) / 0.11) ** 2)
        groove = round(10 * max(g1, g2))
        base = 52 + grain - groove

        if 0.025 <= u <= 0.050 or 0.950 <= u <= 0.975:
            return (234, 238, 244)
        if 0.008 <= u < 0.025 or 0.975 < u <= 0.992:
            return (195, 72, 64) if (y // 64) % 2 == 0 else (232, 236, 240)
        if 0.491 <= u <= 0.509 and (y // 48) % 2 == 0:
            return stripe_rgb
        return (
            max(18, min(255, base)),
            max(20, min(255, base + 4)),
            max(24, min(255, base + 10)),
        )

    return encode_opaque_png(width, height, px)


def gantry_banner_png(width: int = 512, height: int = 128, accent_rgb=(64, 220, 245)) -> bytes:
    def px(x: int, y: int):
        u = x / (width - 1)
        v = y / (height - 1)
        if v < 0.16 or v > 0.84:
            sq = ((x // 16) + (y // 16)) % 2
            return (245, 249, 252) if sq == 0 else (24, 34, 52)
        if u < 0.22 or u > 0.78:
            stripe = int((u * 18 + v * 3)) % 3
            return ((238, 72, 56), accent_rgb, (248, 202, 68))[stripe]
        if 0.42 <= v <= 0.58 and (x // 8) % 3 != 0:
            return accent_rgb
        return (18, 28, 44)

    return encode_opaque_png(width, height, px)


class MeshPart:
    """Indexed triangle mesh supporting either flat or smooth vertex normals + UVs."""

    def __init__(self, material_idx: int):
        self.material = material_idx
        self.positions: list[tuple[float, float, float]] = []
        self.normals: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.indices: list[int] = []

    def add_smooth_grid(self, grid_pts, grid_uvs=None, closed_u: bool = False, closed_v: bool = False, flip: bool = False):
        """Add a UV vertex grid with smooth averaged normals across shared vertices."""
        rows = len(grid_pts)
        cols = len(grid_pts[0])
        base_idx = len(self.positions)
        acc_n = [[0.0, 0.0, 0.0] for _ in range(rows * cols)]
        tris = []

        def tri_n(a, b, c):
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)

        r_limit = rows if closed_u else rows - 1
        c_limit = cols if closed_v else cols - 1
        for r in range(r_limit):
            r1 = (r + 1) % rows
            for c in range(c_limit):
                c1 = (c + 1) % cols
                i00 = r * cols + c
                i10 = r1 * cols + c
                i01 = r * cols + c1
                i11 = r1 * cols + c1
                p00 = grid_pts[r][c]
                p10 = grid_pts[r1][c]
                p01 = grid_pts[r][c1]
                p11 = grid_pts[r1][c1]
                pair = ((i00, i01, i10), (i01, i11, i10)) if flip else ((i00, i10, i01), (i01, i10, i11))
                pts_map = {i00: p00, i10: p10, i01: p01, i11: p11}
                for ia, ib, ic in pair:
                    nx, ny, nz = tri_n(pts_map[ia], pts_map[ib], pts_map[ic])
                    for idx in (ia, ib, ic):
                        acc_n[idx][0] += nx
                        acc_n[idx][1] += ny
                        acc_n[idx][2] += nz
                    tris.append((base_idx + ia, base_idx + ib, base_idx + ic))

        for r in range(rows):
            for c in range(cols):
                idx = r * cols + c
                self.positions.append(grid_pts[r][c])
                nx, ny, nz = acc_n[idx]
                ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                if ln < 1e-8:
                    self.normals.append((0.0, 1.0, 0.0))
                else:
                    self.normals.append((nx / ln, ny / ln, nz / ln))
                if grid_uvs is not None:
                    self.uvs.append(grid_uvs[r][c])
                else:
                    self.uvs.append((0.0, 0.0))
        for ia, ib, ic in tris:
            self.indices.extend((ia, ib, ic))

    def add_flat_tri(self, a, b, c, uv=(0.0, 0.0)):
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-8:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.positions)
        for pt in (a, b, c):
            self.positions.append(pt)
            self.normals.append(n)
            self.uvs.append(uv)
        self.indices.extend((base, base + 1, base + 2))

    def add_flat_quad(self, a, b, c, d, uv=(0.0, 0.0), uvs=None):
        """Flat-shaded quad (a -> b -> c -> d CCW)."""
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-8:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.positions)
        quad_uvs = uvs if uvs is not None else [uv, uv, uv, uv]
        for pt, tex in zip((a, b, c, d), quad_uvs):
            self.positions.append(pt)
            self.normals.append(n)
            self.uvs.append(tex)
        self.indices.extend((base, base + 1, base + 2, base, base + 2, base + 3))

    def add_oriented_prism(self, o, vx, vy, vz, hw, hh, hd):
        """Add an oriented box around origin `o` with local basis axes `(vx, vy, vz)` and half-extents `(hw, hh, hd)`."""
        pts = []
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    pts.append((
                        o[0] + vx[0] * sx * hw + vy[0] * sy * hh + vz[0] * sz * hd,
                        o[1] + vx[1] * sx * hw + vy[1] * sy * hh + vz[1] * sz * hd,
                        o[2] + vx[2] * sx * hw + vy[2] * sy * hh + vz[2] * sz * hd,
                    ))
        for i0, i1, i2, i3 in (
            (0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4),
            (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6),
        ):
            self.add_flat_quad(pts[i0], pts[i1], pts[i2], pts[i3])

    def add_flat_box(self, center, size, rx=0.0, ry=0.0, rz=0.0):
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        crx, srx = math.cos(rx), math.sin(rx)
        cry, sry = math.cos(ry), math.sin(ry)
        crz, srz = math.cos(rz), math.sin(rz)

        def xform(x, y, z):
            y1, z1 = y * crx - z * srx, y * srx + z * crx
            x2, z2 = x * cry + z1 * sry, -x * sry + z1 * cry
            x3, y3 = x2 * crz - y1 * srz, x2 * srz + y1 * crz
            return (cx + x3, cy + y3, cz + z2)

        pts = [
            xform(sx * hx, sy * hy, sz * hz)
            for sx, sy, sz in (
                (-1, -1, -1), (1, -1, -1), (-1, 1, -1), (1, 1, -1),
                (-1, -1, 1), (1, -1, 1), (-1, 1, 1), (1, 1, 1),
            )
        ]
        for i0, i1, i2, i3 in (
            (0, 2, 3, 1), (4, 5, 7, 6), (0, 4, 6, 2),
            (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3),
        ):
            self.add_flat_quad(pts[i0], pts[i1], pts[i2], pts[i3])

    def add_tube_segment(self, p0, p1, r0, r1, sides=12):
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        if ln < 1e-6:
            return
        tx, ty, tz = dx / ln, dy / ln, dz / ln
        up = (0.0, 1.0, 0.0) if abs(ty) < 0.92 else (1.0, 0.0, 0.0)
        bx = up[1] * tz - up[2] * ty
        by = up[2] * tx - up[0] * tz
        bz = up[0] * ty - up[1] * tx
        bl = math.sqrt(bx * bx + by * by + bz * bz) + 1e-8
        u = (bx / bl, by / bl, bz / bl)
        v = (ty * u[2] - tz * u[1], tz * u[0] - tx * u[2], tx * u[1] - ty * u[0])
        ring0, ring1 = [], []
        for s in range(sides):
            ang = math.tau * s / sides
            ca, sa = math.cos(ang), math.sin(ang)
            off = (u[0] * ca + v[0] * sa, u[1] * ca + v[1] * sa, u[2] * ca + v[2] * sa)
            ring0.append((p0[0] + off[0] * r0, p0[1] + off[1] * r0, p0[2] + off[2] * r0))
            ring1.append((p1[0] + off[0] * r1, p1[1] + off[1] * r1, p1[2] + off[2] * r1))
        self.add_smooth_grid([ring0, ring1], closed_u=False, closed_v=True, flip=True)


def dump_parts_glb(glb_cls, mesh_name: str, parts: list[MeshPart], materials_meta: list[dict], embedded_pngs=None) -> bytes:
    """Serialize MeshParts + materials (+ optional embedded opaque PNG images) to GLB."""
    glb = glb_cls()
    primitives = []
    for part in parts:
        if not part.indices:
            continue
        pos_acc = glb.rows(part.positions, "f", "VEC3", 5126, bounds=True)
        nrm_acc = glb.rows(part.normals, "f", "VEC3", 5126)
        uv_acc = glb.rows(part.uvs, "f", "VEC2", 5126)
        max_idx = len(part.positions) - 1
        use_u32 = max_idx > 65535
        idx_acc = glb.rows([(i,) for i in part.indices], "I" if use_u32 else "H", "SCALAR", 5125 if use_u32 else 5123)
        primitives.append({
            "attributes": {
                "POSITION": pos_acc,
                "NORMAL": nrm_acc,
                "TEXCOORD_0": uv_acc,
            },
            "indices": idx_acc,
            "material": part.material,
        })

    assert len(primitives) <= 16, f"{mesh_name}: primitive count {len(primitives)} exceeds GLB budget 16"
    doc: dict = {
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": mesh_name, "mesh": 0}],
        "meshes": [{"name": mesh_name, "primitives": primitives}],
        "materials": materials_meta,
    }
    if embedded_pngs:
        images = []
        textures = []
        for png_bytes in embedded_pngs:
            glb.binary.extend(bytes((-len(glb.binary)) % 4))
            offset = len(glb.binary)
            glb.binary.extend(png_bytes)
            glb.views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(png_bytes)})
            images.append({"bufferView": len(glb.views) - 1, "mimeType": "image/png"})
            textures.append({"sampler": 0, "source": len(images) - 1})
        doc["samplers"] = [{"magFilter": 9729, "minFilter": 9729, "wrapS": 10497, "wrapT": 10497}]
        doc["images"] = images
        doc["textures"] = textures
    return glb.dump(doc)

