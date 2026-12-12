#!/usr/bin/env python3
"""Exercise the W3-1 examples through the AV scene player."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import math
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
    "webgl_batch_lod_bvh": 8,
    "webgl_geometry_terrain_raycast": 37,
    "webgpu_lights_clustered_city": 63,
}


@dataclass
class Frame:
    png: Path
    large_scene: dict
    interaction: dict
    stats: dict
    seconds: float

    def pixels(self):
        return decode_rgba_png(self.png)


def require_catalog(catalog):
    found = {meta["id"].removeprefix("threejs/") for meta in catalog}
    if found != set(DEMO_IDS) or len(catalog) != len(DEMO_IDS):
        raise ValueError(f"W3-1 catalog differs from the frozen IDs: {sorted(found)}")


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
        if meta.get("plan") != "PLAN-044" and meta.get("wave") != "W3-1":
            continue
        name = manifest.parent.name
        identity = meta["upstream_r187"]
        assert meta["id"] == f"threejs/{name}" and meta["backends"] == ["av"], meta
        assert meta["plan"] == "PLAN-044" and meta["wave"] == "W3-1", meta
        assert "age3d.large-scene-perf.v1" in meta["upstream_contracts"], meta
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
            raise AssertionError("the W3-1 catalog accepted a missing example")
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
    large_json = out / f"{case}-large.json"
    inter_json = out / f"{case}-inter.json"
    stats_json = out / f"{case}-stats.json"
    result = subprocess.run(
        [
            str(player),
            str(project),
            str(png),
            "--large-scene",
            *flags,
            "--large-scene-json",
            str(large_json),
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
    assert result.returncode == 0 and "backend=av" in result.stdout and "profile=age3d.large-scene-perf.v1" in result.stdout, (
        case,
        result.returncode,
        result.stdout,
        result.stderr,
    )
    large_scene = json.loads(large_json.read_bytes())
    assert large_scene["profile"] == "age3d.large-scene-perf.v1", large_scene
    return Frame(
        png,
        large_scene,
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
    # 1. webgl_batch_lod_bvh
    batch_idle = frame("batch-idle")
    batch_nocull = frame("batch-nocull")
    batch_pick = frame("batch-pick")
    knots_idle = batch_idle.large_scene["batched_meshes"]["knots"]
    knots_nocull = batch_nocull.large_scene["batched_meshes"]["knots"]
    assert knots_idle["total_instances"] == 4096, knots_idle
    assert 0 < knots_idle["visible_instances"] < 4096, knots_idle
    assert knots_nocull["visible_instances"] == 4096, knots_nocull
    assert knots_idle["lod0_count"] > 0 and knots_idle["lod1_count"] > 0 and knots_idle["lod2_count"] > 0, knots_idle
    assert batch_idle.stats["draw_calls"] <= 6, batch_idle.stats
    picks = [p for p in batch_pick.interaction["picks"] if p["hit"]]
    assert picks, f"expected at least one BVH raycast hit on knots: {batch_pick.interaction}"
    assert batch_pick.large_scene["batched_meshes"]["knots"]["bvh_nodes_visited"] < 4096

    # 2. webgl_geometry_terrain_raycast + voxelChunk3d
    terr_left = frame("terrain-left")
    terr_right = frame("terrain-right")
    terr_voxel = frame("terrain-voxel")
    pick_l = terr_left.interaction["picks"][0]
    pick_r = terr_right.interaction["picks"][0]
    assert pick_l["hit"] and pick_r["hit"], (pick_l, pick_r)
    assert math.dist(pick_l["point"], pick_r["point"]) > 1.0, (pick_l, pick_r)
    outcrop = terr_left.large_scene["voxel_chunks"]["outcrop"]
    assert 0 < outcrop["emitted_quads"] < outcrop["naive_quads"], outcrop
    outcrop_after = terr_voxel.large_scene["voxel_chunks"]["outcrop"]
    assert outcrop_after["solid_voxels"] == outcrop["solid_voxels"] + 1, (outcrop, outcrop_after)
    assert pixel_diff_sum(terr_left, terr_voxel) > 0

    # 3. webgpu_lights_clustered_city
    city_idle = frame("city-idle")
    city_step = frame("city-step")
    city_low = frame("city-low")
    assert city_idle.large_scene["clustered_lights"]["city_lights"]["total_lights"] == 128
    assert city_low.large_scene["clustered_lights"]["city_lights"]["total_lights"] == 16
    assert pixel_diff_sum(city_idle, city_step) > 5000
    assert pixel_diff_sum(city_idle, city_low) > 20000

    if controls:
        cold, normal = frame("batch-cold"), batch_idle
        assert cold.png.read_bytes() == normal.png.read_bytes()
        assert cold.large_scene == normal.large_scene

    return {
        "batch_visible": knots_idle["visible_instances"],
        "batch_bvh_visited": batch_pick.large_scene["batched_meshes"]["knots"]["bvh_nodes_visited"],
        "terrain_pick_dist": round(math.dist(pick_l["point"], pick_r["point"]), 3),
        "voxel_reduction_ratio": round(outcrop["reduction_ratio"], 4),
        "city_lights": 128,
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
        [str(player), str(edited), str(png), "--large-scene"],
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
        parser.error(f"Supply the PLAN-186 player with --player-bin: {player}")
    if args.controls and out.is_relative_to(ROOT):
        parser.error("The cold path requires an --out directory outside the repository")

    start = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    batch, terrain, city = (THREEJS / name / "src" for name in DEMO_IDS)
    variants = {
        "batch-idle": (batch, []),
        "batch-nocull": (batch, ["--large-scene-command", '{"command":"ToggleCulling","id":"knots","enabled":false}']),
        "batch-pick": (
            batch,
            [
                "--pointer-down", "200,140",
                "--pointer-down", "240,160",
                "--pointer-down", "280,180",
            ],
        ),
        "terrain-left": (terrain, ["--pointer-down", "180,185"]),
        "terrain-right": (terrain, ["--pointer-down", "300,185"]),
        "terrain-voxel": (
            terrain,
            [
                "--pointer-down", "180,185",
                "--large-scene-command", '{"command":"SetVoxel","id":"outcrop","x":5,"y":7,"z":5,"block":4}',
            ],
        ),
        "city-idle": (city, []),
        "city-step": (city, ["--step", "0.5"]),
        "city-low": (city, ["--large-scene-command", '{"command":"SetLightCount","id":"city_lights","count":16}']),
    }
    if args.controls:
        cold = out / "仓外 大场景" / "合批 示例"
        cold.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(batch / "main.at", cold / "main.at")
        variants["batch-cold"] = (cold, [])

    with ThreadPoolExecutor(max_workers=4) as pool:
        gallery = pool.submit(check_coverage, args.controls)
        requests = {
            name: pool.submit(run_player, player, out, name, source, flags)
            for name, (source, flags) in variants.items()
        }
        outcomes = check_frames(lambda name: requests[name].result(), args.controls)
        frames = {name: request.result() for name, request in requests.items()}
        if args.controls:
            bad_lights = pool.submit(
                reject_change,
                player,
                out,
                "over-lights",
                city,
                frames["city-idle"],
                "count: 128",
                "count: 257",
                "city_lights.count requires",
            )
            bad_lod = pool.submit(
                reject_change,
                player,
                out,
                "bad-lod",
                batch,
                frames["batch-idle"],
                "lod_distances: [14.0, 30.0]",
                "lod_distances: [30.0, 14.0]",
                "knots.lod_distances requires",
            )
            outcomes["rejection"] = [bad_lights.result(), bad_lod.result()]
        outcomes["coverage"] = gallery.result()

    outcomes["frame_seconds"] = {name: round(frame.seconds, 3) for name, frame in frames.items()}
    outcomes["controls"] = args.controls
    outcomes["total_seconds"] = round(time.perf_counter() - start, 3)
    (out / "verify-w3-1-report.json").write_text(json.dumps(outcomes, indent=2) + "\n", encoding="utf-8")
    print(f"W3-1 gallery PASS ({outcomes['total_seconds']:.3f}s, {out})")


if __name__ == "__main__":
    main()
