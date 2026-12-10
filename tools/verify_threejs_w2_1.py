#!/usr/bin/env python3
"""Exercise the W2-1 examples through the AV scene player."""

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

from verify_threejs_w1_1 import DEFAULT_PLAYER_BIN, decode_rgba_png, px_at


ROOT = Path(__file__).resolve().parents[1]
THREEJS = ROOT / "examples/threejs"
COVERAGE = ROOT / "docs/design/threejs-r187-coverage.md"
R187 = "7e89746a687bb88271253698fa108b1dd59825d0"
COVERAGE_SHA = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"
DEMO_IDS = {
    "webgl_interactive_cubes": 48,
    "webgl_instancing_raycast": 45,
    "misc_controls_orbit": 8,
    "misc_controls_pointerlock": 9,
    "misc_controls_fly": 6,
}


@dataclass
class Frame:
    png: Path
    witness: dict
    stats: dict
    seconds: float

    def pixels(self):
        return decode_rgba_png(self.png)


def require_catalog(catalog):
    found = {meta["id"].removeprefix("threejs/") for meta in catalog}
    if found != set(DEMO_IDS) or len(catalog) != len(DEMO_IDS):
        raise ValueError(f"W2-1 catalog differs from the frozen IDs: {sorted(found)}")


def check_coverage(controls):
    start = time.perf_counter()
    assert hashlib.sha256(COVERAGE.read_bytes()).hexdigest() == COVERAGE_SHA
    upstream = {
        name: (int(index), digest)
        for index, name, digest in re.findall(
            r"^\| (\d+) / \[(\w+)\]\([^\n)]+\) \| ([0-9a-f]{64})",
            COVERAGE.read_text(encoding="utf-8"), flags=re.M,
        )
        if name in DEMO_IDS
    }
    catalog = []
    for manifest in THREEJS.glob("*/example.json"):
        meta = json.loads(manifest.read_bytes())
        if meta.get("plan") != "PLAN-040" and meta.get("wave") != "W2-1":
            continue
        name = manifest.parent.name
        identity = meta["upstream_r187"]
        assert meta["id"] == f"threejs/{name}" and meta["backends"] == ["av"], meta
        assert meta["plan"] == "PLAN-040" and meta["wave"] == "W2-1", meta
        assert "IF-AGE-GFX-AV/W2-1" in meta["upstream_contracts"], meta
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
            raise AssertionError("the W2-1 catalog accepted a missing example")
    gallery = subprocess.run(
        [sys.executable, str(ROOT / "tools/gallery.py"), "validate", "--all"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=9,
    )
    assert gallery.returncode == 0, gallery.stdout + gallery.stderr
    assert "12 logical IDs, 22 subentries, 6 engine locks" in gallery.stdout, gallery.stdout
    return {"gallery": [12, 22, 6], "verified_demos": len(catalog), "seconds": time.perf_counter() - start}


def run_player(player, out, case, project, flags):
    start = time.perf_counter()
    png = out / f"{case}.png"
    witness = out / f"{case}.json"
    stats = out / f"{case}-stats.json"
    result = subprocess.run(
        [str(player), str(project), str(png), "--interaction-camera", *flags,
         "--interaction-json", str(witness), "--stats-json", str(stats)],
        capture_output=True, text=True, encoding="utf-8", timeout=9,
    )
    assert result.returncode == 0 and "backend=av" in result.stdout, (case, result.returncode, result.stdout, result.stderr)
    view = json.loads(witness.read_bytes())
    assert view["profile"] == "age3d.interaction-camera.v1", view
    return Frame(png, view, json.loads(stats.read_bytes()), time.perf_counter() - start)


def camera_distance(frame):
    camera = frame.witness["camera"]
    return math.dist(camera["eye"], camera["target"])


def orbit_azimuth(frame):
    eye, target = (frame.witness["camera"][key] for key in ("eye", "target"))
    return math.atan2(eye[0] - target[0], eye[2] - target[2])


def color_area(frame):
    _, _, pixels = frame.pixels()
    return sum(r > 95 and r > 1.45 * g and r > 1.75 * b for r, g, b, _ in pixels)


def changed_bounds(before, after):
    width, height, original = before.pixels()
    after_width, after_height, selected = after.pixels()
    assert (width, height) == (after_width, after_height)
    changes = [divmod(index, width) for index, (a, b) in enumerate(zip(original, selected)) if a != b]
    assert changes, "Selecting the instance did not change the frame"
    rows, columns = zip(*changes)
    return min(columns), min(rows), max(columns) + 1, max(rows) + 1


def assert_center_pick(pick):
    assert pick["hit"] and pick["node_id"] == "center" and pick["instance_id"] is None, pick
    assert math.dist(pick["point"], [0, 0, 0.75]) < 0.001, pick
    assert math.dist(pick["normal"], [0, 0, 1]) < 0.001 and abs(pick["distance"] - 7.25) < 0.001, pick


def check_frames(frame, controls):
    colors = []
    for name in ("cubes-idle", "cubes-hover", "cubes-click"):
        width, height, pixels = frame(name).pixels()
        assert (width, height) == (480, 320)
        colors.append(px_at(pixels, width, 240, 160))
    idle_color, hover_color, select_color = colors
    assert idle_color[2] > idle_color[0] and hover_color[0] > hover_color[2] and hover_color[1] > hover_color[2] * 2
    assert select_color[0] > select_color[1] * 2, select_color
    assert_center_pick(frame("cubes-hover").witness["picks"][0])
    assert_center_pick(frame("cubes-click").witness["picks"][0])
    miss = frame("cubes-miss")
    first_pick, blank_pick = miss.witness["picks"]
    assert_center_pick(first_pick)
    assert not blank_pick["hit"] and blank_pick["instance_id"] is None, blank_pick
    assert frame("cubes-click").png.read_bytes() == miss.png.read_bytes()
    view = frame("cubes-resize").witness
    assert view["physical_size"] == [1280, 720] and view["scale_factor"] == 1.5 and len(view["picks"]) == 2, view
    for pick in view["picks"]:
        assert_center_pick(pick)

    instances = frame("instances-click")
    hit = instances.witness["picks"][0]
    assert hit["hit"] and hit["node_id"] == "lattice" and hit["instance_id"] == 12 * 40 + 20, hit
    assert math.dist(hit["point"], [0, 0, 0.16]) < 0.002 and abs(hit["distance"] - 16.84) < 0.002, hit
    assert instances.stats["draw_calls"] == 1 and instances.stats["instances"] == 1000, instances.stats
    roi = changed_bounds(frame("instances-idle"), instances)
    assert 233 <= roi[0] < 240 < roi[2] <= 247 and 153 <= roi[1] < 160 < roi[3] <= 167, roi

    still, zero, orbit, limit = (frame(f"orbit-{name}") for name in ("idle", "zero", "drag", "limit"))
    assert still.witness["camera"] == zero.witness["camera"] and still.png.read_bytes() == zero.png.read_bytes()
    assert camera_distance(orbit) < camera_distance(still) - 1.0, orbit.witness
    assert orbit_azimuth(still) - orbit_azimuth(orbit) > 0.1, orbit.witness
    assert still.png.read_bytes() != orbit.png.read_bytes()
    position = limit.witness["camera"]
    pitch = math.asin((position["target"][1] - position["eye"][1]) / camera_distance(limit))
    assert abs(pitch - (-1.26)) < 0.002 and position["up"][1] > 0, position

    areas = {}
    for mode in ("fps", "fly"):
        original, moved = frame(f"{mode}-idle"), frame(f"{mode}-move")
        idle_area, moved_area = color_area(original), color_area(moved)
        assert idle_area > 0 and moved_area > idle_area * 1.2, (mode, idle_area, moved_area)
        start, end = original.witness["camera"], moved.witness["camera"]
        assert end["eye"][2] < start["eye"][2] - 0.6 and abs(end["target"][0] - end["eye"][0]) > 0.02, end
        assert (end["target"][1] - end["eye"][1]) / camera_distance(moved) > 0.015, end
        if mode == "fps":
            assert abs(end["eye"][1] - start["eye"][1]) < 0.001, end
            unlocked = frame("fps-unlocked").witness
            assert start == unlocked["camera"], unlocked
        else:
            assert end["eye"][1] > start["eye"][1] + 0.5 and abs(end["up"][0]) > 0.1, end
        areas[mode] = [idle_area, moved_area]

    follow = frame("follow").witness["camera"]
    expected_follow = 4.0 * (1.0 - math.exp(-12.0 * 0.1))
    assert abs(follow["target"][0] - expected_follow) < 0.001, follow
    assert abs(follow["eye"][0] - follow["target"][0]) < 0.001, follow
    if controls:
        cold, normal = frame("cubes-cold"), frame("cubes-click")
        assert cold.png.read_bytes() == normal.png.read_bytes()
        assert cold.witness == normal.witness
    return {"picked_instance": hit["instance_id"], "instance_roi": roi, "orbit_limit_pitch": pitch, "foreground_areas": areas}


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
        [str(player), str(edited), str(png), "--interaction-camera"],
        capture_output=True, text=True, encoding="utf-8", timeout=9,
    )
    assert result.returncode != 0 and diagnostic in result.stderr, (name, result.returncode, result.stderr)
    assert png.read_bytes() == old_frame.png.read_bytes(), name
    (edited / "main.at").write_text(source, encoding="utf-8")
    recovered = run_player(player, out, name, edited, [])
    assert recovered.png.read_bytes() == old_frame.png.read_bytes(), name
    assert recovered.witness == old_frame.witness, name
    return {"diagnostic": result.stderr.strip(), "seconds": time.perf_counter() - start}


FOLLOW = '''node FollowFixture {
    msg { Advance }
    model { var horizontal float = 0.0 }
    on { .Advance -> { .horizontal = 4.0 } }
    view-3d {
        cameraController3d camera {
            mode: "follow"
            target_node: "marker"
            damping: 12.0
        }
        primitive3d marker {
            kind: "box"
            position: (.horizontal, 0.0, 0.0)
        }
    }
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["av"], default="av")
    parser.add_argument("--controls", action="store_true", help="Check damaged inputs, catalog coverage and the cold path")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    args = parser.parse_args()
    player, out = args.player_bin.resolve(), args.out.resolve()
    if not player.is_file():
        parser.error(f"Supply the PLAN-175 player with --player-bin: {player}")
    if args.controls and out.is_relative_to(ROOT):
        parser.error("The cold path requires an --out directory outside the repository")

    start = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    cubes, instances, orbit, fps, fly = (THREEJS / name / "src" for name in DEMO_IDS)
    follow = out / "follow-source"
    follow.mkdir(exist_ok=True)
    (follow / "main.at").write_text(FOLLOW, encoding="utf-8")
    variants = {
        "cubes-idle": (cubes, []),
        "cubes-hover": (cubes, ["--pointer-move", "240,160"]),
        "cubes-click": (cubes, ["--pointer-down", "240,160"]),
        "cubes-miss": (cubes, ["--pointer-down", "240,160", "--pointer-down", "8,8"]),
        "cubes-resize": (cubes, [
            "--resize", "800x600", "--pointer-down", "400,300",
            "--resize", "1280x720", "--scale", "1.5", "--pointer-down", "426.666667,240",
        ]),
        "instances-idle": (instances, []),
        "instances-click": (instances, ["--pointer-down", "240,160"]),
        "orbit-idle": (orbit, []),
        "orbit-zero": (orbit, ["--step", "0.25", "--step", "0.25"]),
        "orbit-drag": (orbit, ["--look", "50,-26", "--wheel", "2", "--step", "0.35"]),
        "orbit-limit": (orbit, ["--look", "0,3000", "--step", "1.0"]),
        "fps-idle": (fps, []),
        "fps-unlocked": (fps, ["--look", "12,-8", "--step", "0.25"]),
        "fps-move": (fps, ["--lock", "true", "--look", "12,-8", "--keys", "w", "--step", "0.25"]),
        "fly-idle": (fly, []),
        "fly-move": (fly, ["--lock", "true", "--look", "20,-12", "--keys", "wre", "--step", "0.25"]),
        "follow": (follow, ["--send", "Advance", "--step", "0.1"]),
    }
    if args.controls:
        cold = out / "仓外 场景" / "立方体 示例"
        cold.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cubes / "main.at", cold / "main.at")
        variants["cubes-cold"] = (cold, variants["cubes-click"][1])

    with ThreadPoolExecutor(max_workers=5) as pool:
        gallery = pool.submit(check_coverage, args.controls)
        requests = {
            name: pool.submit(run_player, player, out, name, source, flags)
            for name, (source, flags) in variants.items()
        }
        outcomes = check_frames(lambda name: requests[name].result(), args.controls)
        frames = {name: request.result() for name, request in requests.items()}
        if args.controls:
            bad_mode = pool.submit(
                reject_change, player, out, "invalid-mode", orbit, frames["orbit-idle"],
                'mode: "orbit"', 'mode: "invalid-mode"', "cameraController3d.mode must be",
            )
            bad_pick = pool.submit(
                reject_change, player, out, "invalid-pickable", cubes, frames["cubes-idle"],
                "pickable: true", "pickable: 1", "expected bool, found i32",
            )
            outcomes["rejection"] = [bad_mode.result(), bad_pick.result()]
        outcomes["coverage"] = gallery.result()
    outcomes["frame_seconds"] = {name: frame.seconds for name, frame in frames.items()}
    outcomes["controls"] = args.controls
    outcomes["total_seconds"] = round(time.perf_counter() - start, 3)
    (out / "verify-w2-1-report.json").write_text(json.dumps(outcomes, indent=2) + "\n", encoding="utf-8")
    print(f"W2-1 gallery PASS ({outcomes['total_seconds']:.3f}s, {out})")


if __name__ == "__main__":
    main()
