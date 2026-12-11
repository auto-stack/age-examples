#!/usr/bin/env python3
"""Verify W2-3 billboard, particle, skinning and morph samples on the AV player."""

import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import sys
from time import perf_counter

from verify_threejs_w1_1 import DEFAULT_PLAYER_BIN, decode_rgba_png

ROOT = Path(__file__).resolve().parents[1]
THREEJS = ROOT / "examples/threejs"
COVERAGE = ROOT / "docs/design/threejs-r187-coverage.md"
COVERAGE_SHA = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"
UPSTREAM = "7e89746a687bb88271253698fa108b1dd59825d0"
BILLBOARDS = "webgl_points_billboards"
PARTICLES = "webgpu_particles"
BLENDING = "webgl_animation_skinning_blending"
MORPH = "webgl_animation_skinning_morph"
DEMO_IDS = {BILLBOARDS: 190, PARTICLES: 131, BLENDING: 2, MORPH: 5}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_catalog(output, controls):
    assert sha(COVERAGE) == COVERAGE_SHA
    pattern = r"^\| (\d+) / \[(\w+)\]\([^\n)]+\) \| ([0-9a-f]{64})"
    upstream = {name: (int(number), digest) for number, name, digest in re.findall(
        pattern, COVERAGE.read_text(encoding="utf-8"), re.M) if name in DEMO_IDS}
    rebuild = output / "regenerated-assets"
    if controls:
        subprocess.run([sys.executable, ROOT / "tools/generate_threejs_w2_3_assets.py",
                        "--out", rebuild], check=True, timeout=9.5)
    seen = set()
    for path in THREEJS.glob("*/example.json"):
        item = json.loads(path.read_bytes())
        if item.get("plan") != "PLAN-042" and item.get("wave") != "W2-3":
            continue
        name = path.parent.name
        seen.add(name)
        ref = item["upstream_r187"]
        assert item["id"] == f"threejs/{name}" and item["backends"] == ["av"], item
        assert item["plan"] == "PLAN-042" and item["wave"] == "W2-3", item
        assert item["upstream_contracts"] == ["auto-ui/PLAN-177", "IF-AGE-GFX-AV/W2-3"], item
        assert (ref["number"], ref["html_sha256"]) == upstream[name], ref
        assert ref["id"] == name and ref["number"] == DEMO_IDS[name], ref
        assert ref["commit"] == UPSTREAM and ref["coverage_doc_sha256"] == COVERAGE_SHA, ref
        assert (ref["r187_full_coverage_count"], ref["r187_total_entries"]) == (0, 621), ref
        assets = item["assets"]
        assert not assets["procedural_only"] and not assets["external_assets"]
        assert f"node {item['entry_node']} {{" in (path.parent / "src/main.at").read_text(encoding="utf-8")
        assert set(item["modules"]) == {source.stem for source in (path.parent / "src").glob("*.at")}
        files = {asset.relative_to(path.parent).as_posix() for asset in (path.parent / "assets").iterdir()}
        assert files and files == {asset["path"] for asset in assets["local_files"]}
        for asset in assets["local_files"]:
            original = path.parent / asset["path"]
            assert asset["license"] == "CC0-1.0" and sha(original) == asset["sha256"]
            if controls:
                assert sha(rebuild / original.name) == asset["sha256"]
    assert seen == DEMO_IDS.keys(), seen
    print("PASS frozen r187 identities and five original CC0 assets", flush=True)


@dataclass(frozen=True)
class Frame:
    png: Path
    effects: dict
    stats: dict
    camera: dict
    hashes: tuple[str, ...]

    def model(self):
        return self.effects["models"]["actor_mesh"]

    def digest(self):
        return self.hashes[0]


class Player:
    def __init__(self, executable, output):
        self.executable = executable.resolve(strict=True)
        self.output = output.resolve()

    def run(self, name, state, actions=(), *, project=None, rejected=()):
        prefix = self.output / f"{name}-{state}"
        png = prefix.with_suffix(".png")
        effects = prefix.with_suffix(".effects.json")
        stats = prefix.with_suffix(".stats.json")
        camera = prefix.with_suffix(".camera.json")
        output = (png, effects, stats, camera)
        before = [sha(file) for file in output] if rejected else []
        project = project or THREEJS / name / "src"
        start = perf_counter()
        result = subprocess.run(
            [self.executable, project, png, "--particles-skinning", "--effects-json", effects,
             "--stats-json", stats, "--interaction-json", camera, *actions],
            cwd=self.output, capture_output=True, encoding="utf-8", timeout=9.5,
        )
        elapsed = perf_counter() - start
        print(f"{name} {state} {elapsed:.3f}s exit={result.returncode}", flush=True)
        if rejected:
            assert result.returncode and all(word in result.stderr for word in rejected), result.stderr
            assert [sha(file) for file in output] == before, f"{state} changed valid output"
            return None
        assert result.returncode == 0, result.stderr
        return Frame(png, json.loads(effects.read_bytes()), json.loads(stats.read_bytes()),
                     json.loads(camera.read_bytes())["camera"], tuple(sha(file) for file in output))


def pose(clip, weight, morph=None):
    command = {"command": "SetModelPose", "id": "actor_mesh", "clip": "Idle",
               "blend_to": clip, "blend_weight": weight, "seconds": 0.25}
    if morph is not None:
        command["morph_weights"] = morph
    return ("--effects-command", json.dumps(command, separators=(",", ":")))


def sprite_areas(path):
    width, height, pixels = decode_rgba_png(path)
    _, background_green, background_blue, _ = pixels[0]
    remaining = {index for index, (_, green, blue, _) in enumerate(pixels)
                 if blue > background_blue + 24 and green > background_green + 10}
    areas = []
    while remaining:
        queue = deque([remaining.pop()])
        xs, ys = [], []
        while queue:
            pixel = queue.popleft()
            x, y = pixel % width, pixel // width
            xs.append(x)
            ys.append(y)
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                if 0 <= x + dx < width and 0 <= y + dy < height:
                    neighbor = (y + dy) * width + x + dx
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        queue.append(neighbor)
        span_x, span_y = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        short, long = sorted((span_x, span_y))
        if 4 <= len(xs) <= 32 and short >= 2 and long <= 1.5 * short and len(xs) >= 0.45 * span_x * span_y:
            areas.append(len(xs))
    return areas


def changed_pixels(before, after, threshold=10):
    width, height, initial = decode_rgba_png(before)
    later_width, later_height, final = decode_rgba_png(after)
    assert (width, height) == (later_width, later_height)
    return [(i % width, i // width, sum(b[:3]) - sum(a[:3]))
            for i, (a, b) in enumerate(zip(initial, final))
            if max(abs(x - y) for x, y in zip(a[:3], b[:3])) > threshold]


def billboards(player, controls):
    initial = player.run(BILLBOARDS, "initial")
    orbit = player.run(BILLBOARDS, "orbit", ["--look", "523.5988,0", "--step", "0.1"])
    for frame in (initial, orbit):
        assert (frame.stats["draw_calls"], frame.stats["active_particles"]) == (1, 1024)
        areas = sprite_areas(frame.png)
        assert len(areas) > 300 and 5 <= median(areas) <= 12, (len(areas), median(areas))
    vectors = [[frame.camera["eye"][i] - frame.camera["target"][i] for i in (0, 2)]
               for frame in (initial, orbit)]
    cosine = sum(a * b for a, b in zip(*vectors)) / math.prod(math.hypot(*v) for v in vectors)
    assert abs(cosine) < 0.02, (cosine, vectors)
    assert initial.digest() != orbit.digest()
    assert [r["position"] for r in initial.effects["emitters"]["stars"]["samples"]] == [
        r["position"] for r in orbit.effects["emitters"]["stars"]["samples"]]
    if controls:
        bad = player.output / "particle-over-budget"
        shutil.copytree(THREEJS / BILLBOARDS, bad, dirs_exist_ok=True)
        src = bad / "src/main.at"
        source = src.read_text(encoding="utf-8")
        assert source.count("max_particles: 1024") == 1
        src.write_text(source.replace("max_particles: 1024", "max_particles: 16385"), encoding="utf-8")
        player.run(BILLBOARDS, "initial", project=bad / "src", rejected=("max_particles", "16384"))


def particles(player, controls):
    early = player.run(PARTICLES, "early", ["--step", "0.2"])
    late = player.run(PARTICLES, "late", ["--step", "1.2"])
    repeat = player.run(PARTICLES, "repeated", ["--step", "1.2"])
    assert late.hashes == repeat.hashes
    assert early.digest() != late.digest()
    assert all(frame.stats["draw_calls"] == 3 for frame in (early, late))
    def brightness(particle):
        red, green, blue, alpha = particle["color"]
        return alpha * (0.2126 * red + 0.7152 * green + 0.0722 * blue)

    for emitter, size_direction in (("cinders", -1), ("plume", 1)):
        before, after = [frame.effects["emitters"][emitter] for frame in (early, late)]
        assert before["seed"] == after["seed"] and 20 < before["active_particles"] < after["active_particles"]
        first, last = before["samples"], after["samples"]
        assert median(p["position"][1] for p in last) - median(p["position"][1] for p in first) > 0.35
        assert size_direction * (median(p["size"] for p in last) - median(p["size"] for p in first)) > 0.04
        assert median(p["color"][3] for p in first) - median(p["color"][3] for p in last) > 0.1
        assert median(map(brightness, first)) - median(map(brightness, last)) > 0.06
    if controls:
        dark = player.run(PARTICLES, "bloom-off", ["--step", "1.2", "--send", "BloomOff"])
        changes = changed_pixels(dark.png, late.png, 3)
        assert dark.effects == late.effects and len(changes) > 40
        assert sum(delta for _, _, delta in changes) > 1000


def blending(player):
    frames = [player.run(BLENDING, f"blend-{index}", pose("Walk", weight))
              for index, weight in enumerate((0.0, 0.5, 1.0))]
    for frame, weight in zip(frames, (0.0, 0.5, 1.0)):
        model = frame.model()
        assert (model["clip"], model["blend_to"], model["blend_weight"]) == ("Idle", "Walk", weight)
        assert model["elapsed"] == 0.25 and frame.stats["draw_calls"] == 3
        palette = model["nodes"][0]["joints"]
        assert len(palette) == 9
        for matrix in palette:
            assert len(matrix) == 16 and all(math.isfinite(value) for value in matrix)
            assert all(abs(math.hypot(*matrix[i:i+3]) - 1.0) < 0.01 for i in (0, 4, 8))
    shifts = [changed_pixels(frames[0].png, frame.png) for frame in frames[1:]]
    assert 400 < len(shifts[0]) < len(shifts[1]), tuple(map(len, shifts))
    assert all(195 <= x <= 285 and 105 <= y <= 235 for shift in shifts for x, y, _ in shift)
    run = player.run(BLENDING, "run", pose("Run", 1.0))
    assert run.model()["blend_to"] == "Run" and run.digest() != frames[2].digest()


def morph(player, controls):
    baseline = pose("Run", 0.5, [0.0])
    zero = player.run(MORPH, "base", baseline)
    full = player.run(MORPH, "expanded", pose("Run", 0.5, [1.0]))
    frozen = player.run(MORPH, "frozen", (*baseline, "--step", "1.2"))
    before = zero.model()["nodes"][0]
    after = full.model()["nodes"][0]
    assert before["joints"] == after["joints"] and before["morph_weights"] == [0.0]
    assert after["morph_weights"] == [1.0] and zero.model()["elapsed"] == full.model()["elapsed"] == 0.25
    diff = changed_pixels(zero.png, full.png)
    assert len(diff) > 700
    assert all(200 <= x <= 280 and 70 <= y <= 170 for x, y, _ in diff)
    assert frozen.hashes == zero.hashes
    if controls:
        player.run(MORPH, "base", pose("Run", 0.5, [0.4, 0.6]), rejected=("deformation.morph_weights",))
        bad = player.output / "missing-model"
        shutil.copytree(THREEJS / MORPH, bad, dirs_exist_ok=True)
        (bad / "assets/sparring-robot.glb").unlink()
        player.run(MORPH, "base", baseline, project=bad / "src", rejected=("sparring-robot.glb",))
        cold = player.output / "离线 骨骼样例"
        shutil.copytree(THREEJS / MORPH, cold, dirs_exist_ok=True)
        replay = player.run(MORPH, "cold", baseline, project=cold / "src")
        assert replay.hashes == zero.hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=["av"], default="av")
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    args = parser.parse_args()
    started = perf_counter()
    args.out.mkdir(parents=True, exist_ok=True)
    verify_catalog(args.out, args.controls)
    player = Player(args.player_bin, args.out)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(check, player, args.controls) for check in (billboards, particles, morph)]
        jobs.append(pool.submit(blending, player))
        for job in jobs:
            job.result()
    elapsed = perf_counter() - started
    assert elapsed <= 10.0, f"W2-3 verifier exceeded 10 seconds: {elapsed:.3f}s"
    print(f"PASS W2-3 effects, geometry and deterministic replay in {elapsed:.3f}s")


if __name__ == "__main__":
    main()
