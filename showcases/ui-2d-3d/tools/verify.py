#!/usr/bin/env python3
"""PLAN-021 综合示例验收（AG021 T-03/T-04，PLAN-054 v2 消费）。

固定消费面（engine-locks/auto-ui-054.json）：auto-ui @ 9c13cca4 +
auto-lang @ 30b396d72 + SDK681 + 本 Plan 重建的 node2d-lower /
mixed_regions_window（SHA 绑定）。

控制链：身份 → 冷再生字节一致 → 源变更 → 生成/消费负控 → 离屏 GPU 契约
（每例单进程）→ 真窗口 posted 探针 → 054 交付入口在其冻结夹具上的控制。
退出 0 当且仅当全部要求通过；回执写 previews/ui-2d-3d/acceptance.json。

用法：
  python showcases/ui-2d-3d/tools/verify.py --controls \
    --engine-root <auto-ui checkout @ 9c13cca4> \
    --generator <node2d-lower.exe> --engine <mixed_regions_window.exe> \
    [--target-dir DIR] [--out DIR] [--skip-window]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
APP = TOOLS.parent
REPO = APP.parents[1]
LOCK_PATH = REPO / "engine-locks" / "auto-ui-054.json"
PRODUCTS = APP / "generated" / "mixed-regions"
SRC = APP / "src"
CHECKS = APP / "checks"
SCHEMA = "autographics.node-ui-mixed-regions/2"
GENERATOR_ID = "autographics-node2d-pilot plan054 node-ui-mixed-regions"
PROFILE = "node-ui-mixed-regions"

TESTS = [
    "assembly_is_metadata_driven_and_at_the_live_region_cap",
    "ui_button_drives_text_and_both_root_regions",
    "region_inputs_feed_ui_without_reaching_the_button",
    "same_def_component_instances_are_isolated",
    "explicit_steps_advance_once_and_redraw_never_ticks",
    "conditional_unmount_releases_one_region_and_keeps_the_other",
    "resize_keeps_real_layout_and_routing",
    "damaged_products_are_named_and_repair_restores",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list, cwd: Path | None = None, timeout: int = 3600, env: dict | None = None):
    e = dict(os.environ, CARGO_TERM_COLOR="never", RUST_MIN_STACK="16777216")
    if env:
        e.update(env)
    return subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=timeout)


def generate(generator: Path, entry: Path, out: Path):
    return run([str(generator), "--profile", PROFILE, "--entry", str(entry), "--out", str(out)],
               timeout=600)


def products_identity(products: Path, regen: Path) -> None:
    for name in ("ui.json", "world.at"):
        assert (products / name).read_bytes() == (regen / name).read_bytes(), \
            f"{name} cold regeneration differs"
    ia = json.loads((products / "identity.json").read_text(encoding="utf-8"))
    ib = json.loads((regen / "identity.json").read_text(encoding="utf-8"))
    assert ia["generator"] == ib["generator"] == GENERATOR_ID
    assert ia["api"] == ib["api"] == SCHEMA
    assert ia["user_source_sha256"] == ib["user_source_sha256"]
    assert ia["closure"] == ib["closure"], "closure manifest drift"
    pa = dict(ia["provenance"])
    pb = dict(ib["provenance"])
    assert pa.pop("product") == products.name
    assert pb.pop("product") == regen.name
    assert pa == pb, "identity differs beyond the product label"
    assert sha256_file(regen / "world.at") == ia["user_source_sha256"]
    ca = {p.name: sha256_file(p) for p in (products / "closure").glob("*.at")}
    cb = {p.name: sha256_file(p) for p in (regen / "closure").glob("*.at")}
    assert ca == cb, "closure module bytes differ"


def expect_fail(generator: Path, entry: Path, out: Path, needle: str, label: str) -> str:
    r = generate(generator, entry, out)
    text = (r.stderr or "") + (r.stdout or "")
    assert r.returncode != 0, f"{label}: generator must refuse"
    assert needle in text, f"{label}: named refusal missing ({needle}): {text[:300]}"
    return f"{label}: refused"


def negative_controls(generator: Path, out: Path) -> list[str]:
    facts = []
    base = out / "neg"
    shutil.rmtree(base, ignore_errors=True)

    def staged(name: str) -> Path:
        d = base / name
        shutil.copytree(SRC, d / "src")
        return d

    d = staged("side641")
    main = d / "src" / "main.at"
    main.write_text(main.read_text(encoding="utf-8").replace("width: 160", "width: 641", 1),
                    encoding="utf-8")
    facts.append(expect_fail(generator, d / "src" / "main.at", d / "out", "region", "side>640"))

    d = staged("five-regions")
    main = d / "src" / "main.at"
    extra = "\n".join(
        f"                view-2d rx{i} {{ width: 16, height: 16, shape2d q {{ kind: quad, x: 0, y: 0, w: 4, h: 4, color: (1, 2, 3) }} }}"
        for i in range(3))
    text = main.read_text(encoding="utf-8")
    text = text.replace(
        "            }\n            Pair pair { }",
        "                " + extra + "\n            }\n            Pair pair { }", 1)
    main.write_text(text, encoding="utf-8")
    facts.append(expect_fail(generator, d / "src" / "main.at", d / "out", "region", "regions>4"))

    d = staged("nine-elems")
    main = d / "src" / "main.at"
    shapes = "\n".join(
        f"                    shape2d s{i} {{ kind: quad, x: {i}, y: 40, w: 4, h: 4, color: (10, 20, 30) }}"
        for i in range(7))
    text = main.read_text(encoding="utf-8")
    text = text.replace("                }\n                view-3d layer3d {",
                        "                    " + shapes + "\n                }\n                view-3d layer3d {", 1)
    main.write_text(text, encoding="utf-8")
    facts.append(expect_fail(generator, d / "src" / "main.at", d / "out",
                             "exceeds the frozen 8-element budget", "scene>8"))

    d = staged("five-texts")
    main = d / "src" / "main.at"
    text = main.read_text(encoding="utf-8")
    text = text.replace("            text clicks_text { text: .clicks }",
                        '            text clicks_text { text: .clicks }\n            text overflow { text: "x" }', 1)
    main.write_text(text, encoding="utf-8")
    facts.append(expect_fail(generator, d / "src" / "main.at", d / "out",
                             "text element count", "texts>4"))

    d = staged("nine-instances")
    main = d / "src" / "main.at"
    extra = "\n                ".join(f"Dial q{i} {{ }}" for i in range(5))
    text = main.read_text(encoding="utf-8")
    text = text.replace("            Pair pair { }",
                        "            row many {\n                " + extra + "\n            }\n            Pair pair { }", 1)
    main.write_text(text, encoding="utf-8")
    facts.append(expect_fail(generator, d / "src" / "main.at", d / "out", "instance", "instances>8"))
    return facts


def consumer_checks(harness: Path, out: Path) -> list[str]:
    facts = []
    ui = PRODUCTS / "ui.json"
    world = PRODUCTS / "world.at"
    r = run([str(harness), "--check", "--ui", str(ui), "--world", str(world)], timeout=120)
    assert r.returncode == 0, f"consumer check on authored products failed: {r.stderr[-400:]}"

    bad = out / "bad-world.at"
    bad.write_bytes(world.read_bytes() + b"\n// tamper\n")
    r = run([str(harness), "--check", "--ui", str(ui), "--world", str(bad)], timeout=120)
    assert r.returncode != 0 and ("identity" in r.stderr or "sha" in r.stderr), \
        f"tampered world must be named-refused: {r.stderr[-400:]}"
    facts.append("tampered behavior source: named refusal")

    drifted = out / "drifted-ui.json"
    drifted.write_text(ui.read_text(encoding="utf-8").replace(SCHEMA, SCHEMA[:-1] + "3"),
                       encoding="utf-8")
    r = run([str(harness), "--check", "--ui", str(drifted), "--world", str(world)], timeout=120)
    assert r.returncode != 0 and "schema" in r.stderr, \
        f"schema drift must be named-refused: {r.stderr[-400:]}"
    facts.append("schema drift: named refusal")

    v1 = out / "v1-ui.json"
    v1.write_text(ui.read_text(encoding="utf-8").replace(SCHEMA, "autographics.node-ui-mixed/1"),
                  encoding="utf-8")
    r = run([str(harness), "--check", "--ui", str(v1), "--world", str(world)], timeout=120)
    assert r.returncode != 0 and "schema" in r.stderr, \
        f"v1 artifact must not enter the v2 entry: {r.stderr[-400:]}"
    facts.append("v1 artifact rejected by the v2 entry")
    facts.append("authored products: accepted by the delivered v2 consumer entry")
    return facts


def materialize_harness(engine_root: Path, out: Path) -> Path:
    ws = out / "harness"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "src").mkdir(parents=True)
    (ws / "tests").mkdir()
    (ws / ".cargo").mkdir()
    driver = engine_root / "experimental" / "autographics-auto-driver"
    agp = engine_root / "experimental" / "autographics-prototype"
    (ws / "Cargo.toml").write_text(
        "[package]\nname = \"ag021-harness\"\nversion = \"0.1.0\"\nedition = \"2021\"\n\n"
        "[[bin]]\nname = \"ag021_regions_window\"\npath = \"src/main.rs\"\n\n"
        f"[dependencies]\nautographics-auto-driver = {{ path = {str(driver)!r} }}\n"
        f"agp = {{ path = {str(agp)!r} }}\n"
        "winit = \"0.30.13\"\nserde_json = \"1\"\n\n"
        "[profile.dev]\ndebug = 0\n\n[workspace]\n", encoding="utf-8")
    (ws / ".cargo" / "config.toml").write_text(
        "[target.x86_64-pc-windows-msvc]\nrustflags = [\"-C\", \"link-arg=/STACK:33554432\"]\n\n"
        "[env]\nRUST_MIN_STACK = \"16777216\"\n", encoding="utf-8")
    shutil.copyfile(CHECKS / "mixed_regions_window.rs", ws / "src" / "main.rs")
    shutil.copyfile(CHECKS / "mixed_regions_contract.rs", ws / "tests" / "mixed_regions_contract.rs")
    return ws


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--engine-root", type=Path)
    ap.add_argument("--generator", type=Path)
    ap.add_argument("--engine", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--target-dir", type=Path, default=None)
    ap.add_argument("--skip-window", action="store_true")
    ap.add_argument("--skip-contract", action="store_true")
    args = ap.parse_args()
    if not args.controls:
        print(__doc__)
        return 0
    for req in ("engine_root", "generator", "engine"):
        assert getattr(args, req), f"--controls requires --{req.replace('_', '-')}"

    out = (args.out or (Path("D:/autostack/plan-artifacts/plan-021/ag-examples") / "verify-out")
           ).resolve()
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    engine_root = args.engine_root.resolve()
    generator = args.generator.resolve()
    engine = args.engine.resolve()
    facts: dict = {"plan": "PLAN-021", "app": "ag-examples/showcases/ui-2d-3d",
                   "engine_plan": "auto-ui/PLAN-054"}

    # a. identity pins
    head = run(["git", "-C", str(engine_root), "rev-parse", "HEAD"]).stdout.strip()
    assert head == lock["engine"]["commit"], f"engine root {head} != pinned {lock['engine']['commit']}"
    assert sha256_file(generator) == lock["generator"]["sha256"], "generator SHA mismatch"
    assert sha256_file(engine) == lock["runner"]["sha256"], "engine window binary SHA mismatch"
    spec = engine_root / lock["engine"]["canonical_spec"]
    assert spec.is_file() and sha256_file(spec) == lock["engine"]["canonical_spec_sha256"], \
        "canonical 054 Spec SHA mismatch"
    facts["identity"] = {
        "engine_commit": head,
        "generator_sha256": lock["generator"]["sha256"],
        "runner_sha256": lock["runner"]["sha256"],
        "canonical_spec_sha256": lock["engine"]["canonical_spec_sha256"],
    }
    print(f"identity: {json.dumps(facts['identity'])}")

    # b/c. cold regeneration + real source mutation
    with tempfile.TemporaryDirectory() as td:
        regen = Path(td) / "regen"
        r = generate(generator, SRC / "main.at", regen)
        assert r.returncode == 0, f"cold regeneration failed: {(r.stderr or r.stdout)[-500:]}"
        products_identity(PRODUCTS, regen)
        facts["regeneration"] = "byte-identical (ui.json/world.at/closure; identity modulo product label)"
        print("regeneration: byte-identical")

        mut_src = Path(td) / "mut" / "src"
        shutil.copytree(SRC, mut_src)
        main_at = mut_src / "main.at"
        text = main_at.read_text(encoding="utf-8")
        assert ".off2 = .off2 + 8" in text
        main_at.write_text(text.replace(".off2 = .off2 + 8", ".off2 = .off2 + 16", 1),
                           encoding="utf-8")
        r = generate(generator, mut_src / "main.at", Path(td) / "mut-out")
        assert r.returncode == 0, f"mutated source must regenerate: {(r.stderr or r.stdout)[-300:]}"
        assert (Path(td) / "mut-out" / "world.at").read_bytes() != (PRODUCTS / "world.at").read_bytes(), \
            "source mutation must change world.at"
        facts["source_mutation"] = "off2 +8 -> +16 regenerates a different world (real Auto business)"
        print("source mutation: world changed")

    # d. generator negatives
    facts["negative_controls"] = negative_controls(generator, out)

    # e. harness build + consumer checks
    ws = materialize_harness(engine_root, out)
    target = (args.target_dir or (out / "target")).resolve()
    env = {"CARGO_TARGET_DIR": str(target)}
    r = run(["cargo", "build", "--offline", "--bin", "ag021_regions_window"], cwd=ws, env=env)
    assert r.returncode == 0, f"window harness build failed: {r.stderr[-800:]}"
    harness = target / "debug" / "ag021_regions_window.exe"
    facts["consumer"] = consumer_checks(harness, out)

    # f. offscreen GPU contract, one test per process (driver teardown quirk)
    if not args.skip_contract:
        results = {}
        for name in TESTS:
            r = run(["cargo", "test", "--offline", "--test", "mixed_regions_contract", name,
                     "--", "--exact", "--test-threads=1"], cwd=ws,
                    env={**env, "AG021_APP": str(APP)})
            assert r.returncode == 0, f"contract {name} failed:\n{r.stdout[-3000:]}\n{r.stderr[-1500:]}"
            results[name] = "ok"
        facts["contract"] = {"suite": "mixed_regions_contract", "cases": results,
                             "isolation": "one process per case (GPU teardown quirk named in Plan)"}
        print(f"contract: {len(results)}/{len(TESTS)} passed (one process per case)")

    # g. real-window probes
    if not args.skip_window:
        win_rep = out / "window"
        r = run([str(harness), "--ui", str(PRODUCTS / "ui.json"), "--world", str(PRODUCTS / "world.at"),
                 "--probe", "--report", str(win_rep)], timeout=240)
        win = json.loads((win_rep / "ag021-regions-window.json").read_text(encoding="utf-8"))
        assert r.returncode == 0 and win.get("passed") is True, "AG021 real-window probe failed"
        # delivered 054 entry control on its own frozen fixture (engine-side sanity)
        fixture = engine_root / "experimental/autographics-node2d-pilot/generated-node-mixed-regions/ui-dash-regions"
        eng_rep = out / "engine-entry"
        r = run([str(engine), "--ui", str(fixture / "ui.json"), "--world", str(fixture / "world.at"),
                 "--probe", "--report", str(eng_rep)], timeout=240)
        assert r.returncode == 0, "delivered 054 window entry control failed on its frozen fixture"
        facts["windows"] = {
            "ag021_harness": {
                "passed": True, "scale_factor": win.get("scale_factor"),
                "posted_clicks": win.get("posted_clicks"),
                "count": win.get("count"), "clicks": win.get("clicks"),
                "hidden_active": win.get("hidden", {}).get("active_count"),
                "remount_epoch": win.get("remounted", {}).get("epoch_a"),
                "resize_clicked": win.get("resize", {}).get("clicked_after_resize"),
                "idle_no_tick": win.get("idle_no_tick"), "steps": win.get("steps"),
                "new_run": win.get("new_run"),
            },
            "delivered_engine_entry": "passed on PLAN-054 frozen fixture (unmodified binary)",
            "os_channel": "posted (real native SendInput/focus/DPI-switch stays a manual/authorized gate)",
        }
        print(f"windows: harness probe passed (scale={win.get('scale_factor')}); "
              f"delivered 054 entry control passed")

    receipt = {
        "app": "ag-examples/showcases/ui-2d-3d",
        "engine_lock": "engine-locks/auto-ui-054.json",
        "api": SCHEMA,
        **facts,
    }
    dest = REPO / "previews" / "ui-2d-3d" / "acceptance.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(receipt, indent=1, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")
    print(f"receipt: {dest}")
    print("PLAN-021 verify --controls: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
