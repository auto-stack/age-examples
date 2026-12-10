#!/usr/bin/env python3
"""Verify the W2-2 Rapier3D examples against independent motion oracles."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time

from verify_threejs_w1_1 import (
    DEFAULT_PLAYER_BIN, decode_rgba_png, look_at_rh, mat4_mul, mat4_mul_vec4, perspective_rh_wgpu,
)

ROOT = Path(__file__).resolve().parents[1]
THREEJS = ROOT / "examples/threejs"
COVERAGE = ROOT / "docs/design/threejs-r187-coverage.md"
COVERAGE_SHA = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"
UPSTREAM = "7e89746a687bb88271253698fa108b1dd59825d0"
BASIC = "physics_rapier_basic"
INSTANCING = "physics_rapier_instancing"
CHARACTER = "physics_rapier_character_controller"
VEHICLE = "physics_rapier_vehicle_controller"
DEMO_IDS = {BASIC: 8, INSTANCING: 9, CHARACTER: 11, VEHICLE: 12}


@dataclass(frozen=True)
class Frame:
    digest: str
    physics: dict
    stats: dict
    camera: dict

    def body(self, name):
        return next(item for item in self.physics["bodies"] if item["body"]["name"] == name)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require_catalog(entries):
    assert len(entries) == len(DEMO_IDS) and {entry["id"].split("/")[-1] for entry in entries} == DEMO_IDS.keys()


def verify_catalog(controls):
    assert sha(COVERAGE) == COVERAGE_SHA
    pattern = r"^\| (\d+) / \[(\w+)\]\([^\n)]+\) \| ([0-9a-f]{64})"
    upstream = {name: (int(index), digest) for index, name, digest in re.findall(
        pattern, COVERAGE.read_text(encoding="utf-8"), re.M) if name in DEMO_IDS}
    entries = []
    for path in THREEJS.glob("*/example.json"):
        meta = json.loads(path.read_bytes())
        if meta.get("plan") != "PLAN-041" and meta.get("wave") != "W2-2":
            continue
        name = path.parent.name
        identity = meta["upstream_r187"]
        assert meta["id"] == f"threejs/{name}" and meta["backends"] == ["av"], meta
        assert meta["plan"] == "PLAN-041" and meta["wave"] == "W2-2", meta
        assert "IF-AGE-GFX-AV/W2-2" in meta["upstream_contracts"], meta
        assert (identity["number"], identity["html_sha256"]) == upstream[name]
        assert identity["number"] == DEMO_IDS[name] and identity["commit"] == UPSTREAM
        assert identity["coverage_doc_sha256"] == COVERAGE_SHA
        assert (identity["r187_full_coverage_count"], identity["r187_total_entries"]) == (0, 621)
        assert f"node {meta['entry_node']} {{" in (path.parent / "src/main.at").read_text(encoding="utf-8")
        assets = meta["assets"]
        assert not assets["external_assets"] and assets["procedural_only"] == (name != BASIC)
        listed = {asset["path"] for asset in assets["local_files"]}
        actual = {file.relative_to(path.parent).as_posix() for folder in ("src", "assets")
                  for file in (path.parent / folder).rglob("*") if file.is_file() and file.name != "main.at"}
        assert listed == actual and listed == ({"assets/checker.png"} if name == BASIC else set())
        for asset in assets["local_files"]:
            assert asset["license"] == "CC0-1.0" and sha(path.parent / asset["path"]) == asset["sha256"]
        entries.append(meta)
    require_catalog(entries)
    if controls:
        try:
            require_catalog(entries[:-1])
        except AssertionError:
            pass
        else:
            raise AssertionError("catalog accepted a missing example")
    print("PASS W2-2 catalog, four frozen r187 entries and the original CC0 checker", flush=True)


def ticks(count, group=6):
    groups = [group] * (count // group)
    if count % group:
        groups.append(count % group)
    return [arg for steps in groups for arg in ("--step", f"{steps / 60:.9f}")]


def command(**payload):
    return ["--physics-command", json.dumps(payload, separators=(",", ":"))]


class Player:
    def __init__(self, executable, output):
        self.executable = executable.resolve(strict=True)
        self.output = output.resolve()

    def run(self, name, state, actions=(), *, project=None, rejection=()):
        prefix = self.output / f"{name}-{state}"
        png = prefix.with_suffix(".png")
        physics = prefix.with_suffix(".physics.json")
        stats = prefix.with_suffix(".stats.json")
        camera = prefix.with_suffix(".camera.json")
        project = project or THREEJS / name / "src"
        outputs = (png, physics, stats, camera)
        before = [sha(file) for file in outputs] if rejection else []
        start = time.perf_counter()
        result = subprocess.run([self.executable, project, png, "--physics", "--physics-json", physics,
                                 "--stats-json", stats, "--interaction-json", camera, *actions],
                                cwd=self.output, capture_output=True, timeout=9.5, text=True, encoding="utf-8")
        elapsed = time.perf_counter() - start
        print(f"{name} {state} {elapsed:.3f}s exit={result.returncode}", flush=True)
        if rejection:
            assert result.returncode and all(text in result.stderr for text in rejection), result.stderr
            assert [sha(file) for file in outputs] == before, f"{state} changed the last good outputs"
            return None
        assert result.returncode == 0, result.stderr
        return Frame(sha(png), json.loads(physics.read_bytes()), json.loads(stats.read_bytes()),
                     json.loads(camera.read_bytes())["camera"])


def basic(player, controls):
    early = player.run(BASIC, "free-fall", ticks(24, 8))
    ball = early.body("marble")
    # Rapier integrates the four internal steps of each fixed tick.
    internal_steps = 24 * 4
    expected_y = 3.5 - 9.81 * internal_steps * (internal_steps + 1) / (2 * 240**2)
    assert abs(ball["position"][1] - expected_y) < 0.006, ball
    assert abs(ball["velocity"][1] + 9.81 * 24 / 60) < 0.006
    bounce = player.run(BASIC, "bounce", ticks(56, 8))
    assert bounce.body("marble")["velocity"][1] > 2.0
    settled = player.run(BASIC, "settled", ticks(480, 8))
    for name, y in (("base", 0.40), ("upper", 1.20), ("marble", 0.35)):
        rested = settled.body(name)
        assert abs(rested["position"][1] - y) < 0.018 and abs(rested["velocity"][1]) < 0.01, rested
    restarted = player.run(BASIC, "restarted", ticks(12) + ["--send", "Restart"] + ticks(480, 8))
    assert settled == restarted and settled.digest != early.digest
    if controls:
        cold = player.output / "离线 物理样例"
        shutil.copytree(THREEJS / BASIC, cold, dirs_exist_ok=True)
        assert player.run(BASIC, "cold", ticks(480, 8), project=cold / "src") == settled


def instancing(player):
    initial = player.run(INSTANCING, "initial")
    settled = player.run(INSTANCING, "settled", ticks(128, 32))
    original = [entry for entry in initial.physics["bodies"] if entry["body"]["name"] == "cubes"]
    final = [entry for entry in settled.physics["bodies"] if entry["body"]["name"] == "cubes"]
    assert [body["body"]["instance"] for body in final] == list(range(256))
    first_heights = [body["position"][1] for body in original]
    last_heights = [body["position"][1] for body in final]
    assert all(abs(height - 0.125) < 0.009 for height in last_heights)
    assert all(abs(speed) < 0.01 for body in final for speed in body["velocity"])
    assert statistics.pvariance(last_heights) < statistics.pvariance(first_heights) * 0.001
    assert settled.physics["tick"] == 128 and settled.physics["body_count"] == 257
    assert all((frame.stats["draw_calls"], frame.stats["instances"]) == (1, 256) for frame in (initial, settled))
    assert initial.digest != settled.digest


def move(x, z, jump=False):
    return command(command="CharacterMove", id="walker", velocity=[x, 0, z], jump=jump)


def beacon_red(player, frame, state):
    png = player.output / f"{CHARACTER}-{state}.png"
    width, height, pixels = decode_rgba_png(png)
    camera = frame.camera
    vp = mat4_mul(perspective_rh_wgpu(45.0, width / height, 0.1, 200.0),
                  look_at_rh(camera["eye"], camera["target"], camera["up"]))
    x, y, _, w = mat4_mul_vec4(vp, (1.1, 1.8, -1.1, 1.0))
    assert w > 0
    px = round((x / w * 0.5 + 0.5) * width - 0.5)
    py = round((0.5 - y / w * 0.5) * height - 0.5)
    assert 2 <= px < width - 2 and 2 <= py < height - 2
    return statistics.median(pixels[row * width + col][0] for row in range(py - 2, py + 3)
                             for col in range(px - 2, px + 3))


def character(player):
    standing = player.run(CHARACTER, "standing", ticks(30))
    assert standing.physics["characters"]["walker"]["grounded"]
    entered = player.run(CHARACTER, "entered", ticks(30) + move(2.0, 0.0) + ticks(30))
    assert any(event["kind"] == "TriggerEnter" and event["first"]["name"] == "gate"
               for event in entered.physics["events"])
    assert beacon_red(player, entered, "entered") > beacon_red(player, standing, "standing") + 55
    course = ticks(30) + move(2.0, 0.0)
    climbed = player.run(CHARACTER, "climbed", course + ticks(156))
    pos = climbed.body("player")["position"]
    assert 4.0 < pos[0] < 4.8 and pos[1] > 1.4
    assert any(event["kind"] == "TriggerExit" and event["first"]["name"] == "gate"
               for event in climbed.physics["events"])
    assert climbed.camera["target"][0] > 3.5 and entered.digest != climbed.digest
    jumped = player.run(CHARACTER, "jumped", ticks(30) + move(0.0, 0.0, True) + ticks(12))
    assert jumped.body("player")["position"][1] - standing.body("player")["position"][1] > 0.38
    assert not jumped.physics["characters"]["walker"]["grounded"]
    sliding = player.run(CHARACTER, "side-step", course + ticks(216) + move(2.0, 0.9) + ticks(84))
    stopped_at_wall = sliding.body("player")["position"]
    assert 6.0 < stopped_at_wall[0] < 6.5 and stopped_at_wall[2] > 1.0, stopped_at_wall


def drive(throttle, steer, brake=0.0):
    return command(command="VehicleDrive", id="driver", throttle=throttle, steer=steer, brake=brake)


def vehicle(player):
    first = ticks(54)
    right = player.run(VEHICLE, "right", first + drive(0.8, 0.34) + ticks(84))
    left = player.run(VEHICLE, "left", first + drive(0.8, -0.34) + ticks(84))
    assert right.body("car")["position"][0] > 0.35 and left.body("car")["position"][0] < -0.35
    assert right.body("car")["rotation"][1] > 0.12 and left.body("car")["rotation"][1] < -0.12
    for frame in (left, right):
        driver = frame.physics["vehicles"]["driver"]
        assert frame.body("car")["position"][2] > -0.8 and driver["speed"] > 2.0
        assert len(driver["wheels"]) == 4 and any(wheel["grounded"] for wheel in driver["wheels"])
    braked = player.run(VEHICLE, "braked", first + drive(0.8, 0.34) + ticks(84) + drive(0.0, 0.0, 1.0) + ticks(60))
    brake_speed = abs(braked.physics["vehicles"]["driver"]["speed"])
    turn_speed = abs(right.physics["vehicles"]["driver"]["speed"])
    assert brake_speed < turn_speed * 0.4, (brake_speed, turn_speed)
    ramp = player.run(VEHICLE, "ramp", first + drive(0.8, 0.0) + ticks(126))
    ramp_pos = ramp.body("car")["position"]
    assert ramp_pos[1] > 1.25 and ramp_pos[2] > 5.0, ramp_pos
    assert all(wheel["grounded"] and 0.0 < wheel["suspension_length"] < 0.75
               for wheel in ramp.physics["vehicles"]["driver"]["wheels"])
    assert left.digest != right.digest


def negative_controls(player):
    bad_size = player.output / "invalid-collider"
    shutil.copytree(THREEJS / BASIC, bad_size, dirs_exist_ok=True)
    code = bad_size / "src/main.at"
    code.write_text(code.read_text(encoding="utf-8").replace("(0.4, 0.4, 0.4)", "(-0.1, 0.4, 0.4)"), encoding="utf-8")
    player.run(BASIC, "invalid")
    player.run(BASIC, "invalid", project=bad_size / "src", rejection=("base_shape", "half_extents"))
    too_many = player.output / "over-budget"
    shutil.copytree(THREEJS / INSTANCING / "src", too_many, dirs_exist_ok=True)
    code = too_many / "main.at"
    code.write_text(code.read_text(encoding="utf-8").replace("count: 256", "count: 4097"), encoding="utf-8")
    player.run(INSTANCING, "over-budget")
    player.run(INSTANCING, "over-budget", project=too_many, rejection=("physics.budget", "too many rigid bodies"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["av"], default="av")
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    options = parser.parse_args()
    started = time.perf_counter()
    options.out.mkdir(parents=True, exist_ok=True)
    verify_catalog(options.controls)
    player = Player(options.player_bin, options.out)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(basic, player, options.controls)]
        jobs.extend(pool.submit(check, player) for check in (instancing, character, vehicle))
        if options.controls:
            jobs.append(pool.submit(negative_controls, player))
        for job in jobs:
            job.result()
    print(f"PASS W2-2 physics and deterministic replay in {time.perf_counter() - started:.3f}s")


if __name__ == "__main__":
    main()
