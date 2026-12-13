#!/usr/bin/env python3
"""Wave 2 game, renderer and compiler acceptance for PLAN-043."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

from verify_wave1_gate import (
    DEFAULT_PLAYER_BIN,
    MAX_CHANNEL_DIFF,
    R187_DOC_SHA256,
    compare_png_pixels,
    sha256_file,
)
from verify_threejs_w1_1 import decode_rgba_png

ROOT = Path(__file__).resolve().parents[1]
THREE = ROOT / "examples" / "threejs"
GAMES = ROOT / "showcases" / "ai-3d-games"
NATIVE = {"ac": "acmod", "a2r": "a2rmod"}
RUNTIMES = {"ACE_TEXT_RUNTIME_LIB", "ACE_COLLECTIONS_RUNTIME_INPROCESS_LIB"}


def physics(command, **fields):
    return ["--physics-command", json.dumps({"command": command, **fields}, separators=(",", ":"))]


def teleport(name, position):
    return physics("TeleportBody", body={"name": name}, position=position, rotation=[0, 0, 0, 1])


def velocity(name, vector):
    return physics("SetLinearVelocity", body={"name": name}, velocity=vector)


def drive(throttle=1, steer=0, brake=0):
    return physics("VehicleDrive", id="driver", throttle=throttle, steer=steer, brake=brake)


def ticks(groups):
    return ["--step", "0.105"] * groups


FPS_CLEAR = [
    "--pointer-down", "240,160", *ticks(2), "--pointer-down", "248,160",
    *ticks(2), "--pointer-down", "255,160", "--pointer-down", "255,160",
]
FPS_PAD = [*teleport("player", [4.65, 0.83, 4.4]), *ticks(3)]
FPS_BOLT = [
    "--lock", "true", "--look", "13,0", "--step", "0.017",
    "--launch-projectile", "plasma_bolt,32", *ticks(4),
]
RALLY_BOOST = [*teleport("car", [0, 0.85, 3.0]), *velocity("car", [0, 0, 8]), *drive(), *ticks(2)]
RALLY_CREST = [
    *teleport("car", [0.05, 5.45, 74.9]), *velocity("car", [0, 2.5, 16]), *drive(1, 0.32), *ticks(2),
]
RALLY_BRAKE = [*teleport("car", [174.577, 0.85, -18.0]), *velocity("car", [0, 0, -10]), *drive(0, 0.55, 1), *ticks(2)]
RALLY_LAP = [
    *RALLY_BOOST,
    *teleport("car", [66.764, 5.10, 146.415]), *velocity("car", [0, 0, 0]), "--step", "0.040",
    *teleport("car", [174.577, 0.85, -21.603]), *velocity("car", [0, 0, 0]), "--step", "0.040",
    *teleport("car", [0.0, 0.85, -26.0]), *velocity("car", [0, 0, 0]), *ticks(6),
]
RALLY_MISSED_GATE = [
    *RALLY_BOOST,
    *teleport("car", [66.764, 5.10, 146.415]), *velocity("car", [0, 0, 0]), "--step", "0.040",
    *teleport("car", [174.577, 0.85, -12.0]), *velocity("car", [0, 0, 0]), "--step", "0.040",
    *teleport("car", [0.0, 0.85, -26.0]), *velocity("car", [0, 0, 0]), *ticks(6),
]

PROJECTS = {
    "raycast": (THREE / "webgl_instancing_raycast" / "src", ("interaction",)),
    "vehicle": (THREE / "physics_rapier_vehicle_controller" / "src", ("interaction", "physics")),
    "skin": (THREE / "webgl_animation_skinning_blending" / "src", ("interaction", "effects")),
    "fps": (GAMES / "arena_fps_bot" / "src", ("interaction", "physics", "effects")),
    "rally": (GAMES / "arcade_rally_3d" / "src", ("interaction", "physics", "effects")),
}

CASES = (
    ("raycast", "pick", ["--pointer-down", "240,160"]),
    ("vehicle", "drive", [*drive(0.65, 0.1), *ticks(2)]),
    ("skin", "blend", ["--effects-command", json.dumps({
        "command": "SetModelPose", "id": "actor_mesh", "clip": "Idle",
        "blend_to": "Walk", "blend_weight": 0.58, "seconds": 0.3,
    })]),
    ("fps", "idle", []),
    ("fps", "clear", FPS_CLEAR),
    ("fps", "launch", FPS_PAD),
    ("fps", "bolt", FPS_BOLT),
    ("fps", "restart", [*FPS_CLEAR, "--send", "Restart"]),
    ("rally", "idle", []),
    ("rally", "boost", RALLY_BOOST),
    ("rally", "crest", RALLY_CREST),
    ("rally", "brake", RALLY_BRAKE),
    ("rally", "lap", RALLY_LAP),
    ("rally", "missed-gate", RALLY_MISSED_GATE),
    ("rally", "restart", [*RALLY_BOOST, "--send", "Restart"]),
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def runtime_environment(manifest):
    env = {**os.environ, "RUSTC_WRAPPER": "", "RUST_MIN_STACK": "16777216"}
    if manifest is not None:
        entries = read_json(manifest)["artifacts"]
        if {entry["variable"] for entry in entries} != RUNTIMES:
            raise AssertionError(f"incomplete in-process runtime manifest: {manifest}")
        for entry in entries:
            path = Path(entry["path"]).resolve(strict=True)
            assert sha256_file(path) == entry["sha256"].lower(), path
            env[entry["variable"]] = str(path)
    return env


class Gate:
    def __init__(self, player, work, env):
        self.player = player
        self.work = work
        self.env = env

    def run(self, cmd, log, *, timeout, rejected=None):
        start = perf_counter()
        try:
            result = subprocess.run(
                list(map(str, cmd)), cwd=ROOT, env=self.env, capture_output=True, timeout=timeout
            )
        except subprocess.TimeoutExpired as exc:
            log.write_bytes((exc.stdout or b"") + (exc.stderr or b""))
            raise
        wall = perf_counter() - start
        log.write_bytes(result.stdout + result.stderr)
        print(f"{log.parent.name}/{log.stem} exit={result.returncode} {wall:.3f}s", flush=True)
        if rejected:
            assert result.returncode and rejected in result.stderr.decode(errors="replace"), log
        else:
            assert result.returncode == 0, log
        return result.stdout.decode(errors="replace"), round(wall, 6)

    def render(self, project, actions, prefix, *, backend="av", prepare=False, directory=None, rejected=None):
        source, kinds = PROJECTS[project]
        outputs = {"png": prefix.with_suffix(".png")}
        outputs.update({kind: prefix.with_suffix(f".{kind}.json") for kind in kinds})
        before = {kind: path.read_bytes() for kind, path in outputs.items()} if rejected else {}
        binary = [self.player, source, outputs["png"], "--wave2"]
        if backend != "av":
            binary += [f"--{backend}-{'modules' if prepare else 'load'}", directory]
        for kind in kinds:
            binary += [f"--{kind}-json", outputs[kind]]
        stdout, seconds = self.run(
            [*binary, *actions], prefix.with_suffix(".log"), timeout=10, rejected=rejected
        )
        if rejected:
            assert {kind: path.read_bytes() for kind, path in outputs.items()} == before
            return {"seconds": seconds, "diagnostic": rejected, "preserved_outputs": True}
        assert f"backend={backend}" in stdout, stdout
        if backend in NATIVE:
            assert "module_sha256=" in stdout, stdout
        return {
            "seconds": seconds,
            "png": outputs["png"],
            "sha256": sha256_file(outputs["png"]),
            "witnesses": {kind: read_json(outputs[kind]) for kind in kinds},
        }

    def compare(self, baseline, candidate):
        maximum, different = compare_png_pixels(baseline["png"], candidate["png"])
        assert maximum <= MAX_CHANNEL_DIFF, (candidate["png"], maximum, different)
        assert baseline["witnesses"] == candidate["witnesses"], candidate["png"]
        return {"seconds": candidate["seconds"], "max_channel_diff": maximum, "different_pixels": different}

    def parity(self, cases):
        artifacts, frames, summary = {}, {}, {}
        for project, view, actions in cases:
            target = self.work / f"{project}-{view}"
            target.mkdir()
            baseline = self.render(project, actions, target / "av")
            frames[project, view] = baseline
            sides = {}
            for backend in NATIVE:
                key = project, backend
                if key not in artifacts:
                    artifacts[key] = target / f"{backend}-module"
                    prepared = self.render(project, actions, target / f"{backend}-prepare",
                                           backend=backend, directory=artifacts[key], prepare=True)
                    sides[f"{backend}-prepare"] = self.compare(baseline, prepared)
                loaded = self.render(project, actions, target / backend,
                                     backend=backend, directory=artifacts[key])
                sides[f"{backend}-load"] = self.compare(baseline, loaded)
            summary[f"{project}-{view}"] = {"av_s": baseline["seconds"], **sides}
        return frames, artifacts, summary

    def rejects(self, artifacts):
        directory = self.work / "negative"
        directory.mkdir()
        results = {}
        for backend, extension in NATIVE.items():
            tampered = directory / f"{backend}-tampered-module"
            shutil.copytree(artifacts["fps", backend], tampered)
            receipt = tampered / f"main.{extension}.json"
            body = read_json(receipt)
            namespace = "acmod" if backend == "ac" else "a2r"
            entry = next(entry for entry in body["entries"] if entry["symbol"].startswith(f"{namespace}.w2."))
            assert entry["symbol"].endswith(".v1"), entry
            entry["symbol"] = entry["symbol"].removesuffix(".v1") + ".v99"
            receipt.write_text(json.dumps(body) + "\n", encoding="utf-8")
            for mode, assets, expected in (
                ("tampered", tampered, "Wave 2 frame"),
                ("missing", directory / f"{backend}-absent", "wave2.prebuilt: missing module directory"),
            ):
                name = f"{backend}-{mode}"
                prefix = directory / name
                for suffix in (".png", ".physics.json", ".interaction.json", ".effects.json"):
                    shutil.copyfile(self.work / "fps-idle" / f"av{suffix}", prefix.with_suffix(suffix))
                results[name] = self.render("fps", [], prefix, backend=backend, directory=assets, rejected=expected)
        return results

    def regressions(self):
        directory = self.work / "regressions"
        directory.mkdir()
        results = {}
        scripts = ["verify_wave1_gate", *(f"verify_threejs_w2_{wave}" for wave in range(1, 4))]
        for script in scripts:
            stdout, seconds = self.run(
                [sys.executable, ROOT / "tools" / f"{script}.py", "--controls",
                 "--player-bin", self.player, "--out", directory / script],
                directory / f"{script}.log", timeout=1800,
            )
            results[script] = {"seconds": seconds, "output": stdout.strip().splitlines()[-1]}
        _, seconds = self.run(
            [sys.executable, ROOT / "tools" / "gallery.py", "validate", "--all"],
            directory / "gallery.log", timeout=10,
        )
        coverage = ROOT / "docs" / "design" / "threejs-r187-coverage.md"
        assert sha256_file(coverage) == R187_DOC_SHA256
        return {**results, "gallery_seconds": seconds, "r187_full_coverage_count": 0, "r187_total_entries": 621}


def game_oracles(frames):
    def witnesses(project, state):
        return frames[project, state]["witnesses"]

    def body(frame, name):
        return next(row for row in frame["physics"]["bodies"] if row["body"]["name"] == name)

    def triggered(frame, sensor, who):
        return any(
            event["kind"] == "TriggerEnter" and event["first"]["name"] == sensor and event["second"]["name"] == who
            for event in frame["physics"]["events"]
        )

    clear = witnesses("fps", "clear")
    picks = [pick["node_id"] for pick in clear["interaction"]["picks"]]
    assert picks == ["target_proxy", "target_proxy", "target_proxy", "north_wall"], picks
    assert body(clear, "sentinel_target")["position"][1] == -5.0
    assert clear["effects"]["emitters"]["contact_sparks"]["active_particles"] > 0
    assert clear["effects"]["emitters"]["muzzle_ions"]["active_particles"] > 0
    launch = witnesses("fps", "launch")
    player = body(launch, "player")
    assert triggered(launch, "launch_zone", "player")
    assert player["position"][1] > 2.7 and player["velocity"][1] > 3.0
    eye = launch["interaction"]["camera"]["eye"]
    assert abs(eye[1] - player["position"][1] - 0.56) < 0.001
    assert abs(eye[2] - player["position"][2]) < 0.001
    bolt = witnesses("fps", "bolt")
    assert triggered(bolt, "plasma_bolt", "sentinel_target")
    assert bolt["effects"]["emitters"]["bolt_sparks"]["active_particles"] > 0
    aim = bolt["interaction"]["camera"]
    shot = body(bolt, "plasma_bolt")["velocity"]
    assert aim["target"][0] > aim["eye"][0] and shot[0] > 1.0
    assert abs(shot[0] - 32.0 * (aim["target"][0] - aim["eye"][0])) < 0.01
    boost = witnesses("rally", "boost")
    assert triggered(boost, "boost_zone", "car") and body(boost, "car")["velocity"][2] > 12
    assert boost["effects"]["emitters"]["tail_flare"]["active_particles"] == 36
    crest = witnesses("rally", "crest")
    wheels = crest["physics"]["vehicles"]["driver"]["wheels"]
    assert body(crest, "car")["position"][1] > 5.0
    assert not all(wheel["grounded"] for wheel in wheels)
    assert len(wheels) == 4 and len({tuple(wheel["position"]) for wheel in wheels}) == 4
    braking = witnesses("rally", "brake")
    brake = body(braking, "car")
    assert abs(brake["velocity"][2]) < 8.0
    turned_wheels = braking["physics"]["vehicles"]["driver"]["wheels"]
    assert len({tuple(wheel["rotation"]) for wheel in turned_wheels}) == 4
    lap = witnesses("rally", "lap")
    gates = [event["first"]["name"] for event in lap["physics"]["events"]
             if event["kind"] == "TriggerEnter" and event["second"]["name"] == "car"]
    assert gates == ["boost_zone", "cliff_zone", "harbor_zone", "grid_zone"], gates
    def lap_lamp(view):
        width, height, pixels = decode_rgba_png(frames["rally", view]["png"])
        return sum(
            red > 110 and blue > 90 and green < 0.76 * red and green < 0.80 * blue
            for y in range(height // 9, height * 2 // 5)
            for red, green, blue, _ in pixels[y * width + width // 5:y * width + width * 9 // 20]
        )

    complete_lamp, missed_lamp = lap_lamp("lap"), lap_lamp("missed-gate")
    assert complete_lamp > 24 and missed_lamp * 3 < complete_lamp, (complete_lamp, missed_lamp)
    for name in ("fps", "rally"):
        idle, restart = frames[name, "idle"], frames[name, "restart"]
        assert idle["sha256"] == restart["sha256"], name
        for kind in ("physics", "effects"):
            assert idle["witnesses"][kind] == restart["witnesses"][kind], (name, kind)
    return {"fps_hits": 3, "fps_projectile_hit": True, "fps_jump_y": player["position"][1],
            "rally_boost_z_speed": body(boost, "car")["velocity"][2],
            "rally_brake_z_speed": brake["velocity"][2], "rally_checkpoint_order": gates,
            "completed_lap_lamp_pixels": complete_lamp, "missed_gate_lamp_pixels": missed_lamp,
            "restart_images_match": True}


def verify_game_assets():
    totals = {}
    for game in ("arena_fps_bot", "arcade_rally_3d"):
        project = GAMES / game
        assets = read_json(project / "showcase.json")["assets"]
        assert not assets["external_assets"]
        actual = {path.relative_to(project).as_posix() for path in (project / "assets").rglob("*")
                  if path.is_file() and path.name != "LICENSE.md"}
        assert {row["path"] for row in assets["local_files"]} == actual
        for row in assets["local_files"]:
            assert row["license"] == "CC0-1.0" and row["origin"]
            assert sha256_file(project / row["path"]) == row["sha256"], row["path"]
        totals[game] = len(actual)
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    parser.add_argument("--runtime-manifest", type=Path)
    options = parser.parse_args()
    if not options.controls:
        parser.error("--controls is required for the closing gate")
    player = options.player_bin.resolve(strict=True)
    work = options.out.resolve() if options.out else Path(tempfile.mkdtemp(prefix="age-wave2-gate-"))
    if work.is_relative_to(ROOT):
        parser.error("--out must be outside the repository")
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        parser.error(f"--out must be empty: {work}")
    manifest = options.runtime_manifest
    if manifest is None and not RUNTIMES.issubset(os.environ):
        installed = ROOT.parent / "auto-lang" / "target" / "age-wave2-inprocess" / "runtime-artifacts.json"
        manifest = installed if installed.is_file() else None
    gate = Gate(player, work, runtime_environment(manifest))
    start = perf_counter()
    assets = verify_game_assets()
    frames, artifacts, parity = gate.parity(CASES)
    report = {
        "schema": "ag-examples.wave2-closing-gate/1", "ok": True,
        "player_sha256": sha256_file(player),
        "max_channel_diff": max(side["max_channel_diff"] for case in parity.values()
                                for side in case.values() if isinstance(side, dict)),
        "parity": parity, "gameplay": game_oracles(frames), "cc0_assets": assets,
        "negative": gate.rejects(artifacts), "regressions": gate.regressions(),
        "seconds": round(perf_counter() - start, 6),
    }
    (work / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"PASS Wave 2 gate: {len(parity)} paired states, max channel diff {report['max_channel_diff']}, "
          f"{report['seconds']:.3f}s ({work / 'report.json'})")


if __name__ == "__main__":
    main()
