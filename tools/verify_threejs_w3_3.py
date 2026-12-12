#!/usr/bin/env python3
"""Exercise the W3-3 NavMesh/IK, Physical Transmission/SSAO/DOF, and Keyframe/Morph examples."""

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
    "webgl_animation_skinning_ik": 4,
    "webgl_materials_physical_transmission": 152,
    "webgl_animation_keyframes": 1,
}


@dataclass
class Frame:
    png: Path
    advanced_sim: dict
    interaction: dict
    stats: dict
    seconds: float

    def pixels(self):
        return decode_rgba_png(self.png)


def require_catalog(catalog):
    found = {meta["id"].removeprefix("threejs/") for meta in catalog}
    if found != set(DEMO_IDS) or len(catalog) != len(DEMO_IDS):
        raise ValueError(f"W3-3 catalog differs from the frozen IDs: {sorted(found)}")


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
        if meta.get("plan") != "PLAN-046" and meta.get("wave") != "W3-3":
            continue
        name = manifest.parent.name
        identity = meta["upstream_r187"]
        assert meta["id"] == f"threejs/{name}" and meta["backends"] == ["av"], meta
        assert meta["plan"] == "PLAN-046" and meta["wave"] == "W3-3", meta
        assert "age3d.advanced-sim-render.v1" in meta["upstream_contracts"], meta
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
            raise AssertionError("the W3-3 catalog accepted a missing example")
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
    adv_json = out / f"{case}-adv.json"
    inter_json = out / f"{case}-inter.json"
    stats_json = out / f"{case}-stats.json"
    result = subprocess.run(
        [
            str(player),
            str(project),
            str(png),
            "--advanced-sim",
            *flags,
            "--advanced-sim-json",
            str(adv_json),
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
    assert result.returncode == 0 and "backend=av" in result.stdout and "profile=age3d.advanced-sim-render.v1" in result.stdout, (
        case,
        result.returncode,
        result.stdout,
        result.stderr,
    )
    adv = json.loads(adv_json.read_bytes())
    assert adv["profile"] == "age3d.advanced-sim-render.v1", adv
    return Frame(
        png,
        adv,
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
    # 1. webgl_animation_skinning_ik
    ik_idle = frame("ik-idle")
    ik_step = frame("ik-step")
    tracker0 = ik_idle.advanced_sim["nav_agents"]["tracker"]
    tracker1 = ik_step.advanced_sim["nav_agents"]["tracker"]
    assert tracker0["path_waypoints"] >= 2 and tracker0["blocked_cells"] > 0, tracker0
    assert tracker1["agent_pos"] != tracker0["agent_pos"], (tracker0, tracker1)
    assert ik_step.advanced_sim["ik_chains"]["main_arm"]["joint_count"] == 5
    assert ik_step.advanced_sim["ik_chains"]["aux_leg"]["effector_error"] < 0.05
    assert pixel_diff_sum(ik_idle, ik_step) > 5000

    # 2. webgl_materials_physical_transmission
    tr_idle = frame("tr-idle")
    tr_opaque = frame("tr-opaque")
    tr_dof = frame("tr-dof")
    assert tr_idle.advanced_sim["transmissions"]["glass_orb"]["transmission"] > 0.9
    assert tr_opaque.advanced_sim["transmissions"]["glass_orb"]["transmission"] == 0.0
    assert pixel_diff_sum(tr_idle, tr_opaque) > 15000
    assert tr_dof.advanced_sim["postfx_advanced"]["dof_enabled"]
    assert not tr_dof.advanced_sim["postfx_advanced"]["ssao_enabled"]
    assert pixel_diff_sum(tr_idle, tr_dof) > 5000

    # 3. webgl_animation_keyframes
    kf_idle = frame("kf-idle")
    kf_step = frame("kf-step")
    kf_morph = frame("kf-morph")
    assert kf_idle.advanced_sim["keyframe_rigs"]["diorama"]["part_count"] == 8
    assert kf_step.advanced_sim["keyframe_rigs"]["diorama"]["clip_time"] > 0.5
    assert pixel_diff_sum(kf_idle, kf_step) > 10000
    assert kf_morph.advanced_sim["keyframe_rigs"]["diorama"]["morph_weight"] > 0.9
    assert pixel_diff_sum(kf_idle, kf_morph) > 2000

    if controls:
        cold, normal = frame("ik-cold"), ik_idle
        assert cold.png.read_bytes() == normal.png.read_bytes()
        assert cold.advanced_sim == normal.advanced_sim

    return {
        "ik_nav_waypoints": tracker0["path_waypoints"],
        "ik_aux_error": round(ik_step.advanced_sim["ik_chains"]["aux_leg"]["effector_error"], 5),
        "ik_step_diff": pixel_diff_sum(ik_idle, ik_step),
        "transmission_diff": pixel_diff_sum(tr_idle, tr_opaque),
        "ssao_dof_diff": pixel_diff_sum(tr_idle, tr_dof),
        "keyframe_step_diff": pixel_diff_sum(kf_idle, kf_step),
        "morph_diff": pixel_diff_sum(kf_idle, kf_morph),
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
        [str(player), str(edited), str(png), "--advanced-sim"],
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
        parser.error(f"Supply the PLAN-188 player with --player-bin: {player}")
    if args.controls and out.is_relative_to(ROOT):
        parser.error("The cold path requires an --out directory outside the repository")

    start = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    ik_dir, tr_dir, kf_dir = (THREEJS / name / "src" for name in DEMO_IDS)
    variants = {
        "ik-idle": (ik_dir, []),
        "ik-step": (ik_dir, ["--step", "1.0", "--step", "1.0"]),
        "tr-idle": (tr_dir, []),
        "tr-opaque": (tr_dir, ["--advanced-sim-command", '{"command":"SetTransmissionParams","id":"glass_orb","ior":1.54,"transmission":0.0,"thickness":1.6,"roughness":0.05,"dispersion":0.65}']),
        "tr-dof": (tr_dir, ["--advanced-sim-command", '{"command":"SetPostFxAdvanced","id":"fx","ssao_enabled":false,"ssao_intensity":0.0,"dof_enabled":true,"dof_focus_distance":8.8,"dof_focus_range":2.0,"dof_bokeh_radius":5.0}']),
        "kf-idle": (kf_dir, []),
        "kf-step": (kf_dir, ["--step", "0.85"]),
        "kf-morph": (kf_dir, ["--advanced-sim-command", '{"command":"SetKeyframeMorph","id":"diorama","morph_weight":0.95}']),
    }
    if args.controls:
        cold = out / "仓外 高级仿真" / "寻路 示例"
        cold.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ik_dir / "main.at", cold / "main.at")
        variants["ik-cold"] = (cold, [])

    with ThreadPoolExecutor(max_workers=4) as pool:
        gallery = pool.submit(check_coverage, args.controls)
        requests = {
            name: pool.submit(run_player, player, out, name, source, flags)
            for name, (source, flags) in variants.items()
        }
        outcomes = check_frames(lambda name: requests[name].result(), args.controls)
        frames = {name: request.result() for name, request in requests.items()}
        if args.controls:
            over_nav = pool.submit(
                reject_change,
                player,
                out,
                "over-nav",
                ik_dir,
                frames["ik-idle"],
                "cell_size: 0.5",
                "cell_size: 0.05",
                "arena_nav.cell_size requires",
            )
            bad_ik = pool.submit(
                reject_change,
                player,
                out,
                "bad-ik-solver",
                ik_dir,
                frames["ik-idle"],
                'solver: "ccd"',
                'solver: "invalid"',
                "main_arm.solver requires",
            )
            outcomes["rejection"] = [over_nav.result(), bad_ik.result()]
        outcomes["coverage"] = gallery.result()

    outcomes["frame_seconds"] = {name: round(frame.seconds, 3) for name, frame in frames.items()}
    outcomes["controls"] = args.controls
    outcomes["total_seconds"] = round(time.perf_counter() - start, 3)
    (out / "verify-w3-3-report.json").write_text(json.dumps(outcomes, indent=2) + "\n", encoding="utf-8")
    print(f"W3-3 gallery PASS ({outcomes['total_seconds']:.3f}s, {out})")


if __name__ == "__main__":
    main()
