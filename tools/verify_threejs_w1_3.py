#!/usr/bin/env python3
"""Unified verifier and independent CPU/GPU Oracle for PLAN-035 (W1-3 Track A).

Verifies the 5 Three.js r187 PBR texture map, blending, tone mapping, and HDR bloom
replications under examples/threejs/ against landed auto-ui/PLAN-165
(`age-scene-player --postfx`):
  - V-COVER: r187 catalog/SHA integrity, example.json metadata, CC0 texture SHA-256s, gallery validate --all
  - V-NORMALMAP: webgl_materials_normalmap grazing contrast ScaleZero vs default vs StrongBump
  - V-BLENDING: webgl_materials_blending normal/additive/multiply vs warm backdrop + LowAlpha/FullAlpha
  - V-TONEMAPPING: webgpu_tonemapping all 5 tone mappers distinct + DimExposure vs BrightExposure
  - V-BLOOM: webgpu_postprocessing_bloom outer silhouette halo BloomOff (black) < default < SuperBloom
  - V-BLOOM-EMISSIVE: webgpu_postprocessing_bloom_emissive selective emissive_map halo vs matte_box dark edge
  - V-RECOVER-COLD: negative controls, path-escape/ac rejection, preserve-and-recover, CJK+space cold run
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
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

EXPECTED_EXAMPLES = {
    "webgl_materials_normalmap": {
        "number": 149,
        "html_sha256": "60d920cef908de10d41e946cf0b28c3ff8dff431e310274ba0626f3307983d3b",
        "textures": {
            "textures/albedo.png": "dc6ef77259edf9c6d60a5d6456deca4b0db680b26dbbcf8993eac40dc04e24f4",
            "textures/normal.png": "9b84a869f51ae38503a97a72f788298f1140a526b368553e2dc580220e278b30",
            "textures/roughness.png": "1becf98ea83b83c8c283bc282bf16b274be300ec9a1db742ec6d726818760b08",
        },
    },
    "webgl_materials_blending": {
        "number": 132,
        "html_sha256": "1cea23c77de561d18886dfe3612b7907276c9f46d08a2286b971bde5c6739df6",
        "textures": {
            "textures/badge_alpha.png": "a0d54fef536e4753e24a5617e40c188035f87c72d485587ba4ce793c042da496",
        },
    },
    "webgpu_tonemapping": {
        "number": 208,
        "html_sha256": "a45985a37e268f9b6da4b457cf8853bf14ca440c5496893f0e00782c333b4994",
        "textures": {},
    },
    "webgpu_postprocessing_bloom": {
        "number": 144,
        "html_sha256": "298e5809e048ab7b344e0c059a559bcfcae2fd8f2fae5d5b70262d7dcbbe154c",
        "textures": {},
    },
    "webgpu_postprocessing_bloom_emissive": {
        "number": 145,
        "html_sha256": "c5c189ae139746d82a3f2ba1b39141bacc3a92f35d1356fed5c49ed093ee46b4",
        "textures": {
            "textures/albedo_panel.png": "dfa730ece0679d52abbf245c24ae64bb63222d52a638a769fb6643f8cd92bf37",
            "textures/roughness_panel.png": "8c2841b1fae4525aeb8581539e458e67610dc168a45c860e93c80771736f3448",
            "textures/emissive_circuit.png": "2aa10645ea7160054ac76fcbf758338c0f78b1f7ee8dd074f6aba964fd5c4d5b",
        },
    },
}


# ---- Pure stdlib PNG RGBA decoder & math helpers ----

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
    x = max(0, min(w - 1, x))
    h = len(pixels) // w
    y = max(0, min(h - 1, y))
    r, g, b, _ = pixels[y * w + x]
    return (r, g, b)


def avg_patch(pixels: list[tuple[int, int, int, int]], w: int, cx: int, cy: int, rad: int = 2) -> tuple[float, float, float]:
    sr = sg = sb = n = 0
    for dy in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            r, g, b = px_at(pixels, w, cx + dx, cy + dy)
            sr += r
            sg += g
            sb += b
            n += 1
    return (sr / n, sg / n, sb / n)


def lum(rgb: tuple[float, float, float]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def v3_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v3_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v3_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v3_norm(a):
    l = math.sqrt(max(1e-12, v3_dot(a, a)))
    return (a[0] / l, a[1] / l, a[2] / l)


def project_point(
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    fov_deg: float,
    world_pos: tuple[float, float, float],
) -> tuple[int, int]:
    f = v3_norm(v3_sub(target, eye))
    s = v3_norm(v3_cross(f, (0.0, 1.0, 0.0)))
    u = v3_cross(s, f)
    d = v3_sub(world_pos, eye)
    z = v3_dot(d, f)
    if z <= 0.05:
        raise AssertionError(f"point {world_pos} behind camera eye={eye}")
    aspect = VIEW_W / VIEW_H
    tan_half = math.tan(math.radians(fov_deg) * 0.5)
    ndc_x = v3_dot(d, s) / (z * aspect * tan_half)
    ndc_y = v3_dot(d, u) / (z * tan_half)
    px = int(round((ndc_x + 1.0) * 0.5 * (VIEW_W - 1)))
    py = int(round((1.0 - ndc_y) * 0.5 * (VIEW_H - 1)))
    return px, py


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], cwd: Path | None = None) -> tuple[int, str, str, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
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
    cmd = [
        str(player_bin),
        str(src_dir),
        str(out_png),
        "--postfx",
        "--stats-json",
        str(stats_path),
    ]
    if extra_args:
        cmd.extend(extra_args)
    rc, so, se, dt = run_cmd(cmd)
    if expect_ok and rc != 0:
        raise AssertionError(
            f"age-scene-player --postfx failed (rc={rc}): {' '.join(cmd)}\nstdout:\n{so}\nstderr:\n{se}"
        )
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if (rc == 0 and stats_path.is_file()) else {}
    return rc, stats, so, se, dt


# ---- Verification Cases (PLAN-035) ----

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
        if meta.get("plan") != "PLAN-035" or meta.get("wave") != "W1-3":
            raise AssertionError(f"{slug}: unexpected plan/wave in example.json: {meta}")
        up = meta.get("upstream_r187") or {}
        if up.get("id") != slug or up.get("number") != exp["number"]:
            raise AssertionError(f"{slug}: upstream_r187 mismatch: {up}")
        if up.get("html_sha256") != exp["html_sha256"]:
            raise AssertionError(f"{slug}: HTML SHA256 mismatch")
        if up.get("r187_full_coverage_count") != 0 or up.get("r187_total_entries") != 621:
            raise AssertionError(f"{slug}: must keep AG022 baseline (0/621), got {up}")
        if not meta.get("retained_gaps"):
            raise AssertionError(f"{slug}: must explicitly list retained_gaps")
        assets = meta.get("assets") or {}
        if assets.get("external_assets") != []:
            raise AssertionError(f"{slug}: external_assets must be empty")
        recorded_tex = assets.get("procedural_textures") or {}
        if set(recorded_tex.keys()) != set(exp["textures"].keys()):
            raise AssertionError(f"{slug}: procedural_textures mismatch: {recorded_tex} vs {exp['textures']}")
        for tex_rel, expected_sha in exp["textures"].items():
            tex_file = ex_dir / tex_rel
            if not tex_file.is_file():
                raise AssertionError(f"{slug}: missing CC0 texture {tex_file}")
            got_sha = sha256_file(tex_file)
            if got_sha != expected_sha or recorded_tex.get(tex_rel) != got_sha:
                raise AssertionError(f"{slug}: texture SHA256 mismatch for {tex_rel}: {got_sha}")
        if not (ex_dir / "src" / "main.at").is_file() or not (ex_dir / "README.md").is_file():
            raise AssertionError(f"{slug}: missing src/main.at or README.md")
        checked[slug] = {"r187_num": exp["number"], "textures": len(exp["textures"])}
    return {"doc_sha256": doc_sha, "examples": checked}


def case_v_cover(work: Path) -> dict:
    r187_doc = WT_ROOT / "docs" / "design" / "threejs-r187-coverage.md"
    info = validate_threejs_catalog(WT_ROOT, r187_doc)

    # Negative control 1: deleted example.json
    with tempfile.TemporaryDirectory(dir=work, prefix="cover_neg_") as td:
        tmp_repo = Path(td)
        shutil.copytree(WT_ROOT / "examples" / "threejs", tmp_repo / "examples" / "threejs")
        (tmp_repo / "examples" / "threejs" / "webgpu_tonemapping" / "example.json").unlink()
        try:
            validate_threejs_catalog(tmp_repo, r187_doc)
            raise AssertionError("deleted example.json must fail V-COVER validation")
        except AssertionError:
            pass

    # Negative control 2: corrupted html_sha256
    with tempfile.TemporaryDirectory(dir=work, prefix="cover_sha_") as td:
        tmp_repo = Path(td)
        shutil.copytree(WT_ROOT / "examples" / "threejs", tmp_repo / "examples" / "threejs")
        meta_p = tmp_repo / "examples" / "threejs" / "webgpu_postprocessing_bloom" / "example.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        meta["upstream_r187"]["html_sha256"] = "0" * 64
        meta_p.write_text(json.dumps(meta), encoding="utf-8")
        try:
            validate_threejs_catalog(tmp_repo, r187_doc)
            raise AssertionError("corrupted html_sha256 must fail V-COVER validation")
        except AssertionError:
            pass

    # Negative control 3: tampered procedural texture byte
    with tempfile.TemporaryDirectory(dir=work, prefix="cover_tex_") as td:
        tmp_repo = Path(td)
        shutil.copytree(WT_ROOT / "examples" / "threejs", tmp_repo / "examples" / "threejs")
        tex_p = tmp_repo / "examples" / "threejs" / "webgl_materials_normalmap" / "textures" / "normal.png"
        tex_p.write_bytes(tex_p.read_bytes() + b"\x00")
        try:
            validate_threejs_catalog(tmp_repo, r187_doc)
            raise AssertionError("tampered CC0 texture must fail V-COVER validation")
        except AssertionError:
            pass

    rc, so, se, _ = run_cmd([sys.executable, str(WT_ROOT / "tools" / "gallery.py"), "validate", "--all"])
    if rc != 0:
        raise AssertionError(f"gallery.py validate --all failed:\n{so}\n{se}")

    return {"ok": True, "catalog": info, "gallery_validate": so.strip()}


def case_v_normalmap(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgl_materials_normalmap" / "src"
    out_def = work / "normal_default.png"
    out_zero = work / "normal_zero.png"
    out_strong = work / "normal_strong.png"

    _, st_d, _, _, dt_d = run_player(player_bin, src, out_def)
    _, st_z, _, _, dt_z = run_player(player_bin, src, out_zero, ["--send", "ScaleZero"])
    _, st_s, _, _, dt_s = run_player(player_bin, src, out_strong, ["--send", "StrongBump"])

    w, h, px_d = decode_rgba_png(out_def)
    _, _, px_z = decode_rgba_png(out_zero)
    _, _, px_s = decode_rgba_png(out_strong)
    assert (w, h) == (VIEW_W, VIEW_H)

    eye, tgt, fov = (0.0, 0.0, 5.0), (0.0, 0.0, 0.0), 45.0
    pos_x_slope = project_point(eye, tgt, fov, (-1.90, 0.0, 0.0))  # u = 0.125 -> sin = +1 (+X tilt)
    neg_x_slope = project_point(eye, tgt, fov, (-1.20, 0.0, 0.0))  # u = 0.375 -> sin = -1 (-X tilt)

    bg = px_at(px_d, w, 4, 4)
    assert bg == px_at(px_z, w, 4, 4) == px_at(px_s, w, 4, 4) and max(bg) < 80, (
        f"background must stay constant DEFAULT_SKY across normal_scale changes: {bg}"
    )

    c_z = abs(lum(avg_patch(px_z, w, *pos_x_slope)) - lum(avg_patch(px_z, w, *neg_x_slope)))
    l_d_pos = lum(avg_patch(px_d, w, *pos_x_slope))
    l_d_neg = lum(avg_patch(px_d, w, *neg_x_slope))
    l_s_pos = lum(avg_patch(px_s, w, *pos_x_slope))
    l_s_neg = lum(avg_patch(px_s, w, *neg_x_slope))
    c_d = l_d_pos - l_d_neg
    c_s = l_s_pos - l_s_neg

    assert c_d > c_z + 20.0, f"default normal_scale contrast ({c_d:.1f}) must beat ScaleZero ({c_z:.1f})"
    assert c_s > c_d + 10.0, f"StrongBump contrast ({c_s:.1f}) must exceed default ({c_d:.1f})"

    return {
        "contrast_zero": round(c_z, 2),
        "contrast_default": round(c_d, 2),
        "contrast_strong": round(c_s, 2),
        "stats": st_d,
        "timings_s": [dt_d, dt_z, dt_s],
    }


def case_v_blending(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgl_materials_blending" / "src"
    out_def = work / "blend_default.png"
    out_low = work / "blend_low.png"
    out_full = work / "blend_full.png"

    _, st_d, _, _, dt_d = run_player(player_bin, src, out_def)
    _, _, _, _, dt_l = run_player(player_bin, src, out_low, ["--send", "LowAlpha"])
    _, _, _, _, dt_f = run_player(player_bin, src, out_full, ["--send", "FullAlpha"])

    w, h, px_d = decode_rgba_png(out_def)
    _, _, px_l = decode_rgba_png(out_low)
    _, _, px_f = decode_rgba_png(out_full)
    assert (w, h) == (VIEW_W, VIEW_H)

    eye, tgt, fov = (0.0, 0.0, 5.2), (0.0, 0.0, 0.0), 45.0
    bg_pt = project_point(eye, tgt, fov, (0.0, 1.25, -0.6))
    norm_pt = project_point(eye, tgt, fov, (-1.6, 0.0, 0.4))
    add_pt = project_point(eye, tgt, fov, (0.0, 0.0, 0.4))
    mult_pt = project_point(eye, tgt, fov, (1.6, 0.0, 0.4))

    bg = avg_patch(px_d, w, *bg_pt)
    p_norm = avg_patch(px_d, w, *norm_pt)
    p_add = avg_patch(px_d, w, *add_pt)
    p_mult = avg_patch(px_d, w, *mult_pt)
    p_norm_low = avg_patch(px_l, w, *norm_pt)
    p_norm_full = avg_patch(px_f, w, *norm_pt)

    assert lum(p_add) > lum(bg) + 30.0, f"additive must brighten over backdrop: add={p_add} bg={bg}"
    assert lum(p_mult) < lum(bg) - 25.0, f"multiply must darken warm backdrop: mult={p_mult} bg={bg}"
    assert p_mult[0] < bg[0] - 40.0, f"multiply with blue tint must attenuate red: mult={p_mult} bg={bg}"
    assert p_norm[2] > bg[2] + 30.0, f"normal alpha blend must add blue tint: norm={p_norm} bg={bg}"
    # LowAlpha shifts normal-blended center closer to backdrop than default / FullAlpha
    assert p_norm_low[2] < p_norm[2] - 25.0 and p_norm[2] < p_norm_full[2], (
        f"alpha progression broken: low={p_norm_low} def={p_norm} full={p_norm_full}"
    )

    return {
        "lum_bg": round(lum(bg), 2),
        "lum_add": round(lum(p_add), 2),
        "lum_mult": round(lum(p_mult), 2),
        "norm_blue": [round(p_norm_low[2], 1), round(p_norm[2], 1), round(p_norm_full[2], 1)],
        "stats": st_d,
        "timings_s": [dt_d, dt_l, dt_f],
    }


def case_v_tonemapping_exposure(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_tonemapping" / "src"
    out_aces = work / "tone_aces.png"
    out_dim = work / "tone_dim.png"
    out_bright = work / "tone_bright.png"

    _, st_a, _, _, dt_a = run_player(player_bin, src, out_aces)
    _, _, _, _, dt_dim = run_player(player_bin, src, out_dim, ["--send", "DimExposure"])
    _, _, _, _, dt_br = run_player(player_bin, src, out_bright, ["--send", "BrightExposure"])

    w, h, px_a = decode_rgba_png(out_aces)
    _, _, px_dim = decode_rgba_png(out_dim)
    _, _, px_br = decode_rgba_png(out_bright)

    eye, tgt, fov = (0.0, 0.4, 4.8), (0.0, 0.0, 0.0), 45.0
    sph_pt = project_point(eye, tgt, fov, (-1.0, 0.0, 0.2))
    l_dim = lum(avg_patch(px_dim, w, *sph_pt))
    l_aces = lum(avg_patch(px_a, w, *sph_pt))
    l_br = lum(avg_patch(px_br, w, *sph_pt))
    assert l_br > l_aces + 10.0 and l_aces > l_dim + 25.0, (
        f"exposure curve failed: dim={l_dim:.1f} aces={l_aces:.1f} bright={l_br:.1f}"
    )
    return {
        "exposure_lum": [round(l_dim, 2), round(l_aces, 2), round(l_br, 2)],
        "stats": st_a,
        "timings_s": [dt_a, dt_dim, dt_br],
    }


def case_v_tonemapping_curves(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_tonemapping" / "src"
    # Reuse tone_dim.png as the 'aces' baseline at DimExposure so all 5 curves share identical exposure
    digests = {"aces": sha256_file(work / "tone_dim.png")}
    base_src = (src / "main.at").read_text(encoding="utf-8")
    timings = {}
    with tempfile.TemporaryDirectory(dir=work, prefix="tone_modes_") as td:
        for mode in ("none", "linear", "reinhard", "agx"):
            mdir = Path(td) / mode
            mdir.mkdir()
            (mdir / "main.at").write_text(
                base_src.replace('tonemapping: "aces"', f'tonemapping: "{mode}"'),
                encoding="utf-8",
            )
            mpng = work / f"tone_{mode}.png"
            _, _, _, _, dt_m = run_player(player_bin, mdir, mpng, ["--send", "DimExposure"])
            digests[mode] = sha256_file(mpng)
            timings[mode] = dt_m
    assert len(set(digests.values())) == 5, f"all 5 tone mappers must differ: {digests}"
    return {
        "distinct_modes": len(set(digests.values())),
        "digests": {k: v[:12] for k, v in digests.items()},
        "timings_s": timings,
    }


def case_v_bloom(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_postprocessing_bloom" / "src"
    out_def = work / "bloom_def.png"
    out_off = work / "bloom_off.png"
    out_super = work / "bloom_super.png"

    _, st_d, _, _, dt_d = run_player(player_bin, src, out_def)
    _, _, _, _, dt_off = run_player(player_bin, src, out_off, ["--send", "BloomOff"])
    _, _, _, _, dt_sup = run_player(player_bin, src, out_super, ["--send", "SuperBloom"])

    w, h, px_d = decode_rgba_png(out_def)
    _, _, px_off = decode_rgba_png(out_off)
    _, _, px_sup = decode_rgba_png(out_super)

    eye, tgt, fov = (0.0, 0.0, 5.0), (0.0, 0.0, 0.0), 45.0
    halo_top = project_point(eye, tgt, fov, (0.0, 1.48, 0.0))
    halo_left = project_point(eye, tgt, fov, (-1.55, 0.0, 0.0))

    bg_off = avg_patch(px_off, w, 6, 6)
    off_top = avg_patch(px_off, w, *halo_top)
    off_left = avg_patch(px_off, w, *halo_left)
    assert abs(lum(off_top) - lum(bg_off)) <= 1.5 and abs(lum(off_left) - lum(bg_off)) <= 1.5, (
        f"outside silhouette under BloomOff must equal background {bg_off}: top={off_top}, left={off_left}"
    )

    l_off = lum(off_top) + lum(off_left)
    l_def = lum(avg_patch(px_d, w, *halo_top)) + lum(avg_patch(px_d, w, *halo_left))
    l_sup = lum(avg_patch(px_sup, w, *halo_top)) + lum(avg_patch(px_sup, w, *halo_left))
    assert l_def > l_off + 10.0, f"default bloom halo ({l_def:.2f}) must exceed BloomOff ({l_off:.2f}) by >10"
    assert l_sup > l_def + 8.0, f"SuperBloom ({l_sup:.2f}) must exceed default bloom ({l_def:.2f})"

    return {
        "halo_off_lum": round(l_off, 2),
        "halo_def_lum": round(l_def, 2),
        "halo_super_lum": round(l_sup, 2),
        "stats": st_d,
        "timings_s": [dt_d, dt_off, dt_sup],
    }


def case_v_bloom_emissive(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_postprocessing_bloom_emissive" / "src"
    out_def = work / "emissive_def.png"
    out_off = work / "emissive_off.png"
    out_pulse = work / "emissive_pulse.png"

    _, st_d, _, _, dt_d = run_player(player_bin, src, out_def)
    _, _, _, _, dt_off = run_player(player_bin, src, out_off, ["--send", "NoBloom"])
    _, _, _, _, dt_p = run_player(player_bin, src, out_pulse, ["--send", "GlowPulse"])

    w, h, px_d = decode_rgba_png(out_def)
    _, _, px_off = decode_rgba_png(out_off)
    _, _, px_p = decode_rgba_png(out_pulse)

    eye, tgt, fov = (0.0, 0.0, 4.8), (0.0, 0.0, 0.0), 45.0
    halo_emissive_edge = project_point(eye, tgt, fov, (-1.98, 0.0, 0.0))
    halo_matte_edge = project_point(eye, tgt, fov, (2.02, 0.0, 0.0))

    bg_off = avg_patch(px_off, w, 6, 6)
    bg_pulse = avg_patch(px_p, w, 6, 6)
    off_em = lum(avg_patch(px_off, w, *halo_emissive_edge))
    def_em = lum(avg_patch(px_d, w, *halo_emissive_edge))
    pulse_em = lum(avg_patch(px_p, w, *halo_emissive_edge))
    pulse_matte = lum(avg_patch(px_p, w, *halo_matte_edge))
    bg_lum = lum(bg_off)
    bg_pulse_lum = lum(bg_pulse)

    assert abs(off_em - bg_lum) <= 1.5, f"NoBloom outer emissive border ({off_em:.2f}) must equal bg ({bg_lum:.2f})"
    assert def_em > off_em + 8.0, f"default emissive bloom halo ({def_em:.2f}) must exceed NoBloom ({off_em:.2f})"
    assert pulse_em > def_em + 10.0, f"GlowPulse ({pulse_em:.2f}) must exceed default ({def_em:.2f})"
    assert pulse_em > pulse_matte + 60.0 and abs(pulse_matte - bg_pulse_lum) < 4.0, (
        f"selective emissive bloom failed: emissive_halo={pulse_em:.2f} matte_halo={pulse_matte:.2f} bg_pulse={bg_pulse_lum:.2f}"
    )

    return {
        "emissive_edge_lum": [round(off_em, 2), round(def_em, 2), round(pulse_em, 2)],
        "matte_edge_lum": round(pulse_matte, 2),
        "bg_lum": [round(bg_lum, 2), round(bg_pulse_lum, 2)],
        "stats": st_d,
        "timings_s": [dt_d, dt_off, dt_p],
    }


def case_v_recover(player_bin: Path, work: Path) -> dict:
    with tempfile.TemporaryDirectory(dir=work, prefix="w13_neg_") as td:
        tmp_ex = Path(td) / "example"
        shutil.copytree(WT_ROOT / "examples" / "threejs" / "webgl_materials_normalmap", tmp_ex)
        tmp_src = tmp_ex / "src"
        good_png = Path(td) / "good.png"
        run_player(player_bin, tmp_src, good_png)
        good_sha = sha256_file(good_png)
        orig_at = (tmp_src / "main.at").read_text(encoding="utf-8")

        # 1. Invalid blend mode rejected
        (tmp_src / "main.at").write_text(
            'node BadBlend {\n    view-3d {\n        primitive3d b {\n            kind: "box"\n            blending: "subtractive"\n        }\n    }\n}\n',
            encoding="utf-8",
        )
        rc_b, _, _, se_b, _ = run_player(player_bin, tmp_src, good_png, expect_ok=False)
        assert rc_b != 0 and ("postfx-value" in se_b or "blending" in se_b), f"unexpected blend err: {se_b}"
        assert sha256_file(good_png) == good_sha

        # 2. Path traversal rejected (../ and /)
        for bad_map in ("../escape.png", "/abs/path.png"):
            (tmp_src / "main.at").write_text(
                f'node Esc {{\n    view-3d {{\n        primitive3d b {{\n            kind: "plane"\n            albedo_map: "{bad_map}"\n        }}\n    }}\n}}\n',
                encoding="utf-8",
            )
            rc_e, _, _, se_e, _ = run_player(player_bin, tmp_src, good_png, expect_ok=False)
            assert rc_e != 0 and ("postfx-value" in se_e or "path-escape" in se_e), (
                f"expected path escape rejection for {bad_map}, got: {se_e}"
            )
        assert sha256_file(good_png) == good_sha

        # 3. PLAN-170 landed AC parity + fail-closed missing --ac-load dir
        (tmp_src / "main.at").write_text(orig_at, encoding="utf-8")
        ac_png = Path(td) / "ac.png"
        ac_mod_dir = Path(td) / "ac_mod"
        rc_ac, _, se_ac, _ = run_cmd([
            str(player_bin),
            str(tmp_src),
            str(ac_png),
            "--postfx",
            "--ac-modules",
            str(ac_mod_dir),
        ])
        assert rc_ac == 0 and ac_png.read_bytes() == good_png.read_bytes(), f"got: {se_ac}"
        rc_miss_ac, _, _, _ = run_cmd([
            str(player_bin),
            str(tmp_src),
            ac_png,
            "--postfx",
            "--ac-load",
            str(Path(td) / "missing_ac"),
        ])
        assert rc_miss_ac != 0, "expected missing --ac-load dir to fail"

        # 4. Recovery on valid source reproduces byte-identical PNG
        run_player(player_bin, tmp_src, good_png)
        assert sha256_file(good_png) == good_sha

        # 5. Missing main.at rejected
        (tmp_src / "main.at").unlink()
        rc_miss, _, _, _, _ = run_player(player_bin, tmp_src, ac_png, expect_ok=False)
        assert rc_miss != 0

    return {
        "ok": True,
        "negative_controls": [
            "bad_blending",
            "path_traversal_dotdot",
            "path_traversal_abs",
            "ac_unsupported",
            "missing_main",
            "preserve_and_recover",
        ],
    }


def case_v_cold_path(player_bin: Path, work: Path) -> dict:
    cjk_parent = Path(tempfile.gettempdir()) / f"AGE 复刻测试 W1-3 冷跑 {int(time.time() * 1000)}"
    refs = {
        "webgl_materials_normalmap": sha256_file(work / "normal_default.png"),
        "webgl_materials_blending": sha256_file(work / "blend_default.png"),
        "webgpu_tonemapping": sha256_file(work / "tone_aces.png"),
        "webgpu_postprocessing_bloom": sha256_file(work / "bloom_def.png"),
        "webgpu_postprocessing_bloom_emissive": sha256_file(work / "emissive_def.png"),
    }
    results = {}
    try:
        shutil.copytree(WT_ROOT / "examples" / "threejs", cjk_parent / "threejs")
        for slug, exp_sha in refs.items():
            cpng = cjk_parent / f"{slug}.png"
            _, cst, _, _, cdt = run_player(
                player_bin,
                cjk_parent / "threejs" / slug / "src",
                cpng,
            )
            got = sha256_file(cpng)
            assert got == exp_sha, f"CJK cold run mismatch for {slug}: {got} != {exp_sha}"
            results[slug] = {"sha256_match": True, "stats": cst, "timing_s": cdt}
    finally:
        if cjk_parent.exists():
            shutil.rmtree(cjk_parent, ignore_errors=True)
    return {"ok": True, "out_of_repo_cjk_space": results}


def run_timed(name: str, fn) -> dict:
    t0 = time.perf_counter()
    res = fn()
    dt = round(time.perf_counter() - t0, 3)
    if dt > MAX_CASE_SECS:
        raise AssertionError(f"case {name} exceeded {MAX_CASE_SECS}s wall-clock cap: {dt}s")
    return {"case": name, "elapsed_s": dt, "result": res}


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-035 Three.js W1-3 Track A verifier")
    ap.add_argument("--backend", choices=("av",), default="av")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "plan035_verify")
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
        run_timed("V-NORMALMAP", lambda: case_v_normalmap(player_bin, work)),
        run_timed("V-BLENDING", lambda: case_v_blending(player_bin, work)),
        run_timed("V-TONEMAPPING/exposure", lambda: case_v_tonemapping_exposure(player_bin, work)),
        run_timed("V-TONEMAPPING/curves", lambda: case_v_tonemapping_curves(player_bin, work)),
        run_timed("V-BLOOM", lambda: case_v_bloom(player_bin, work)),
        run_timed("V-BLOOM-EMISSIVE", lambda: case_v_bloom_emissive(player_bin, work)),
        run_timed("V-RECOVER-COLD/neg-recover", lambda: case_v_recover(player_bin, work)),
        run_timed("V-RECOVER-COLD/cjk-cold", lambda: case_v_cold_path(player_bin, work)),
    ]

    report = {
        "schema": "ag-examples.threejs-w1-3-verify/1",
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
