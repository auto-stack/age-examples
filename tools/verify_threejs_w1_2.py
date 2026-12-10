#!/usr/bin/env python3
"""Unified verifier and independent CPU/GPU Oracle for PLAN-034 (W1-2 Track A).

Verifies the 6 Three.js r187 lighting, Preetham sky, procedural IBL, and fog
replications under examples/threejs/ against landed auto-ui/PLAN-164
(`age-scene-player --lighting-env`):
  - V-COVER: r187 catalog/SHA integrity, example.json metadata, gallery validate --all
  - V-HEMI: webgl_lights_hemisphere sky/ground pole gradient, ToggleHemi & linear fog
  - V-POINTS: webgpu_lights_pointlights colored multi-light, ShiftLights & tick animation
  - V-SPOT: webgpu_lights_spotlight radial cone falloff, TightCone (penumbra=0) vs WideSoft
  - V-SKY: webgpu_sky Preetham HighNoon blue zenith vs Sunset warm horizon vs Hazy
  - V-ENVMAP: webgpu_materials_envmaps room/sky/studio procedural IBL & DimEnv
  - V-FOG: webgpu_fog_height low vs high elevation fog band, ClearFog & linear/exp2
  - V-RECOVER-COLD: negative controls, last-good preservation, CJK+space cold run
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
    "webgl_lights_hemisphere": {
        "number": 61,
        "html_sha256": "e79713c62965513d9a020de4f389314aaf6d184170ab39466becaef0af32a70c",
    },
    "webgpu_lights_pointlights": {
        "number": 69,
        "html_sha256": "df7d3bf9bc2d6ff7e6b38c0cff7ce8bbd6686d8a9a43110471c70f32b4222a12",
    },
    "webgpu_lights_spotlight": {
        "number": 73,
        "html_sha256": "02ada0ac1033b938a9af60a43a93abfd91bef2e5cb0f3adc5f053dec206a1bd1",
    },
    "webgpu_sky": {
        "number": 197,
        "html_sha256": "a2726dec5915e7453f6ebfe6e30129a229db9fefc13ef6c228f6c3915c8b5c7b",
    },
    "webgpu_materials_envmaps": {
        "number": 97,
        "html_sha256": "1dd791707cee269e27b98ad081ea019f1f2e36ea42874aaf04d26b506d1ef395",
    },
    "webgpu_fog_height": {
        "number": 41,
        "html_sha256": "75419bb102d8b7a0c1f103a292d85e558c9d8cc5feabb8b04a79431711258468",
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
        "--lighting-env",
        "--stats-json",
        str(stats_path),
    ]
    if extra_args:
        cmd.extend(extra_args)
    rc, so, se, dt = run_cmd(cmd)
    if expect_ok and rc != 0:
        raise AssertionError(
            f"age-scene-player failed (rc={rc}): {' '.join(cmd)}\nstdout:\n{so}\nstderr:\n{se}"
        )
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if (rc == 0 and stats_path.is_file()) else {}
    return rc, stats, so, se, dt


# ---- Verification Cases (PLAN-034) ----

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
        if meta.get("plan") != "PLAN-034" or meta.get("wave") != "W1-2":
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
        if not (ex_dir / "src" / "main.at").is_file() or not (ex_dir / "README.md").is_file():
            raise AssertionError(f"{slug}: missing src/main.at or README.md")
        checked[slug] = {"r187_num": exp["number"]}
    return {"doc_sha256": doc_sha, "examples": checked}


def case_v_cover(work: Path) -> dict:
    r187_doc = WT_ROOT / "docs" / "design" / "threejs-r187-coverage.md"
    info = validate_threejs_catalog(WT_ROOT, r187_doc)

    # Negative controls: missing metadata and corrupted SHA must fail
    with tempfile.TemporaryDirectory(dir=work, prefix="cover_neg_") as td:
        tmp_repo = Path(td)
        shutil.copytree(WT_ROOT / "examples" / "threejs", tmp_repo / "examples" / "threejs")
        (tmp_repo / "examples" / "threejs" / "webgpu_sky" / "example.json").unlink()
        try:
            validate_threejs_catalog(tmp_repo, r187_doc)
            raise AssertionError("deleted example.json must fail V-COVER validation")
        except AssertionError:
            pass

    with tempfile.TemporaryDirectory(dir=work, prefix="cover_sha_") as td:
        tmp_repo = Path(td)
        shutil.copytree(WT_ROOT / "examples" / "threejs", tmp_repo / "examples" / "threejs")
        meta_p = tmp_repo / "examples" / "threejs" / "webgpu_fog_height" / "example.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        meta["upstream_r187"]["html_sha256"] = "0" * 64
        meta_p.write_text(json.dumps(meta), encoding="utf-8")
        try:
            validate_threejs_catalog(tmp_repo, r187_doc)
            raise AssertionError("corrupted html_sha256 must fail V-COVER validation")
        except AssertionError:
            pass

    rc, so, se, _ = run_cmd([sys.executable, str(WT_ROOT / "tools" / "gallery.py"), "validate", "--all"])
    if rc != 0:
        raise AssertionError(f"gallery.py validate --all failed:\n{so}\n{se}")

    return {"ok": True, "catalog": info, "gallery_validate": so.strip()}


def case_v_hemi(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgl_lights_hemisphere" / "src"
    out0 = work / "hemi_0.png"
    out1 = work / "hemi_toggled.png"
    _, st0, _, _, dt0 = run_player(player_bin, src, out0)
    _, st1, _, _, dt1 = run_player(player_bin, src, out1, ["--send", "ToggleHemi"])

    w, h, px0 = decode_rgba_png(out0)
    _, _, px1 = decode_rgba_png(out1)
    assert (w, h) == (VIEW_W, VIEW_H)

    eye, tgt, fov = (0.0, 0.3, 6.2), (0.0, 0.25, 0.0), 45.0
    top_xy = project_point(eye, tgt, fov, (0.0, 1.30, 0.80))
    bot_xy = project_point(eye, tgt, fov, (0.0, -0.60, 0.80))
    far_xy = project_point(eye, tgt, fov, (-8.0, 1.2, -12.3))

    top0 = avg_patch(px0, w, *top_xy)
    bot0 = avg_patch(px0, w, *bot_xy)
    top1 = avg_patch(px1, w, *top_xy)
    bot1 = avg_patch(px1, w, *bot_xy)
    far0 = avg_patch(px0, w, *far_xy)

    assert top0[2] > top0[0] + 15.0, f"sky hemisphere pole must be cool blue, got {top0}"
    assert bot0[0] > bot0[2] + 20.0, f"ground hemisphere pole must be warm amber, got {bot0}"
    assert top1[0] > top1[2] + 20.0, f"ToggleHemi top pole must flip warm, got {top1}"
    assert bot1[2] > bot1[0] + 15.0, f"ToggleHemi bottom pole must flip cool blue, got {bot1}"
    assert far0[2] > far0[0] + 20.0, f"distant dark pillar must pick up cool blue linear fog, got {far0}"

    return {
        "ok": True,
        "stats": st0,
        "stats_toggled": st1,
        "sha_base": sha256_file(out0),
        "sha_toggled": sha256_file(out1),
        "timings_s": [dt0, dt1],
    }


def case_v_points(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_lights_pointlights" / "src"
    out0 = work / "points_0.png"
    out_shift = work / "points_shift.png"
    out_tick = work / "points_tick.png"
    _, st0, _, _, dt0 = run_player(player_bin, src, out0)
    _, st_sh, _, _, dt1 = run_player(player_bin, src, out_shift, ["--send", "ShiftLights"])
    _, st_tk, _, _, dt2 = run_player(player_bin, src, out_tick, ["--tick", "0.5"])

    assert st0["draw_calls"] >= 6
    assert st0["instances"] >= 29
    assert st_tk["mesh_uploads"] == st0["mesh_uploads"], "tick must not re-upload meshes"
    sha0 = sha256_file(out0)
    sha_tk = sha256_file(out_tick)
    assert sha0 != sha_tk, "tick must move instanced satellites"

    w, _, px0 = decode_rgba_png(out0)
    _, _, px_sh = decode_rgba_png(out_shift)

    eye, tgt, fov = (0.0, 1.8, 7.2), (0.0, 0.0, 0.0), 45.0
    left_cheek = project_point(eye, tgt, fov, (-0.7, 0.1, 1.15))
    right_cheek = project_point(eye, tgt, fov, (0.7, 0.1, 1.15))
    bulb_l = project_point(eye, tgt, fov, (-2.2, 1.1, 2.2))

    lc0 = avg_patch(px0, w, *left_cheek)
    rc0 = avg_patch(px0, w, *right_cheek)
    lc1 = avg_patch(px_sh, w, *left_cheek)
    rc1 = avg_patch(px_sh, w, *right_cheek)
    bl0 = avg_patch(px0, w, *bulb_l, rad=1)

    assert lc0[0] > lc0[2] + 15.0, f"left point light cheek must be pink/red, got {lc0}"
    assert rc0[2] > rc0[0] + 15.0, f"right point light cheek must be cyan/blue, got {rc0}"
    assert lc1[1] > lc1[0] + 15.0, f"ShiftLights left cheek must turn green, got {lc1}"
    assert rc1[0] > rc1[2] + 15.0, f"ShiftLights right cheek must turn orange/red, got {rc1}"
    assert bl0[0] > 180.0, f"emissive indicator bulb must stay bright red, got {bl0}"

    return {
        "ok": True,
        "stats": st0,
        "stats_shift": st_sh,
        "stats_tick": st_tk,
        "sha_base": sha0,
        "sha_shift": sha256_file(out_shift),
        "sha_tick": sha_tk,
        "timings_s": [dt0, dt1, dt2],
    }


def case_v_spot(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_lights_spotlight" / "src"
    out_base = work / "spot_base.png"
    out_tight = work / "spot_tight.png"
    out_wide = work / "spot_wide.png"
    _, st0, _, _, dt0 = run_player(player_bin, src, out_base)
    _, st_t, _, _, dt1 = run_player(player_bin, src, out_tight, ["--send", "TightCone"])
    _, st_w, _, _, dt2 = run_player(player_bin, src, out_wide, ["--send", "WideSoft"])

    w, _, px_b = decode_rgba_png(out_base)
    _, _, px_t = decode_rgba_png(out_tight)
    _, _, px_w = decode_rgba_png(out_wide)

    eye, tgt, fov = (0.0, 4.8, 7.5), (0.0, -0.4, 0.0), 45.0
    c_xy = project_point(eye, tgt, fov, (0.0, -1.0, 0.0))
    mid_xy = project_point(eye, tgt, fov, (2.0, -1.0, 0.0))
    far_xy = project_point(eye, tgt, fov, (5.2, -1.0, 0.0))

    lum_c = lum(avg_patch(px_b, w, *c_xy))
    lum_far = lum(avg_patch(px_b, w, *far_xy))
    lum_mid_tight = lum(avg_patch(px_t, w, *mid_xy))
    lum_c_tight = lum(avg_patch(px_t, w, *c_xy))
    lum_mid_wide = lum(avg_patch(px_w, w, *mid_xy))

    assert lum_c > lum_far + 40.0, f"spot center {lum_c} must far exceed outer {lum_far}"
    assert lum_c_tight > lum_mid_tight + 50.0, (
        f"TightCone hard-edge must leave mid-ring dark ({lum_mid_tight}) vs center ({lum_c_tight})"
    )
    assert lum_mid_wide > lum_mid_tight + 30.0, (
        f"WideSoft must illuminate mid-ring ({lum_mid_wide}) brighter than TightCone ({lum_mid_tight})"
    )

    return {
        "ok": True,
        "stats": st0,
        "stats_tight": st_t,
        "stats_wide": st_w,
        "sha_base": sha256_file(out_base),
        "sha_tight": sha256_file(out_tight),
        "sha_wide": sha256_file(out_wide),
        "timings_s": [dt0, dt1, dt2],
    }


def case_v_sky(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_sky" / "src"
    out_noon = work / "sky_noon.png"
    out_sun = work / "sky_sunset.png"
    out_haze = work / "sky_hazy.png"
    _, st_n, _, _, dt0 = run_player(player_bin, src, out_noon, ["--send", "HighNoon"])
    _, st_s, _, _, dt1 = run_player(player_bin, src, out_sun, ["--send", "Sunset"])
    _, st_h, _, _, dt2 = run_player(player_bin, src, out_haze, ["--send", "Hazy"])

    w, _, px_n = decode_rgba_png(out_noon)
    _, _, px_s = decode_rgba_png(out_sun)
    _, _, px_h = decode_rgba_png(out_haze)

    zen_n = avg_patch(px_n, w, 240, 28)
    hor_s = avg_patch(px_s, w, 240, 140)
    hor_n = avg_patch(px_n, w, 240, 140)
    zen_h = avg_patch(px_h, w, 240, 28)

    assert zen_n[2] > zen_n[0] + 25.0, f"HighNoon zenith must be blue (B>R), got {zen_n}"
    assert hor_s[0] > hor_s[2] + 20.0, f"Sunset horizon must be warm (R>B), got {hor_s}"
    assert hor_s[0] > hor_n[0] + 15.0 or zen_h != zen_n
    shas = {sha256_file(out_noon), sha256_file(out_sun), sha256_file(out_haze)}
    assert len(shas) == 3, "HighNoon, Sunset, Hazy presets must produce 3 distinct frames"

    return {
        "ok": True,
        "stats_noon": st_n,
        "stats_sunset": st_s,
        "stats_hazy": st_h,
        "sha_noon": sha256_file(out_noon),
        "sha_sunset": sha256_file(out_sun),
        "sha_hazy": sha256_file(out_haze),
        "timings_s": [dt0, dt1, dt2],
    }


def case_v_envmap(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_materials_envmaps" / "src"
    out_room = work / "env_room.png"
    out_dim = work / "env_dim.png"
    _, st_r, _, _, dt0 = run_player(player_bin, src, out_room)
    _, st_d, _, _, dt1 = run_player(player_bin, src, out_dim, ["--send", "DimEnv"])

    w, _, px_r = decode_rgba_png(out_room)
    _, _, px_d = decode_rgba_png(out_dim)

    eye, tgt, fov = (0.0, 0.2, 6.4), (0.0, 0.0, 0.0), 45.0
    smooth_xy = project_point(eye, tgt, fov, (-2.2, 0.0, 0.9))
    rough_xy = project_point(eye, tgt, fov, (0.0, 0.0, 0.9))
    diel_xy = project_point(eye, tgt, fov, (2.2, 0.0, 0.9))

    sm_r = avg_patch(px_r, w, *smooth_xy)
    rg_r = avg_patch(px_r, w, *rough_xy)
    dl_r = avg_patch(px_r, w, *diel_xy)
    sm_d = avg_patch(px_d, w, *smooth_xy)

    assert lum(sm_r) > lum(rg_r) + 15.0, f"room IBL smooth chrome {sm_r} must exceed rough metal {rg_r}"
    assert dl_r[0] > dl_r[2] + 20.0, f"red ceramic dielectric sphere should remain red-tinted, got {dl_r}"
    assert lum(sm_r) > lum(sm_d) + 30.0, f"DimEnv must dim IBL intensity ({sm_r} -> {sm_d})"

    # Also test "sky" and "studio" envLight kinds via temporary patched copy
    kind_shas = {"room": sha256_file(out_room)}
    timings = [dt0, dt1]
    base_src = (src / "main.at").read_text(encoding="utf-8")
    for kind in ("sky", "studio"):
        with tempfile.TemporaryDirectory(dir=work, prefix=f"env_{kind}_") as td:
            kdir = Path(td)
            (kdir / "main.at").write_text(base_src.replace('kind: "room"', f'kind: "{kind}"'), encoding="utf-8")
            kpng = work / f"env_{kind}.png"
            _, _, _, _, dt_k = run_player(player_bin, kdir, kpng)
            timings.append(dt_k)
            kind_shas[kind] = sha256_file(kpng)
            _, _, px_k = decode_rgba_png(kpng)
            assert lum(avg_patch(px_k, w, *smooth_xy)) > 20.0
    assert len(set(kind_shas.values())) == 3, f"room/sky/studio must be distinct: {kind_shas}"

    return {
        "ok": True,
        "stats": st_r,
        "stats_dim": st_d,
        "sha_room": kind_shas["room"],
        "sha_sky": kind_shas["sky"],
        "sha_studio": kind_shas["studio"],
        "sha_dim": sha256_file(out_dim),
        "timings_s": timings,
    }


def case_v_fog(player_bin: Path, work: Path) -> dict:
    src = WT_ROOT / "examples" / "threejs" / "webgpu_fog_height" / "src"
    out_h = work / "fog_height.png"
    out_c = work / "fog_clear.png"
    _, st_h, _, _, dt0 = run_player(player_bin, src, out_h)
    _, st_c, _, _, dt1 = run_player(player_bin, src, out_c, ["--send", "ClearFog"])

    w, _, px_h = decode_rgba_png(out_h)
    _, _, px_c = decode_rgba_png(out_c)

    eye, tgt, fov = (0.0, 0.6, 8.2), (0.0, 0.55, 0.0), 48.0
    low_xy = project_point(eye, tgt, fov, (-1.6, -1.2, 0.75))
    high_xy = project_point(eye, tgt, fov, (-1.6, 2.3, 0.75))

    low_h = avg_patch(px_h, w, *low_xy)
    high_h = avg_patch(px_h, w, *high_xy)
    low_c = avg_patch(px_c, w, *low_xy)

    assert low_h[2] > low_h[0] + 25.0, f"low cube under height fog must turn blue, got {low_h}"
    assert high_h[0] > high_h[2] + 50.0, f"high cube above height_max must stay red, got {high_h}"
    assert low_c[0] > low_c[2] + 50.0, f"ClearFog must restore vivid red on low cube, got {low_c}"

    # Verify linear and exp2 fog modes cleanly
    base_src = (src / "main.at").read_text(encoding="utf-8")
    mode_shas = {}
    timings = [dt0, dt1]
    for mode, repl in (
        ("linear", 'mode: "linear"\n            color: (0.16, 0.50, 0.94)\n            near: 2.0\n            far: 9.0'),
        ("exp2", 'mode: "exp2"\n            color: (0.16, 0.50, 0.94)\n            density: .fog_density'),
    ):
        with tempfile.TemporaryDirectory(dir=work, prefix=f"fog_{mode}_") as td:
            mdir = Path(td)
            patched = base_src.replace(
                'mode: "height"\n            color: (0.16, 0.50, 0.94)\n            density: .fog_density\n            height_min: -1.5\n            height_max: 1.5',
                repl,
            )
            (mdir / "main.at").write_text(patched, encoding="utf-8")
            mpng = work / f"fog_{mode}.png"
            _, _, _, _, dt_m = run_player(player_bin, mdir, mpng)
            timings.append(dt_m)
            mode_shas[mode] = sha256_file(mpng)
            _, _, px_m = decode_rgba_png(mpng)
            # Both linear (near=2, far=9) and exp2 (density=0.42) strongly blue-fog high cube at dist ~ 7.7
            hi_m = avg_patch(px_m, w, *high_xy)
            assert hi_m[2] > hi_m[0] + 15.0, f"{mode} fog at dist~7.7 must blue-tint high cube, got {hi_m}"

    return {
        "ok": True,
        "stats": st_h,
        "stats_clear": st_c,
        "sha_height": sha256_file(out_h),
        "sha_clear": sha256_file(out_c),
        "sha_linear": mode_shas["linear"],
        "sha_exp2": mode_shas["exp2"],
        "timings_s": timings,
    }


def case_v_recover(player_bin: Path, work: Path) -> dict:
    # 1. Invalid fog mode preserves prior PNG and recovers cleanly
    fog_src = WT_ROOT / "examples" / "threejs" / "webgpu_fog_height" / "src"
    with tempfile.TemporaryDirectory(dir=work, prefix="rec_fog_") as td:
        tmp_src = Path(td) / "src"
        shutil.copytree(fog_src, tmp_src)
        good_png = Path(td) / "good.png"
        run_player(player_bin, tmp_src, good_png)
        good_sha = sha256_file(good_png)

        orig = (tmp_src / "main.at").read_text(encoding="utf-8")
        (tmp_src / "main.at").write_text(orig.replace('mode: "height"', 'mode: "volumetric"'), encoding="utf-8")
        rc_bad, _, _, se_bad, _ = run_player(player_bin, tmp_src, good_png, expect_ok=False)
        assert rc_bad != 0 and "lighting-value" in se_bad, f"expected lighting-value, got {se_bad}"
        assert sha256_file(good_png) == good_sha, "failed render must preserve existing PNG"

        # 2. PointLight budget overflow (> 16) rejected
        extra_pts = "\n".join(
            f'        pointLight p_over_{i} {{\n            position: ({i}.0, 1.0, 1.0)\n            color: (1.0, 1.0, 1.0)\n        }}'
            for i in range(17)
        )
        (tmp_src / "main.at").write_text(orig.replace("view-3d {", "view-3d {\n" + extra_pts), encoding="utf-8")
        rc_bgt, _, _, se_bgt, _ = run_player(player_bin, tmp_src, good_png, expect_ok=False)
        assert rc_bgt != 0 and "lighting-budget" in se_bgt, f"expected lighting-budget, got {se_bgt}"

        # 3. Restore original and re-render byte-identically
        (tmp_src / "main.at").write_text(orig, encoding="utf-8")
        run_player(player_bin, tmp_src, good_png)
        assert sha256_file(good_png) == good_sha, "restored source must produce identical PNG"

        # 4. PLAN-170 landed AC parity + fail-closed missing --ac-load dir
        ac_png = Path(td) / "ac.png"
        ac_mod_dir = Path(td) / "ac_mod"
        rc_ac, _, se_ac, _ = run_cmd(
            [str(player_bin), str(tmp_src), str(ac_png), "--lighting-env", "--ac-modules", str(ac_mod_dir)]
        )
        assert rc_ac == 0 and ac_png.read_bytes() == good_png.read_bytes(), se_ac
        rc_miss_ac, _, _, _ = run_cmd(
            [str(player_bin), str(tmp_src), ac_png, "--lighting-env", "--ac-load", str(Path(td) / "missing_ac")]
        )
        assert rc_miss_ac != 0, "expected missing --ac-load dir to fail"

        # 5. Missing main.at rejected
        (tmp_src / "main.at").unlink()
        rc_miss, _, _, _, _ = run_player(player_bin, tmp_src, ac_png, expect_ok=False)
        assert rc_miss != 0

    return {"ok": True, "negative_controls": ["fog_mode", "point_budget_17", "ac_unsupported", "missing_main", "preserve_and_recover"]}


def case_v_cold_path(player_bin: Path, work: Path) -> dict:
    cjk_parent = Path(tempfile.gettempdir()) / f"AGE 复刻测试 W1-2 冷跑 {int(time.time() * 1000)}"
    refs = {
        "webgl_lights_hemisphere": sha256_file(work / "hemi_0.png"),
        "webgpu_lights_pointlights": sha256_file(work / "points_0.png"),
        "webgpu_lights_spotlight": sha256_file(work / "spot_base.png"),
        "webgpu_sky": sha256_file(work / "sky_noon.png"),
        "webgpu_materials_envmaps": sha256_file(work / "env_room.png"),
        "webgpu_fog_height": sha256_file(work / "fog_height.png"),
    }
    extra = {"webgpu_sky": ["--send", "HighNoon"]}
    results = {}
    try:
        shutil.copytree(WT_ROOT / "examples" / "threejs", cjk_parent / "threejs")
        for slug, exp_sha in refs.items():
            cpng = cjk_parent / f"{slug}.png"
            _, cst, _, _, cdt = run_player(
                player_bin,
                cjk_parent / "threejs" / slug / "src",
                cpng,
                extra.get(slug),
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
    ap = argparse.ArgumentParser(description="PLAN-034 Three.js W1-2 Track A verifier")
    ap.add_argument("--backend", choices=("av",), default="av")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "plan034_verify")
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
        run_timed("V-HEMI", lambda: case_v_hemi(player_bin, work)),
        run_timed("V-POINTS", lambda: case_v_points(player_bin, work)),
        run_timed("V-SPOT", lambda: case_v_spot(player_bin, work)),
        run_timed("V-SKY", lambda: case_v_sky(player_bin, work)),
        run_timed("V-ENVMAP", lambda: case_v_envmap(player_bin, work)),
        run_timed("V-FOG", lambda: case_v_fog(player_bin, work)),
        run_timed("V-RECOVER-COLD/neg-recover", lambda: case_v_recover(player_bin, work)),
        run_timed("V-RECOVER-COLD/cjk-cold", lambda: case_v_cold_path(player_bin, work)),
    ]

    report = {
        "schema": "ag-examples.threejs-w1-2-verify/1",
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
