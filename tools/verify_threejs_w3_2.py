#!/usr/bin/env python3
"""Exercise the W3-2 compute-particles and custom-WGSL examples through the AV scene player."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from verify_threejs_w1_1 import DEFAULT_PLAYER_BIN, decode_rgba_png


ROOT = Path(__file__).resolve().parents[1]
THREEJS = ROOT / "examples/threejs"
COVERAGE = ROOT / "docs/design/threejs-r187-coverage.md"
R187 = "7e89746a687bb88271253698fa108b1dd59825d0"
COVERAGE_SHA = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"
DEMO_IDS = {
    "webgpu_compute_points": 24,
    "webgpu_particles_soft": 132,
}


@dataclass
class Frame:
    png: Path
    compute_shader: dict
    interaction: dict
    stats: dict
    seconds: float

    def pixels(self):
        return decode_rgba_png(self.png)


def require_catalog(catalog):
    found = {meta["id"].removeprefix("threejs/") for meta in catalog}
    if found != set(DEMO_IDS) or len(catalog) != len(DEMO_IDS):
        raise ValueError(f"W3-2 catalog differs from the frozen IDs: {sorted(found)}")


def check_coverage(controls):
    start = time.perf_counter()
    assert hashlib.sha256(COVERAGE.read_bytes()).hexdigest() == COVERAGE_SHA
    upstream = {
        name: (int(index), digest)
        for index, name, digest in re.findall(
            r"^\| (\d+) / \[(\w+)\]\([^\n)]+\) \| ([0-9a-f]{64})",
            COVERAGE.read_text(encoding="utf-8"),
            flags=re.M,
        )
        if name in DEMO_IDS
    }
    catalog = []
    for manifest in THREEJS.glob("*/example.json"):
        meta = json.loads(manifest.read_bytes())
        if meta.get("plan") != "PLAN-045" and meta.get("wave") != "W3-2":
            continue
        name = manifest.parent.name
        identity = meta["upstream_r187"]
        assert meta["id"] == f"threejs/{name}" and meta["backends"] == ["av"], meta
        assert meta["plan"] == "PLAN-045" and meta["wave"] == "W3-2", meta
        assert "age3d.compute-custom-wgsl.v1" in meta["upstream_contracts"], meta
        assert (identity["number"], identity["html_sha256"]) == upstream[name] and identity["number"] == DEMO_IDS[name], identity
        assert identity["commit"] == R187 and identity["coverage_doc_sha256"] == COVERAGE_SHA, identity
        assert (identity["r187_full_coverage_count"], identity["r187_total_entries"]) == (0, 621), identity
        assert meta["assets"] == {"procedural_only": True, "external_assets": []}, meta
        source = (manifest.parent / "src/main.at").read_text(encoding="utf-8")
        assert f"node {meta['entry_node']} {{" in source, meta
        catalog.append(meta)
    require_catalog(catalog)
    if controls:
        try:
            require_catalog(catalog[:-1])
        except ValueError:
            pass
        else:
            raise AssertionError("the W3-2 catalog accepted a missing example")
    gallery = subprocess.run(
        [sys.executable, str(ROOT / "tools/gallery.py"), "validate", "--all"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=9,
    )
    assert gallery.returncode == 0, gallery.stdout + gallery.stderr
    assert "12 logical IDs, 22 subentries, 6 engine locks" in gallery.stdout, gallery.stdout
    return {"gallery": [12, 22, 6], "verified_demos": len(catalog), "seconds": time.perf_counter() - start}


def run_player(player, out, case, project, flags):
    start = time.perf_counter()
    png = out / f"{case}.png"
    cs_json = out / f"{case}-cs.json"
    inter_json = out / f"{case}-inter.json"
    stats_json = out / f"{case}-stats.json"
    result = subprocess.run(
        [
            str(player),
            str(project),
            str(png),
            "--compute-shader",
            *flags,
            "--compute-shader-json",
            str(cs_json),
            "--interaction-json",
            str(inter_json),
            "--stats-json",
            str(stats_json),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
    )
    assert result.returncode == 0 and "backend=av" in result.stdout and "profile=age3d.compute-custom-wgsl.v1" in result.stdout, (
        case,
        result.returncode,
        result.stdout,
        result.stderr,
    )
    cs = json.loads(cs_json.read_bytes())
    assert cs["profile"] == "age3d.compute-custom-wgsl.v1", cs
    return Frame(
        png,
        cs,
        json.loads(inter_json.read_bytes()),
        json.loads(stats_json.read_bytes()),
        time.perf_counter() - start,
    )


def pixel_diff_sum(before, after):
    w1, h1, p1 = before.pixels()
    w2, h2, p2 = after.pixels()
    assert (w1, h1) == (w2, h2)
    return sum(
        abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
        for a, b in zip(p1, p2)
    )


def check_frames(frame, controls):
    # 1. webgpu_compute_points (131k compute particles + custom WGSL + hologram + retain-last-good)
    pts_idle = frame("pts-idle")
    pts_step = frame("pts-step")
    pts_bad = frame("pts-bad")
    pts_rec = frame("pts-recover")

    galaxy_idle = pts_idle.compute_shader["compute_particles"]["galaxy"]
    galaxy_step = pts_step.compute_shader["compute_particles"]["galaxy"]
    assert galaxy_idle["count"] == 131_072, galaxy_idle
    assert galaxy_step["dispatches"] > galaxy_idle["dispatches"], (galaxy_idle, galaxy_step)
    assert pts_idle.stats["active_particles"] == 131_072, pts_idle.stats
    assert pixel_diff_sum(pts_idle, pts_step) > 5000

    core_idle = pts_idle.compute_shader["custom_materials"]["core"]
    ring_idle = pts_idle.compute_shader["custom_materials"]["ring"]
    assert core_idle["compile_ok"] and not core_idle["fallback_active"], core_idle
    assert ring_idle["compile_ok"] and ring_idle["preset"] == "hologram", ring_idle

    core_bad = pts_bad.compute_shader["custom_materials"]["core"]
    assert not core_bad["compile_ok"] and core_bad["fallback_active"], core_bad
    assert core_bad["compile_errors"] == 1 and core_bad["last_error"], core_bad
    # Retained previous valid custom sphere matches pts_idle closely (no blanking/crash)
    assert pixel_diff_sum(pts_idle, pts_bad) < 2000, "retained last-good pipeline should preserve scene"

    core_rec = pts_rec.compute_shader["custom_materials"]["core"]
    assert core_rec["compile_ok"] and not core_rec["fallback_active"] and core_rec["last_error"] is None, core_rec
    assert pixel_diff_sum(pts_idle, pts_rec) > 10000

    # 2. webgpu_particles_soft (soft_quads depth fade + water custom WGSL)
    soft_idle = frame("soft-idle")
    soft_hard = frame("soft-hard")
    mist_idle = soft_idle.compute_shader["compute_particles"]["mist"]
    mist_hard = soft_hard.compute_shader["compute_particles"]["mist"]
    assert mist_idle["mode"] == "soft_quads" and mist_idle["soft_depth_range"] == 1.5, mist_idle
    assert mist_hard["soft_depth_range"] == 0.0, mist_hard
    assert soft_idle.compute_shader["custom_materials"]["basin"]["compile_ok"]
    assert pixel_diff_sum(soft_idle, soft_hard) > 1000

    if controls:
        cold, normal = frame("pts-cold"), pts_idle
        assert cold.png.read_bytes() == normal.png.read_bytes()
        assert cold.compute_shader == normal.compute_shader

    return {
        "compute_points_count": galaxy_idle["count"],
        "compute_step_diff": pixel_diff_sum(pts_idle, pts_step),
        "bad_wgsl_errors": core_bad["compile_errors"],
        "bad_wgsl_fallback": core_bad["fallback_active"],
        "soft_fade_diff": pixel_diff_sum(soft_idle, soft_hard),
    }


def reject_change(player, out, name, project, old_frame, old_text, new_text, diagnostic):
    start = time.perf_counter()
    source = (project / "main.at").read_text(encoding="utf-8")
    assert old_text in source
    edited = out / f"{name}-source"
    edited.mkdir(exist_ok=True)
    (edited / "main.at").write_text(source.replace(old_text, new_text, 1), encoding="utf-8")
    png = out / f"{name}.png"
    png.write_bytes(old_frame.png.read_bytes())
    result = subprocess.run(
        [str(player), str(edited), str(png), "--compute-shader"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
    )
    assert result.returncode != 0 and diagnostic in result.stderr, (name, result.returncode, result.stderr)
    assert png.read_bytes() == old_frame.png.read_bytes(), name
    (edited / "main.at").write_text(source, encoding="utf-8")
    recovered = run_player(player, out, name, edited, [])
    assert recovered.png.read_bytes() == old_frame.png.read_bytes(), name
    return {"diagnostic": result.stderr.strip(), "seconds": time.perf_counter() - start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["av"], default="av")
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    args = parser.parse_args()
    player, out = args.player_bin.resolve(), args.out.resolve()
    if not player.is_file():
        parser.error(f"Supply the PLAN-187 player with --player-bin: {player}")
    if args.controls and out.is_relative_to(ROOT):
        parser.error("The cold path requires an --out directory outside the repository")

    start = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    pts, soft = (THREEJS / name / "src" for name in DEMO_IDS)
    bad_cmd = json.dumps({
        "command": "SetCustomWgsl",
        "id": "core",
        "wgsl_fragment": "return vec4<f32>(bad_unknown_ident, 0.0, 1.0);",
        "preset": "custom",
    })
    rec_cmd = json.dumps({
        "command": "SetCustomWgsl",
        "id": "core",
        "wgsl_fragment": "return vec4<f32>(0.15, 0.96, 0.35, 1.0);",
        "preset": "custom",
    })
    variants = {
        "pts-idle": (pts, []),
        "pts-step": (pts, ["--step", "0.25", "--step", "0.25"]),
        "pts-bad": (pts, ["--compute-shader-command", bad_cmd]),
        "pts-recover": (pts, ["--compute-shader-command", bad_cmd, "--compute-shader-command", rec_cmd]),
        "soft-idle": (soft, []),
        "soft-hard": (soft, ["--compute-shader-command", '{"command":"SetParticleSoftRange","id":"mist","soft_depth_range":0.0}']),
    }
    if args.controls:
        cold = out / "仓外 计算粒子" / "着色 示例"
        cold.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pts / "main.at", cold / "main.at")
        variants["pts-cold"] = (cold, [])

    with ThreadPoolExecutor(max_workers=4) as pool:
        gallery = pool.submit(check_coverage, args.controls)
        requests = {
            name: pool.submit(run_player, player, out, name, source, flags)
            for name, (source, flags) in variants.items()
        }
        outcomes = check_frames(lambda name: requests[name].result(), args.controls)
        frames = {name: request.result() for name, request in requests.items()}
        if args.controls:
            over_count = pool.submit(
                reject_change,
                player,
                out,
                "over-particles",
                pts,
                frames["pts-idle"],
                "count: 131072",
                "count: 1048577",
                "galaxy.count requires",
            )
            bad_mode = pool.submit(
                reject_change,
                player,
                out,
                "bad-mode",
                soft,
                frames["soft-idle"],
                'mode: "soft_quads"',
                'mode: "invalid"',
                "mist.mode requires",
            )
            outcomes["rejection"] = [over_count.result(), bad_mode.result()]
        outcomes["coverage"] = gallery.result()

    outcomes["frame_seconds"] = {name: round(frame.seconds, 3) for name, frame in frames.items()}
    outcomes["controls"] = args.controls
    outcomes["total_seconds"] = round(time.perf_counter() - start, 3)
    (out / "verify-w3-2-report.json").write_text(json.dumps(outcomes, indent=2) + "\n", encoding="utf-8")
    print(f"W3-2 gallery PASS ({outcomes['total_seconds']:.3f}s, {out})")


if __name__ == "__main__":
    main()
