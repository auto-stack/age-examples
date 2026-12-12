#!/usr/bin/env python3
"""Exercise the W3-4 3D Gaussian Splatting example (webgpu_gaussian_splat #43)."""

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
    "webgpu_gaussian_splat": 43,
}


@dataclass
class Frame:
    png: Path
    gaussian_splat: dict
    interaction: dict
    stats: dict
    seconds: float

    def pixels(self):
        return decode_rgba_png(self.png)


def require_catalog(catalog):
    found = {meta["id"].removeprefix("threejs/") for meta in catalog}
    if found != set(DEMO_IDS) or len(catalog) != len(DEMO_IDS):
        raise ValueError(f"W3-4 catalog differs from the frozen IDs: {sorted(found)}")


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
        if meta.get("plan") != "PLAN-047" and meta.get("wave") != "W3-4":
            continue
        name = manifest.parent.name
        identity = meta["upstream_r187"]
        assert meta["id"] == f"threejs/{name}" and meta["backends"] == ["av"], meta
        assert meta["plan"] == "PLAN-047" and meta["wave"] == "W3-4", meta
        assert "age3d.gaussian-splat.v1" in meta["upstream_contracts"], meta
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
            raise AssertionError("the W3-4 catalog accepted a missing example")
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
    gs_json = out / f"{case}-gs.json"
    inter_json = out / f"{case}-inter.json"
    stats_json = out / f"{case}-stats.json"
    result = subprocess.run(
        [
            str(player),
            str(project),
            str(png),
            "--gaussian-splat",
            *flags,
            "--gaussian-splat-json",
            str(gs_json),
            "--interaction-json",
            str(inter_json),
            "--stats-json",
            str(stats_json),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
    )
    assert result.returncode == 0 and "backend=av" in result.stdout and "profile=age3d.gaussian-splat.v1" in result.stdout, (
        case,
        result.returncode,
        result.stdout,
        result.stderr,
    )
    gs = json.loads(gs_json.read_bytes())
    assert gs["profile"] == "age3d.gaussian-splat.v1", gs
    return Frame(
        png,
        gs,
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
    gs_idle = frame("gs-idle")
    gs_unsorted = frame("gs-unsorted")
    gs_no_depth = frame("gs-no-depth")
    gs_orbit = frame("gs-orbit")
    gs_reset = frame("gs-reset")

    s0 = gs_idle.gaussian_splat["splats"]["hero_splat"]
    assert s0["preset"] == "sculpture", s0
    assert s0["count"] == 32768, s0
    assert s0["sort_mode"] == "gpu_radix", s0
    assert s0["depth_test"] is True, s0
    assert gs_idle.stats["draw_calls"] >= 3, gs_idle.stats
    assert gs_idle.stats["instances"] == 2, gs_idle.stats

    assert gs_unsorted.gaussian_splat["splats"]["hero_splat"]["sort_mode"] == "none"
    sort_diff = pixel_diff_sum(gs_idle, gs_unsorted)
    assert sort_diff > 5000, sort_diff

    assert gs_no_depth.gaussian_splat["splats"]["hero_splat"]["depth_test"] is False
    depth_diff = pixel_diff_sum(gs_idle, gs_no_depth)
    assert depth_diff > 5000, depth_diff

    orbit_diff = pixel_diff_sum(gs_idle, gs_orbit)
    assert orbit_diff > 20000, orbit_diff

    assert gs_reset.png.read_bytes() == gs_idle.png.read_bytes()
    assert gs_reset.gaussian_splat["splats"]["hero_splat"] == s0

    if controls:
        cold = frame("gs-cold")
        assert cold.png.read_bytes() == gs_idle.png.read_bytes()
        assert cold.gaussian_splat == gs_idle.gaussian_splat

    return {
        "splat_count": s0["count"],
        "draw_calls": gs_idle.stats["draw_calls"],
        "sort_diff": sort_diff,
        "depth_diff": depth_diff,
        "orbit_diff": orbit_diff,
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
        [str(player), str(edited), str(png), "--gaussian-splat"],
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
        parser.error(f"Supply the PLAN-189 player with --player-bin: {player}")
    if args.controls and out.is_relative_to(ROOT):
        parser.error("The cold path requires an --out directory outside the repository")

    start = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    gs_dir = THREEJS / "webgpu_gaussian_splat" / "src"
    variants = {
        "gs-idle": (gs_dir, []),
        "gs-unsorted": (
            gs_dir,
            [
                "--gaussian-splat-command",
                '{"command":"SetSplatParams","id":"hero_splat","splat_scale":1.35,"opacity_scale":1.0,"sort_mode":"none","depth_test":true}',
            ],
        ),
        "gs-no-depth": (
            gs_dir,
            [
                "--gaussian-splat-command",
                '{"command":"SetSplatParams","id":"hero_splat","splat_scale":1.15,"opacity_scale":1.0,"sort_mode":"gpu_radix","depth_test":false}',
            ],
        ),
        "gs-orbit": (
            gs_dir,
            [
                "--gaussian-splat-command",
                '{"command":"SetSplatPose","id":"hero_splat","position":[0.55,0.2,0.0],"rotation":[0.0,0.4,0.0],"scale":1.1}',
                "--look",
                "60,-10",
                "--step",
                "0.25",
            ],
        ),
        "gs-reset": (
            gs_dir,
            [
                "--gaussian-splat-command",
                '{"command":"SetSplatPose","id":"hero_splat","position":[0.55,0.2,0.0],"rotation":[0.0,0.4,0.0],"scale":1.1}',
                "--send",
                "Restart",
            ],
        ),
    }
    if args.controls:
        cold = out / "仓外 高斯泼溅" / "样例 路径"
        cold.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(gs_dir / "main.at", cold / "main.at")
        variants["gs-cold"] = (cold, [])

    with ThreadPoolExecutor(max_workers=4) as pool:
        gallery = pool.submit(check_coverage, args.controls)
        requests = {
            name: pool.submit(run_player, player, out, name, source, flags)
            for name, (source, flags) in variants.items()
        }
        outcomes = check_frames(lambda name: requests[name].result(), args.controls)
        frames = {name: request.result() for name, request in requests.items()}
        if args.controls:
            over_budget = pool.submit(
                reject_change,
                player,
                out,
                "over-splats",
                gs_dir,
                frames["gs-idle"],
                "count: 32768",
                "count: 600000",
                "hero_splat.count requires",
            )
            bad_sort = pool.submit(
                reject_change,
                player,
                out,
                "bad-sort-mode",
                gs_dir,
                frames["gs-idle"],
                'sort_mode: "gpu_radix"',
                'sort_mode: "cpu_slow"',
                "hero_splat.sort_mode requires",
            )
            outcomes["rejection"] = [over_budget.result(), bad_sort.result()]
        outcomes["coverage"] = gallery.result()

    outcomes["frame_seconds"] = {name: round(frame.seconds, 3) for name, frame in frames.items()}
    outcomes["controls"] = args.controls
    outcomes["total_seconds"] = round(time.perf_counter() - start, 3)
    (out / "verify-w3-4-report.json").write_text(json.dumps(outcomes, indent=2) + "\n", encoding="utf-8")
    print(f"W3-4 gallery PASS ({outcomes['total_seconds']:.3f}s, {out})")


if __name__ == "__main__":
    main()
