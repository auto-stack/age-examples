#!/usr/bin/env python3
"""Wave 3 closing gate acceptance for PLAN-048 / PLAN-190:
AV / AC / A2R three-backend parity across W3-1..W3-4 Track A + 3 Track B flagship showcases.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from verify_threejs_w1_1 import DEFAULT_PLAYER_BIN, decode_rgba_png


ROOT = Path(__file__).resolve().parents[1]
THREEJS = ROOT / "examples" / "threejs"
GAMES = ROOT / "showcases" / "ai-3d-games"
COVERAGE = ROOT / "docs" / "design" / "threejs-r187-coverage.md"
COVERAGE_SHA = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"
TRACK_B_FLAGSHIPS = (
    "xianxia_cloud_realm",
    "voxel_sunlit_sandbox",
    "splat_museum_hybrid",
)


def max_channel_diff(png_a: Path, png_b: Path) -> int:
    w1, h1, p1 = decode_rgba_png(png_a)
    w2, h2, p2 = decode_rgba_png(png_b)
    assert (w1, h1) == (w2, h2), ((w1, h1), (w2, h2))
    diff = 0
    for a, b in zip(p1, p2):
        diff = max(diff, abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2]))
    return diff


def pixel_diff_sum(png_a: Path, png_b: Path) -> int:
    w1, h1, p1 = decode_rgba_png(png_a)
    w2, h2, p2 = decode_rgba_png(png_b)
    assert (w1, h1) == (w2, h2), ((w1, h1), (w2, h2))
    return sum(
        abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
        for a, b in zip(p1, p2)
    )


def run_case(
    player: Path,
    out: Path,
    case: str,
    project: Path,
    profile_flag: str,
    backend: str,
    mod_dir: Path | None,
    prebuilt: bool,
    extra_flags: list[str],
):
    start = time.perf_counter()
    png = out / f"{case}.png"
    stats_json = out / f"{case}-stats.json"
    witness_json = out / f"{case}-witness.json"
    json_flag = {
        "--wave3": "--wave3-json",
        "--large-scene": "--large-scene-json",
        "--compute-shader": "--compute-shader-json",
        "--advanced-sim": "--advanced-sim-json",
        "--gaussian-splat": "--gaussian-splat-json",
    }[profile_flag]

    cmd = [
        str(player),
        str(project),
        str(png),
        profile_flag,
    ]
    if backend == "ac":
        assert mod_dir is not None
        cmd.extend(["--ac-load" if prebuilt else "--ac-modules", str(mod_dir)])
    elif backend == "a2r":
        assert mod_dir is not None
        cmd.extend(["--a2r-load" if prebuilt else "--a2r-modules", str(mod_dir)])
    cmd.extend([*extra_flags, json_flag, str(witness_json), "--stats-json", str(stats_json)])

    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=90)
    assert res.returncode == 0 and f"backend={backend}" in res.stdout, (
        case,
        backend,
        res.returncode,
        res.stdout,
        res.stderr,
    )
    return {
        "png": png,
        "witness": json.loads(witness_json.read_bytes()),
        "stats": json.loads(stats_json.read_bytes()),
        "seconds": round(time.perf_counter() - start, 3),
    }


def verify_metadata():
    assert hashlib.sha256(COVERAGE.read_bytes()).hexdigest() == COVERAGE_SHA
    for name in TRACK_B_FLAGSHIPS:
        dir_ = GAMES / name
        meta = json.loads((dir_ / "showcase.json").read_bytes())
        assert meta["id"] == f"showcases/ai-3d-games/{name}", meta
        assert meta["plan"] == "PLAN-048" and meta["wave"] == "W3-Closing-Gate", meta
        assert meta["backends"] == ["av", "ac", "a2r"], meta
        assert meta["assets"] == {"procedural_only": True, "external_assets": []}, meta
        src = (dir_ / "src" / "main.at").read_text(encoding="utf-8")
        assert f"node {meta['entry_node']} {{" in src, meta
    gal = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "gallery.py"), "validate", "--all"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=15,
    )
    assert gal.returncode == 0 and "12 logical IDs, 22 subentries, 6 engine locks" in gal.stdout, (
        gal.stdout + gal.stderr
    )
    return {"gallery": [12, 22, 6], "flagships": len(TRACK_B_FLAGSHIPS)}


def expect_reject(player: Path, out: Path, name: str, project: Path, flags: list[str], seed_png: Path):
    png = out / f"neg-{name}.png"
    png.write_bytes(seed_png.read_bytes())
    res = subprocess.run(
        [str(player), str(project), str(png), "--wave3", *flags],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert res.returncode != 0, (name, res.stdout, res.stderr)
    assert png.read_bytes() == seed_png.read_bytes(), f"{name} mutated existing PNG on failure"
    return {"case": name, "stderr": res.stderr.strip().splitlines()[-1] if res.stderr.strip() else ""}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    args = parser.parse_args()
    player, out = args.player_bin.resolve(), args.out.resolve()
    if not player.is_file():
        parser.error(f"Missing age-scene-player binary: {player}")
    if args.controls and out.is_relative_to(ROOT):
        parser.error("--controls requires --out outside the repository")

    t0 = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    meta_info = verify_metadata()

    parity_specs = [
        ("track-a-w3-1", THREEJS / "webgl_batch_lod_bvh" / "src", "--large-scene", []),
        ("track-a-w3-2", THREEJS / "webgpu_compute_points" / "src", "--compute-shader", []),
        ("track-a-w3-3", THREEJS / "webgl_materials_physical_transmission" / "src", "--advanced-sim", []),
        ("track-a-w3-4", THREEJS / "webgpu_gaussian_splat" / "src", "--gaussian-splat", []),
        ("flagship-xianxia", GAMES / "xianxia_cloud_realm" / "src", "--wave3", []),
        (
            "flagship-xianxia-act",
            GAMES / "xianxia_cloud_realm" / "src",
            "--wave3",
            [
                "--step",
                "0.5",
                "--advanced-sim-command",
                '{"command":"SetNavGoal","id":"sword_immortal","goal":[3.5,2.5,-4.0]}',
            ],
        ),
        ("flagship-voxel", GAMES / "voxel_sunlit_sandbox" / "src", "--wave3", []),
        (
            "flagship-voxel-mine",
            GAMES / "voxel_sunlit_sandbox" / "src",
            "--wave3",
            [
                "--large-scene-command",
                '{"command":"SetVoxel","id":"voxel_island","x":6,"y":5,"z":6,"block":2}',
            ],
        ),
        ("flagship-splat", GAMES / "splat_museum_hybrid" / "src", "--wave3", []),
        (
            "flagship-splat-edit",
            GAMES / "splat_museum_hybrid" / "src",
            "--wave3",
            [
                "--gaussian-splat-command",
                '{"command":"SetSplatParams","id":"star_relic","splat_scale":1.35,"opacity_scale":0.95,"sort_mode":"none","depth_test":false}',
            ],
        ),
    ]

    def verify_triplet(item):
        tag, proj, flag, extra = item
        av = run_case(player, out, f"{tag}-av", proj, flag, "av", None, False, extra)
        ac_dir = out / "mods" / f"{tag}-ac"
        a2r_dir = out / "mods" / f"{tag}-a2r"
        ac = run_case(player, out, f"{tag}-ac", proj, flag, "ac", ac_dir, False, extra)
        a2r = run_case(player, out, f"{tag}-a2r", proj, flag, "a2r", a2r_dir, False, extra)
        d_ac = max_channel_diff(av["png"], ac["png"])
        d_a2r = max_channel_diff(av["png"], a2r["png"])
        assert d_ac == 0 and d_a2r == 0, (tag, d_ac, d_a2r)
        assert av["witness"] == ac["witness"] == a2r["witness"], tag
        return tag, {
            "av_ac_diff": d_ac,
            "av_a2r_diff": d_a2r,
            "av_s": av["seconds"],
            "ac_s": ac["seconds"],
            "a2r_s": a2r["seconds"],
            "av": av,
            "ac_dir": ac_dir,
            "a2r_dir": a2r_dir,
        }

    with ThreadPoolExecutor(max_workers=2) as pool:
        parity_results = dict(pool.map(verify_triplet, parity_specs))

    # Action deltas & Restart determinism on Flagships
    xianxia_diff = pixel_diff_sum(
        parity_results["flagship-xianxia"]["av"]["png"],
        parity_results["flagship-xianxia-act"]["av"]["png"],
    )
    voxel_diff = pixel_diff_sum(
        parity_results["flagship-voxel"]["av"]["png"],
        parity_results["flagship-voxel-mine"]["av"]["png"],
    )
    splat_diff = pixel_diff_sum(
        parity_results["flagship-splat"]["av"]["png"],
        parity_results["flagship-splat-edit"]["av"]["png"],
    )
    assert xianxia_diff > 5000 and voxel_diff > 500 and splat_diff > 5000, (
        xianxia_diff,
        voxel_diff,
        splat_diff,
    )

    splat_proj = GAMES / "splat_museum_hybrid" / "src"
    splat_reset = run_case(
        player,
        out,
        "flagship-splat-reset",
        splat_proj,
        "--wave3",
        "av",
        None,
        False,
        [
            "--gaussian-splat-command",
            '{"command":"SetSplatParams","id":"star_relic","splat_scale":1.35,"opacity_scale":0.95,"sort_mode":"none","depth_test":false}',
            "--send",
            "Restart",
        ],
    )
    assert splat_reset["png"].read_bytes() == parity_results["flagship-splat"]["av"]["png"].read_bytes()

    controls_info = {}
    if args.controls:
        # 1. Prebuilt cold load AC & A2R
        ac_dir = parity_results["flagship-splat"]["ac_dir"]
        a2r_dir = parity_results["flagship-splat"]["a2r_dir"]
        ac_load = run_case(player, out, "flagship-splat-ac-load", splat_proj, "--wave3", "ac", ac_dir, True, [])
        a2r_load = run_case(player, out, "flagship-splat-a2r-load", splat_proj, "--wave3", "a2r", a2r_dir, True, [])
        assert max_channel_diff(parity_results["flagship-splat"]["av"]["png"], ac_load["png"]) == 0
        assert max_channel_diff(parity_results["flagship-splat"]["av"]["png"], a2r_load["png"]) == 0

        # 2. Cold UTF-8 non-ASCII path
        cold_dir = out / "仓外 旗舰门禁" / "仙侠 沙盒"
        cold_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(GAMES / "xianxia_cloud_realm" / "src" / "main.at", cold_dir / "main.at")
        cold_av = run_case(player, out, "cold-xianxia", cold_dir, "--wave3", "av", None, False, [])
        assert cold_av["png"].read_bytes() == parity_results["flagship-xianxia"]["av"]["png"].read_bytes()

        # 3. Negative tamper & missing dir checks
        seed_png = parity_results["flagship-splat"]["av"]["png"]
        neg_missing = expect_reject(player, out, "missing-ac", splat_proj, ["--ac-load", str(out / "does-not-exist")], seed_png)

        tex_receipt = ac_dir / "main.wave2-textures.json"
        orig_tex = tex_receipt.read_bytes()
        tex_receipt.write_text("{}", encoding="utf-8")
        neg_ac_tamper = expect_reject(player, out, "tamper-ac", splat_proj, ["--ac-load", str(ac_dir)], seed_png)
        tex_receipt.write_bytes(orig_tex)

        a2r_receipt = a2r_dir / "main.a2rmod.json"
        orig_a2r = a2r_receipt.read_bytes()
        a2r_receipt.write_text('{"abi":"bad"}', encoding="utf-8")
        neg_a2r_tamper = expect_reject(player, out, "tamper-a2r", splat_proj, ["--a2r-load", str(a2r_dir)], seed_png)
        a2r_receipt.write_bytes(orig_a2r)

        controls_info = {
            "prebuilt_parity": "PASS",
            "cold_utf8_match": True,
            "rejections": [neg_missing, neg_ac_tamper, neg_a2r_tamper],
        }

    report = {
        "metadata": meta_info,
        "parity": {
            k: {fk: fv for fk, fv in v.items() if fk not in ("av", "ac_dir", "a2r_dir")}
            for k, v in parity_results.items()
        },
        "flagship_deltas": {
            "xianxia_diff": xianxia_diff,
            "voxel_diff": voxel_diff,
            "splat_diff": splat_diff,
            "splat_restart_identical": True,
        },
        "controls": controls_info,
        "total_seconds": round(time.perf_counter() - t0, 3),
    }
    (out / "verify-w3-gate-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wave 3 closing gate PASS ({report['total_seconds']:.3f}s, {out})")


if __name__ == "__main__":
    main()
