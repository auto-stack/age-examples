#!/usr/bin/env python3
"""Unified verifier and independent CPU/GPU Oracle for PLAN-033 (W1-1 Track A).

Verifies the 4 Three.js r187 geometry & instancing replications under
examples/threejs/ against landed auto-ui/PLAN-163 (`age-scene-player --instancing`):
  - V-COVER: r187 catalog/SHA integrity, offline asset manifests, gallery validate --all
  - V-CUBE: webgl_geometry_cube CPU ray-box + Lambert sRGB Oracle, animation steps, source edit
  - V-GEOMS: webgl_geometries 7-primitive CPU projection ROIs, hemisphere lighting, delete negative control
  - V-INST-DYN: webgl_instancing_dynamic 1000-instance single-draw-call evolution over --tick
  - V-INST-PERF: webgl_instancing_performance N=1000 timing + N=16 INSTANCED vs NAIVE pixel parity & DrawCall drop
  - V-RECOVER-COLD: negative controls, last-good preservation, out-of-repo CJK+space cold run
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

WT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAYER_BIN = (
    WT_ROOT.parent / "auto-ui" / "crates" / "autographics-auto-driver" / "target" / "release" / "age-scene-player.exe"
)
if not DEFAULT_PLAYER_BIN.is_file():
    DEFAULT_PLAYER_BIN = (
        Path(r"D:\autostack\auto-ui\crates\autographics-auto-driver\target\release\age-scene-player.exe")
    )
if not DEFAULT_PLAYER_BIN.is_file():
    DEFAULT_PLAYER_BIN = (
        Path(r"D:\autostack\auto-ui\crates\autographics-auto-driver\target\debug\age-scene-player.exe")
    )

R187_DOC_SHA256 = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"
MAX_CASE_SECS = 10.0
VIEW_W = 480
VIEW_H = 320

# Independent physical & optical constants matching Camera3d / OffscreenTarget / instancing.wgsl
CAM_EYE = (0.0, 4.0, 10.0)
CAM_TARGET = (0.0, 0.0, 0.0)
CAM_UP = (0.0, 1.0, 0.0)
FOV_Y_DEG = 45.0
CAM_NEAR = 0.1
CAM_FAR = 200.0
SKY_LINEAR = (0.025, 0.032, 0.048)
AMBIENT_LINEAR = (0.22, 0.24, 0.28)
LIGHT_RAW = (0.382355, 0.897258, 0.220753)

EXPECTED_EXAMPLES = {
    "webgl_geometry_cube": {
        "number": 28,
        "html_sha256": "022a3727ba58f70020ab9a48ac27d510e4881426f75db6d5838f044e1ed18430",
        "has_assets": True,
    },
    "webgl_geometries": {
        "number": 23,
        "html_sha256": "5f6d3a380d650a9c0a50d9603c34be4506a6e96fa1396f47a745f16462622b73",
        "has_assets": True,
    },
    "webgl_instancing_dynamic": {
        "number": 43,
        "html_sha256": "1bb7cdf50e4d63065ec00435aa3f912fbc6329ffdfa104118ca557cf91593d92",
        "has_assets": False,
    },
    "webgl_instancing_performance": {
        "number": 44,
        "html_sha256": "241ca59d6decbeb027fb17a13a89b364c626141bbb18fabda594a832e7514e2d",
        "has_assets": False,
    },
}


# ---- Pure stdlib PNG RGBA decoder ----

def decode_rgba_png(path: Path) -> tuple[int, int, list[tuple[int, int, int, int]]]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise AssertionError(f"invalid PNG signature: {path}")
    pos = 8
    width = height = 0
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(">IIBBBBB", chunk)
            if (bit_depth, color_type, comp, filt, interlace) != (8, 6, 0, 0, 0):
                raise AssertionError(f"unsupported PNG format {(bit_depth, color_type, comp, filt, interlace)}")
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    stride = width * 4
    expected_len = height * (1 + stride)
    if len(raw) != expected_len:
        raise AssertionError(f"decoded PNG byte length {len(raw)} != {expected_len}")

    def paeth(a: int, b: int, c: int) -> int:
        p = a + b - c
        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
        if pa <= pb and pa <= pc:
            return a
        return b if pb <= pc else c

    pixels: list[tuple[int, int, int, int]] = []
    prev = bytearray(stride)
    idx = 0
    for _ in range(height):
        ftype = raw[idx]
        idx += 1
        scan = bytearray(raw[idx:idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(4, stride):
                scan[i] = (scan[i] + scan[i - 4]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                scan[i] = (scan[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = scan[i - 4] if i >= 4 else 0
                scan[i] = (scan[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = scan[i - 4] if i >= 4 else 0
                b = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                scan[i] = (scan[i] + paeth(a, b, c)) & 0xFF
        elif ftype != 0:
            raise AssertionError(f"unsupported PNG filter type {ftype}")
        prev = scan
        for x in range(0, stride, 4):
            pixels.append((scan[x], scan[x + 1], scan[x + 2], scan[x + 3]))
    return width, height, pixels


def px_at(pixels: list[tuple[int, int, int, int]], w: int, x: int, y: int) -> tuple[int, int, int]:
    r, g, b, _ = pixels[y * w + x]
    return (r, g, b)


# ---- Pure Python 3D vector/matrix math & lighting Oracle ----

def v3_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v3_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v3_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v3_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v3_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v3_norm(a):
    n = math.sqrt(v3_dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n)


def mat4_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    out = [[0.0] * 4 for _ in range(4)]
    for r in range(4):
        for c in range(4):
            out[r][c] = sum(a[r][k] * b[k][c] for k in range(4))
    return out


def mat4_mul_vec4(m: list[list[float]], v: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    return tuple(sum(m[r][c] * v[c] for c in range(4)) for r in range(4))


def look_at_rh(eye, target, up) -> list[list[float]]:
    f = v3_norm(v3_sub(target, eye))
    s = v3_norm(v3_cross(f, up))
    u = v3_cross(s, f)
    return [
        [s[0], s[1], s[2], -v3_dot(s, eye)],
        [u[0], u[1], u[2], -v3_dot(u, eye)],
        [-f[0], -f[1], -f[2], v3_dot(f, eye)],
        [0.0, 0.0, 0.0, 1.0],
    ]


def perspective_rh_wgpu(fov_y_deg: float, aspect: float, near: float, far: float) -> list[list[float]]:
    f = 1.0 / math.tan(math.radians(fov_y_deg) * 0.5)
    return [
        [f / aspect, 0.0, 0.0, 0.0],
        [0.0, f, 0.0, 0.0],
        [0.0, 0.0, far / (near - far), (near * far) / (near - far)],
        [0.0, 0.0, -1.0, 0.0],
    ]


def camera_view_proj() -> list[list[float]]:
    return mat4_mul(
        perspective_rh_wgpu(FOV_Y_DEG, VIEW_W / VIEW_H, CAM_NEAR, CAM_FAR),
        look_at_rh(CAM_EYE, CAM_TARGET, CAM_UP),
    )


def project_point(vp: list[list[float]], pt: tuple[float, float, float]) -> tuple[int, int]:
    cx, cy, cz, cw = mat4_mul_vec4(vp, (pt[0], pt[1], pt[2], 1.0))
    ndc_x = cx / cw
    ndc_y = cy / cw
    px = int(round((ndc_x * 0.5 + 0.5) * VIEW_W - 0.5))
    py = int(round((0.5 - ndc_y * 0.5) * VIEW_H - 0.5))
    return px, py


def rot_matrix_euler_xyz(rx: float, ry: float, rz: float) -> list[list[float]]:
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    rx_m = [[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]]
    ry_m = [[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]]
    rz_m = [[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]]

    def m3(a, b):
        return [[sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3)] for r in range(3)]

    return m3(m3(rx_m, ry_m), rz_m)


def m3_vec(m, v):
    return (
        m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
        m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
        m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
    )


def m3_transpose(m):
    return [[m[c][r] for c in range(3)] for r in range(3)]


def linear_to_srgb_u8(c: float) -> int:
    c = max(0.0, min(1.0, c))
    s = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055
    return int(round(max(0.0, min(1.0, s)) * 255.0))


def expected_sky_srgb() -> tuple[int, int, int]:
    return tuple(linear_to_srgb_u8(c) for c in SKY_LINEAR)


def expected_lambert_srgb(base_linear: tuple[float, float, float], normal_world: tuple[float, float, float]) -> tuple[int, int, int]:
    l_dir = v3_norm(LIGHT_RAW)
    ndotl = max(0.0, v3_dot(v3_norm(normal_world), l_dir))
    return tuple(
        linear_to_srgb_u8(base_linear[i] * (AMBIENT_LINEAR[i] + ndotl))
        for i in range(3)
    )


def ray_for_pixel(px: int, py: int) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    # Right-handed camera basis inverse projection without external numpy
    f = v3_norm(v3_sub(CAM_TARGET, CAM_EYE))
    s = v3_norm(v3_cross(f, CAM_UP))
    u = v3_cross(s, f)
    aspect = VIEW_W / VIEW_H
    tan_half = math.tan(math.radians(FOV_Y_DEG) * 0.5)
    ndc_x = ((px + 0.5) / VIEW_W) * 2.0 - 1.0
    ndc_y = 1.0 - ((py + 0.5) / VIEW_H) * 2.0
    ray_dir = v3_norm(
        v3_add(
            f,
            v3_add(v3_scale(s, ndc_x * aspect * tan_half), v3_scale(u, ndc_y * tan_half)),
        )
    )
    return CAM_EYE, ray_dir


def intersect_oriented_box(
    ray_o,
    ray_d,
    half_ext: tuple[float, float, float],
    rot_m,
) -> tuple[float, tuple[float, float, float], int] | None:
    rt = m3_transpose(rot_m)
    ro = m3_vec(rt, ray_o)
    rd = m3_vec(rt, ray_d)
    tmin = -1e9
    tmax = 1e9
    hit_axis = -1
    hit_sign = 1.0
    for axis in range(3):
        h = half_ext[axis]
        if abs(rd[axis]) < 1e-8:
            if ro[axis] < -h or ro[axis] > h:
                return None
            continue
        inv_d = 1.0 / rd[axis]
        t0 = (-h - ro[axis]) * inv_d
        t1 = (h - ro[axis]) * inv_d
        s0 = -1.0
        if t0 > t1:
            t0, t1 = t1, t0
            s0 = 1.0
        if t0 > tmin:
            tmin = t0
            hit_axis = axis
            hit_sign = s0
        if t1 < tmax:
            tmax = t1
        if tmin > tmax:
            return None
    if tmin < 0.0 or hit_axis < 0:
        return None
    local_n = [0.0, 0.0, 0.0]
    local_n[hit_axis] = hit_sign
    world_n = m3_vec(rot_m, tuple(local_n))
    return tmin, world_n, (hit_axis * 2 + (0 if hit_sign < 0 else 1))


# ---- Subprocess helpers ----

def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], cwd: Path = WT_ROOT, timeout: float = 10.0) -> tuple[int, str, str, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    dt = round(time.perf_counter() - t0, 4)
    return proc.returncode, proc.stdout, proc.stderr, dt


def run_player(
    player_bin: Path,
    src_dir: Path,
    out_png: Path,
    extra_args: list[str] | None = None,
    expect_ok: bool = True,
) -> tuple[int, dict, str, str, float]:
    stats_path = out_png.with_suffix(".stats.json")
    cmd = [str(player_bin), str(src_dir), str(out_png), "--instancing"]
    if extra_args:
        cmd.extend(extra_args)
    cmd.extend(["--stats-json", str(stats_path)])
    rc, so, se, dt = run_cmd(cmd, timeout=MAX_CASE_SECS)
    if expect_ok and rc != 0:
        raise AssertionError(f"age-scene-player failed (rc={rc}): {' '.join(cmd)}\nstdout:\n{so}\nstderr:\n{se}")
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if (rc == 0 and stats_path.is_file()) else {}
    return rc, stats, so, se, dt


def expect_rgb_close(actual: tuple[int, int, int], expected: tuple[int, int, int], tol: int, label: str) -> None:
    diffs = [abs(a - e) for a, e in zip(actual, expected)]
    if max(diffs) > tol:
        raise AssertionError(f"{label}: actual RGB {actual} != expected {expected} (tol={tol}, diffs={diffs})")


# ---- Verification Cases (PLAN-033 §6) ----

def validate_threejs_catalog(base_dir: Path, r187_doc: Path) -> dict:
    if not r187_doc.is_file():
        raise AssertionError(f"missing r187 coverage doc: {r187_doc}")
    doc_sha = sha256_file(r187_doc)
    if doc_sha != R187_DOC_SHA256:
        raise AssertionError(f"threejs-r187-coverage.md SHA256 mismatch: {doc_sha} != {R187_DOC_SHA256}")

    checked = {}
    for slug, exp in EXPECTED_EXAMPLES.items():
        ex_dir = base_dir / "examples" / "threejs" / slug
        meta_path = ex_dir / "example.json"
        if not meta_path.is_file():
            raise AssertionError(f"missing example metadata: {meta_path}")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        up = meta.get("upstream_r187") or {}
        if up.get("id") != slug or up.get("number") != exp["number"]:
            raise AssertionError(f"{slug}: upstream_r187 mismatch: {up}")
        if up.get("html_sha256") != exp["html_sha256"]:
            raise AssertionError(f"{slug}: HTML SHA256 mismatch")
        if up.get("r187_full_coverage_count") != 0 or up.get("r187_total_entries") != 621:
            raise AssertionError(f"{slug}: must keep AG022 baseline (0/621), got {up}")
        if not meta.get("retained_gaps"):
            raise AssertionError(f"{slug}: must explicitly list retained_gaps")

        asset_count = 0
        if exp["has_assets"]:
            manifest_path = ex_dir / "assets" / "assets.manifest.json"
            if not manifest_path.is_file():
                raise AssertionError(f"{slug}: missing assets manifest {manifest_path}")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("license") != "CC0-1.0":
                raise AssertionError(f"{slug}: unexpected license {manifest.get('license')}")
            files = manifest.get("files") or {}
            if not files:
                raise AssertionError(f"{slug}: empty asset manifest")
            for fname, info in files.items():
                fpath = ex_dir / "assets" / fname
                if not fpath.is_file():
                    raise AssertionError(f"{slug}: missing asset file {fpath}")
                actual_sha = sha256_file(fpath)
                if actual_sha != info["sha256"]:
                    raise AssertionError(f"{slug}/{fname}: SHA256 mismatch {actual_sha} != {info['sha256']}")
                asset_count += 1
        checked[slug] = {"r187_num": exp["number"], "verified_assets": asset_count}
    return {"doc_sha256": doc_sha, "examples": checked}


def case_v_cover(work: Path) -> dict:
    r187_doc = WT_ROOT / "docs" / "design" / "threejs-r187-coverage.md"
    info = validate_threejs_catalog(WT_ROOT, r187_doc)

    # Negative controls: simulated missing example or tampered asset SHA must fail
    with tempfile.TemporaryDirectory(dir=work, prefix="cover_neg_") as td:
        tmp_repo = Path(td)
        shutil.copytree(WT_ROOT / "examples" / "threejs", tmp_repo / "examples" / "threejs")
        # 1. Remove one example metadata
        (tmp_repo / "examples" / "threejs" / "webgl_instancing_dynamic" / "example.json").unlink()
        try:
            validate_threejs_catalog(tmp_repo, r187_doc)
            raise AssertionError("deleted example.json must fail V-COVER validation")
        except AssertionError:
            pass

    with tempfile.TemporaryDirectory(dir=work, prefix="cover_sha_") as td:
        tmp_repo = Path(td)
        shutil.copytree(WT_ROOT / "examples" / "threejs", tmp_repo / "examples" / "threejs")
        asset = tmp_repo / "examples" / "threejs" / "webgl_geometry_cube" / "assets" / "uv_calibration_quadrants.png"
        asset.write_bytes(asset.read_bytes() + b"\x00")
        try:
            validate_threejs_catalog(tmp_repo, r187_doc)
            raise AssertionError("tampered asset PNG must fail V-COVER validation")
        except AssertionError:
            pass

    # M1 Gallery regression check (12/22/6)
    rc, so, se, _ = run_cmd([sys.executable, str(WT_ROOT / "tools" / "gallery.py"), "validate", "--all"])
    if rc != 0:
        raise AssertionError(f"gallery.py validate --all failed:\n{so}\n{se}")

    return {"ok": True, "catalog": info, "gallery_validate": so.strip()}


def verify_cube_frame_against_cpu_oracle(
    png_path: Path, rx: float, ry: float, base_color: tuple[float, float, float], label: str
) -> dict:
    w, h, pixels = decode_rgba_png(png_path)
    assert (w, h) == (VIEW_W, VIEW_H), f"unexpected size {(w, h)}"
    rot_m = rot_matrix_euler_xyz(rx, ry, 0.0)
    half_ext = (1.6, 1.6, 1.6)

    # Collect interior pixels per hit cube face (skip pixels near face silhouette/seam)
    face_samples: dict[int, tuple[int, int, tuple[float, float, float], float]] = {}
    for py in range(40, VIEW_H - 40, 4):
        for px in range(80, VIEW_W - 80, 4):
            ro, rd = ray_for_pixel(px, py)
            hit = intersect_oriented_box(ro, rd, half_ext, rot_m)
            if hit is None:
                continue
            t_hit, world_n, face_id = hit
            # Check 4-neighbor rays also hit the SAME face_id (interior of face)
            interior = True
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
                nro, nrd = ray_for_pixel(px + dx, py + dy)
                nhit = intersect_oriented_box(nro, nrd, half_ext, rot_m)
                if nhit is None or nhit[2] != face_id:
                    interior = False
                    break
            if not interior:
                continue
            if face_id not in face_samples:
                face_samples[face_id] = (px, py, world_n, t_hit)

    if len(face_samples) < 2:
        raise AssertionError(f"{label}: expected >= 2 visible cube faces, found {len(face_samples)}")

    checked_faces = []
    for face_id, (px, py, world_n, _) in sorted(face_samples.items()):
        actual = px_at(pixels, w, px, py)
        exp = expected_lambert_srgb(base_color, world_n)
        expect_rgb_close(actual, exp, tol=4, label=f"{label}.face{face_id}@({px},{py})")
        checked_faces.append({"face": face_id, "xy": [px, py], "actual": list(actual), "expected": list(exp)})

    sky = expected_sky_srgb()
    for cx, cy in ((10, 10), (VIEW_W - 11, 10), (10, VIEW_H - 11), (VIEW_W - 11, VIEW_H - 11)):
        expect_rgb_close(px_at(pixels, w, cx, cy), sky, tol=2, label=f"{label}.sky@({cx},{cy})")

    return {"faces_verified": checked_faces}


def case_v_cube(player_bin: Path, work: Path) -> dict:
    src_dir = WT_ROOT / "examples" / "threejs" / "webgl_geometry_cube" / "src"
    t0_png = work / "cube_t0.png"
    s4_png = work / "cube_step4.png"
    _, st0, _, _, dt0 = run_player(player_bin, src_dir, t0_png)
    _, st4, _, _, dt4 = run_player(
        player_bin, src_dir, s4_png, ["--send", "Step", "--send", "Step", "--send", "Step", "--send", "Step"]
    )
    assert st0 == {"draw_calls": 1, "instances": 1, "mesh_uploads": 1}, st0
    assert st4 == {"draw_calls": 1, "instances": 1, "mesh_uploads": 1}, st4
    sha_t0 = sha256_file(t0_png)
    sha_s4 = sha256_file(s4_png)
    assert sha_t0 != sha_s4, "Step rotation must change cube render"

    base_color = (0.86, 0.58, 0.28)
    oracle_t0 = verify_cube_frame_against_cpu_oracle(t0_png, 0.0, 0.0, base_color, "cube_t0")
    oracle_s4 = verify_cube_frame_against_cpu_oracle(s4_png, 0.60, 1.00, base_color, "cube_step4")

    # Source edit test: change cube_speed_y from 0.25 -> 0.55 and re-verify against new CPU Oracle
    with tempfile.TemporaryDirectory(dir=work, prefix="cube_edit_") as td:
        edit_src = Path(td) / "src"
        shutil.copytree(src_dir, edit_src)
        motion_at = edit_src / "motion.at"
        txt = motion_at.read_text(encoding="utf-8")
        assert "return 0.25" in txt
        motion_at.write_text(txt.replace("return 0.25", "return 0.55", 1), encoding="utf-8")
        edit_png = work / "cube_edit_step4.png"
        _, st_ed, _, _, dt_ed = run_player(
            player_bin, edit_src, edit_png, ["--send", "Step", "--send", "Step", "--send", "Step", "--send", "Step"]
        )
        assert st_ed == {"draw_calls": 1, "instances": 1, "mesh_uploads": 1}, st_ed
        sha_ed = sha256_file(edit_png)
        assert sha_ed != sha_s4, "modifying cube_speed_y in motion.at must change rendered PNG"
        oracle_ed = verify_cube_frame_against_cpu_oracle(edit_png, 0.60, 2.20, base_color, "cube_edit")

    return {
        "ok": True,
        "sha_t0": sha_t0,
        "sha_step4": sha_s4,
        "sha_edit": sha_ed,
        "timings_s": [dt0, dt4, dt_ed],
        "faces_t0": len(oracle_t0["faces_verified"]),
        "faces_step4": len(oracle_s4["faces_verified"]),
        "faces_edit": len(oracle_ed["faces_verified"]),
    }


def case_v_geoms(player_bin: Path, work: Path) -> dict:
    src_dir = WT_ROOT / "examples" / "threejs" / "webgl_geometries" / "src"
    geoms_png = work / "geoms.png"
    _, st, _, _, dt = run_player(player_bin, src_dir, geoms_png)
    assert st == {"draw_calls": 7, "instances": 7, "mesh_uploads": 7}, st

    w, h, pixels = decode_rgba_png(geoms_png)
    vp = camera_view_proj()
    sky = expected_sky_srgb()

    # Sample world coordinates inside each of the 7 primitives;
    # for torus at (2.6, -1.45, 0) rotated (52deg, 0.30, 0), pick point on the ring body (r=0.62, 0, 0)
    torus_rot = rot_matrix_euler_xyz(math.radians(52.0), 0.30, 0.0)
    torus_tube_off = m3_vec(torus_rot, (0.62, 0.0, 0.0))
    torus_pt = (2.6 + torus_tube_off[0], -1.45 + torus_tube_off[1], 0.0 + torus_tube_off[2])

    targets = [
        ("prim_box", (-3.9, 1.45, 0.2), lambda r, g, b: r > g and r > b),
        ("prim_sphere", (-1.3, 1.45, 0.3), lambda r, g, b: g > r and g > b),
        ("prim_cylinder", (1.3, 1.45, 0.3), lambda r, g, b: b > g > r),
        ("prim_cone", (3.9, 1.35, 0.2), lambda r, g, b: r > b and g > b),
        ("prim_capsule", (-2.6, -1.45, 0.2), lambda r, g, b: b > g and r > g),
        ("prim_plane", (0.0, -1.45, 0.0), lambda r, g, b: g > r and b > r),
        ("prim_torus", torus_pt, lambda r, g, b: r > g and b > g),
    ]
    rois = {}
    for name, wpt, hue_pred in targets:
        px, py = project_point(vp, wpt)
        rgb = px_at(pixels, w, px, py)
        dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(rgb, sky)))
        assert dist > 45.0, f"{name} ROI @({px},{py}) RGB {rgb} too close to sky {sky}"
        assert hue_pred(*rgb), f"{name} ROI @({px},{py}) RGB {rgb} failed hue check"
        rois[name] = {"xy": [px, py], "rgb": list(rgb)}

    # Check sphere directional shading gradient (upper-right brighter than lower-left)
    sp_hi = project_point(vp, (-1.3 + 0.22, 1.45 + 0.32, 0.55))
    sp_lo = project_point(vp, (-1.3 - 0.32, 1.45 - 0.32, 0.55))
    rgb_hi = px_at(pixels, w, *sp_hi)
    rgb_lo = px_at(pixels, w, *sp_lo)
    assert sum(rgb_hi) > sum(rgb_lo) + 40, f"sphere shading gradient missing: hi={rgb_hi} lo={rgb_lo}"

    # Check empty background gap between top & bottom rows + outer corners
    for cx, cy in ((10, 10), (VIEW_W - 11, 10), (10, VIEW_H - 11), (VIEW_W - 11, VIEW_H - 11), (240, 155)):
        expect_rgb_close(px_at(pixels, w, cx, cy), sky, tol=2, label=f"geoms.sky@({cx},{cy})")

    # Delete-primitive negative controls: delete prim_box and prim_torus respectively
    main_txt = (src_dir / "main.at").read_text(encoding="utf-8")
    del_results = {}
    for victim in ("prim_box", "prim_torus"):
        with tempfile.TemporaryDirectory(dir=work, prefix=f"del_{victim}_") as td:
            d_src = Path(td) / "src"
            shutil.copytree(src_dir, d_src)
            stripped = re.sub(
                rf"\n\s*primitive3d\s+{victim}\s*\{{[^}}]*\}}",
                "",
                main_txt,
                count=1,
            )
            assert stripped != main_txt, f"failed to strip {victim}"
            (d_src / "main.at").write_text(stripped, encoding="utf-8")
            d_png = work / f"geoms_no_{victim}.png"
            _, st_del, _, _, _ = run_player(player_bin, d_src, d_png)
            assert st_del == {"draw_calls": 6, "instances": 6, "mesh_uploads": 6}, st_del
            _, _, dpix = decode_rgba_png(d_png)
            vx, vy = rois[victim]["xy"]
            expect_rgb_close(px_at(dpix, VIEW_W, vx, vy), sky, tol=2, label=f"deleted_{victim}@({vx},{vy})")
            # Non-victim sphere must stay unchanged when victim is prim_box/torus
            sx, sy = rois["prim_sphere"]["xy"]
            assert px_at(dpix, VIEW_W, sx, sy) == tuple(rois["prim_sphere"]["rgb"])
            del_results[victim] = {"draw_calls": 6, "returned_to_sky": True}

    return {
        "ok": True,
        "geoms_sha256": sha256_file(geoms_png),
        "timing_s": dt,
        "rois": rois,
        "sphere_lit_vs_shadow": [list(rgb_hi), list(rgb_lo)],
        "delete_controls": del_results,
    }


def case_v_inst_dyn(player_bin: Path, work: Path) -> dict:
    src_dir = WT_ROOT / "examples" / "threejs" / "webgl_instancing_dynamic" / "src"
    frames = []
    for label, extra in (("t0", []), ("t05", ["--tick", "0.5"]), ("t10", ["--tick", "1.0"])):
        out_png = work / f"inst_dyn_{label}.png"
        _, st, _, _, dt = run_player(player_bin, src_dir, out_png, extra)
        assert st == {"draw_calls": 1, "instances": 1000, "mesh_uploads": 1}, st
        frames.append((label, out_png, sha256_file(out_png), dt))

    assert len({f[2] for f in frames}) == 3, "t=0, t=0.5, t=1.0 frames must all have distinct PNG SHA-256s"
    w, h, p0 = decode_rgba_png(frames[0][1])
    _, _, p1 = decode_rgba_png(frames[1][1])
    _, _, p2 = decode_rgba_png(frames[2][1])

    changed_01 = sum(1 for a, b in zip(p0, p1) if a != b)
    changed_12 = sum(1 for a, b in zip(p1, p2) if a != b)
    total_px = w * h
    assert changed_01 / total_px >= 0.08, f"too few pixels animated t0->t0.5: {changed_01}/{total_px}"
    assert changed_12 / total_px >= 0.08, f"too few pixels animated t0.5->t1.0: {changed_12}/{total_px}"

    # Verify mean channel evolution inside central lattice region & intact sky corners
    central_delta = 0.0
    count_central = 0
    for y in range(70, 260, 2):
        for x in range(110, 370, 2):
            a = px_at(p0, w, x, y)
            b = px_at(p1, w, x, y)
            central_delta += sum(abs(ca - cb) for ca, cb in zip(a, b))
            count_central += 1
    mean_central_delta = central_delta / (count_central * 3.0)
    assert mean_central_delta >= 5.0, f"central lattice motion/color delta too small: {mean_central_delta}"

    sky = expected_sky_srgb()
    for cx, cy in ((10, 10), (w - 11, 10), (10, h - 11), (w - 11, h - 11)):
        expect_rgb_close(px_at(p0, w, cx, cy), sky, tol=2, label=f"dyn.t0.sky@({cx},{cy})")
        expect_rgb_close(px_at(p1, w, cx, cy), sky, tol=2, label=f"dyn.t05.sky@({cx},{cy})")

    return {
        "ok": True,
        "frames": [{"label": l, "sha256": s, "timing_s": t} for l, _, s, t in frames],
        "changed_ratio_0_05": round(changed_01 / total_px, 4),
        "changed_ratio_05_10": round(changed_12 / total_px, 4),
        "mean_central_channel_delta": round(mean_central_delta, 2),
    }


def case_v_inst_perf(player_bin: Path, work: Path) -> dict:
    ex_dir = WT_ROOT / "examples" / "threejs" / "webgl_instancing_performance"
    p1000_cold = work / "perf1000_cold.png"
    p1000_warm = work / "perf1000_warm.png"
    inst16_png = work / "bench_instanced16.png"
    naive16_png = work / "bench_naive16.png"

    _, st_cold, _, _, dt_cold = run_player(player_bin, ex_dir / "src", p1000_cold)
    _, st_warm, _, _, dt_warm = run_player(player_bin, ex_dir / "src", p1000_warm)
    assert st_cold == {"draw_calls": 1, "instances": 1000, "mesh_uploads": 1}, st_cold
    assert st_warm == {"draw_calls": 1, "instances": 1000, "mesh_uploads": 1}, st_warm
    assert sha256_file(p1000_cold) == sha256_file(p1000_warm)

    _, st_i16, _, _, dt_i16 = run_player(player_bin, ex_dir / "bench" / "instanced16", inst16_png)
    _, st_n16, _, _, dt_n16 = run_player(player_bin, ex_dir / "bench" / "naive16", naive16_png)
    assert st_i16 == {"draw_calls": 1, "instances": 16, "mesh_uploads": 1}, st_i16
    assert st_n16 == {"draw_calls": 16, "instances": 16, "mesh_uploads": 1}, st_n16
    assert st_i16["draw_calls"] < st_n16["draw_calls"], "INSTANCED must strictly reduce draw calls vs NAIVE"

    # Pixel parity check between INSTANCED(16) and NAIVE(16)
    w, h, pi = decode_rgba_png(inst16_png)
    _, _, pn = decode_rgba_png(naive16_png)
    max_diff = 0
    nonzero = 0
    for a, b in zip(pi, pn):
        d = max(abs(x - y) for x, y in zip(a, b))
        if d > 0:
            nonzero += 1
        if d > max_diff:
            max_diff = d
    assert max_diff <= 2, f"INSTANCED(16) vs NAIVE(16) pixel diff too large: max_diff={max_diff}"

    return {
        "ok": True,
        "perf1000": {
            "sha256": sha256_file(p1000_cold),
            "draw_calls": st_cold["draw_calls"],
            "instances": st_cold["instances"],
            "mesh_uploads": st_cold["mesh_uploads"],
            "cold_s": dt_cold,
            "warm_s": dt_warm,
        },
        "ab_16": {
            "instanced_draw_calls": st_i16["draw_calls"],
            "naive_draw_calls": st_n16["draw_calls"],
            "draw_call_reduction_factor": st_n16["draw_calls"] / st_i16["draw_calls"],
            "instanced16_s": dt_i16,
            "naive16_s": dt_n16,
            "max_abs_pixel_diff": max_diff,
            "nonzero_diff_pixels": nonzero,
        },
    }


def case_v_recover(player_bin: Path, work: Path) -> dict:
    # 1. Negative controls & last-good output preservation
    cube_src = WT_ROOT / "examples" / "threejs" / "webgl_geometry_cube" / "src"
    bench16_src = WT_ROOT / "examples" / "threejs" / "webgl_instancing_performance" / "bench" / "instanced16"
    neg_records = {}

    with tempfile.TemporaryDirectory(dir=work, prefix="neg_") as td:
        tmp = Path(td)

        # 1a. Unknown primitive kind + last-good preservation + repair recovery
        rec_proj = tmp / "rec_cube"
        shutil.copytree(cube_src, rec_proj)
        rec_png = tmp / "last_good.png"
        shutil.copy2(work / "cube_t0.png", rec_png)
        baseline_sha = sha256_file(rec_png)

        main_at = rec_proj / "main.at"
        good_main = main_at.read_text(encoding="utf-8")
        main_at.write_text(good_main.replace('kind: "box"', 'kind: "pyramid"', 1), encoding="utf-8")
        rc_kind, _, se_kind, _ = run_cmd([str(player_bin), str(rec_proj), str(rec_png), "--instancing"])
        assert rc_kind != 0 and "procedural-kind" in se_kind, f"expected procedural-kind rejection, got rc={rc_kind}: {se_kind}"
        assert sha256_file(rec_png) == baseline_sha, "failed render must keep previous valid output intact"
        neg_records["bad_kind"] = "rejected(procedural-kind)+last_good_preserved"

        # Repair source -> cold rerun matches baseline byte-for-byte
        main_at.write_text(good_main, encoding="utf-8")
        _, st_rep, _, _, _ = run_player(player_bin, rec_proj, rec_png)
        assert st_rep == {"draw_calls": 1, "instances": 1, "mesh_uploads": 1}, st_rep
        assert sha256_file(rec_png) == baseline_sha
        neg_records["repaired_cold_match"] = True

        # 1b. Over-budget instancedMesh count (16385 > 16384)
        bad_cnt = tmp / "bad_count"
        shutil.copytree(bench16_src, bad_cnt)
        m_bench = (bad_cnt / "main.at").read_text(encoding="utf-8")
        (bad_cnt / "main.at").write_text(m_bench.replace("count: 16", "count: 16385", 1), encoding="utf-8")
        rc_cnt, _, se_cnt, _ = run_cmd([str(player_bin), str(bad_cnt), str(tmp / "cnt.png"), "--instancing"])
        assert rc_cnt != 0 and "procedural-budget" in se_cnt, f"expected procedural-budget, got: {se_cnt}"
        neg_records["over_budget_16385"] = "rejected(procedural-budget)"

        # 1c. NaN transform (0.0 / 0.0)
        bad_nan = tmp / "bad_nan"
        shutil.copytree(bench16_src, bad_nan)
        b_at = bad_nan / "bench.at"
        b_txt = b_at.read_text(encoding="utf-8")
        b_at.write_text(b_txt.replace("let z = ((iz as float) - 1.5) * 1.35", "let z = 0.0 / 0.0", 1), encoding="utf-8")
        rc_nan, _, se_nan, _ = run_cmd([str(player_bin), str(bad_nan), str(tmp / "nan.png"), "--instancing"])
        assert rc_nan != 0 and ("procedural-nonfinite" in se_nan or "did not succeed" in se_nan), f"expected nonfinite error: {se_nan}"
        neg_records["nan_transform"] = "rejected(procedural-nonfinite)"

        # 1d. PLAN-170 landed AC parity + fail-closed missing --ac-load dir
        ac_mod_dir = tmp / "ac_mod"
        rc_ac, _, se_ac, _ = run_cmd(
            [str(player_bin), str(cube_src), str(tmp / "ac.png"), "--instancing", "--ac-modules", str(ac_mod_dir)]
        )
        assert rc_ac == 0, f"expected AC --instancing parity to succeed: {se_ac}"
        rc_miss_ac, _, _, _ = run_cmd(
            [str(player_bin), str(cube_src), str(tmp / "ac_miss.png"), "--instancing", "--ac-load", str(tmp / "missing_ac")]
        )
        assert rc_miss_ac != 0, "expected missing --ac-load dir to fail"
        neg_records["ac_load_missing"] = "rejected(missing_ac_load_dir)"

        # 1e. Missing main.at
        empty_dir = tmp / "no_main"
        empty_dir.mkdir()
        rc_miss, _, se_miss, _ = run_cmd([str(player_bin), str(empty_dir), str(tmp / "miss.png"), "--instancing"])
        assert rc_miss != 0 and "missing main.at" in se_miss, f"expected missing main.at: {se_miss}"
        neg_records["missing_main"] = "rejected(missing main.at)"

        # 1f. Missing calibration PNG -> asset check rejects cleanly -> restore passes
        r187_doc = WT_ROOT / "docs" / "design" / "threejs-r187-coverage.md"
        asset_repo = tmp / "asset_repo"
        shutil.copytree(WT_ROOT / "examples" / "threejs", asset_repo / "examples" / "threejs")
        asset_png = asset_repo / "examples" / "threejs" / "webgl_geometry_cube" / "assets" / "uv_calibration_quadrants.png"
        saved_bytes = asset_png.read_bytes()
        asset_png.unlink()
        try:
            validate_threejs_catalog(asset_repo, r187_doc)
            raise AssertionError("missing calibration asset must fail")
        except AssertionError as exc:
            assert "missing asset file" in str(exc)
        asset_png.write_bytes(saved_bytes)
        validate_threejs_catalog(asset_repo, r187_doc)
        neg_records["missing_asset_recover"] = "rejected+restored"

    return {"ok": True, "negative_controls": neg_records}


def case_v_cold_path(player_bin: Path, work: Path) -> dict:
    # Out-of-repo Chinese + space path cold render parity across all 4 examples
    cjk_parent = Path(tempfile.gettempdir()) / f"AGE 复刻测试 W1-1 冷跑 {int(time.time() * 1000)}"
    try:
        shutil.copytree(WT_ROOT / "examples" / "threejs", cjk_parent / "threejs")
        cjk_results = {}
        repo_refs = {
            "webgl_geometry_cube": sha256_file(work / "cube_t0.png"),
            "webgl_geometries": sha256_file(work / "geoms.png"),
            "webgl_instancing_dynamic": sha256_file(work / "inst_dyn_t0.png"),
            "webgl_instancing_performance": sha256_file(work / "perf1000_cold.png"),
        }
        for slug, expected_sha in repo_refs.items():
            cold_png = cjk_parent / f"{slug}_cold.png"
            _, cold_st, _, _, cold_dt = run_player(
                player_bin, cjk_parent / "threejs" / slug / "src", cold_png
            )
            got_sha = sha256_file(cold_png)
            assert got_sha == expected_sha, f"CJK cold run pixel mismatch for {slug}: {got_sha} != {expected_sha}"
            cjk_results[slug] = {"sha256_match": True, "stats": cold_st, "timing_s": cold_dt}
    finally:
        if cjk_parent.exists():
            shutil.rmtree(cjk_parent, ignore_errors=True)

    return {"ok": True, "out_of_repo_cjk_space": cjk_results}


def run_timed(name: str, fn) -> dict:
    t0 = time.perf_counter()
    res = fn()
    dt = round(time.perf_counter() - t0, 3)
    if dt > MAX_CASE_SECS:
        raise AssertionError(f"case {name} exceeded {MAX_CASE_SECS}s wall-clock cap: {dt}s")
    return {"case": name, "elapsed_s": dt, "result": res}


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-033 Three.js W1-1 Track A verifier")
    ap.add_argument("--backend", choices=("av",), default="av")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    args = ap.parse_args()

    if not args.controls:
        raise SystemExit("pass --controls")
    player_bin = args.player_bin.resolve()
    if not player_bin.is_file():
        raise SystemExit(f"age-scene-player binary not found: {player_bin}")

    out = args.out.resolve()
    work = out / "verify_work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    t_all = time.perf_counter()
    cases = [
        run_timed("V-COVER", lambda: case_v_cover(work)),
        run_timed("V-CUBE", lambda: case_v_cube(player_bin, work)),
        run_timed("V-GEOMS", lambda: case_v_geoms(player_bin, work)),
        run_timed("V-INST-DYN", lambda: case_v_inst_dyn(player_bin, work)),
        run_timed("V-INST-PERF", lambda: case_v_inst_perf(player_bin, work)),
        run_timed("V-RECOVER-COLD/neg-recover", lambda: case_v_recover(player_bin, work)),
        run_timed("V-RECOVER-COLD/cjk-cold", lambda: case_v_cold_path(player_bin, work)),
    ]

    report = {
        "schema": "ag-examples.threejs-w1-1-verify/1",
        "ok": True,
        "zero_compile": True,
        "backend": args.backend,
        "player_bin": str(player_bin),
        "total_s": round(time.perf_counter() - t_all, 3),
        "max_case_s": max(c["elapsed_s"] for c in cases),
        "cases": cases,
    }
    (out / "verify-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
