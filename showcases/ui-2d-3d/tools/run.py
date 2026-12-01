#!/usr/bin/env python3
"""PLAN-021 综合示例公开启动（AG021 T-03，PLAN-054 v2 消费）。

真实窗口入口 = auto-ui/PLAN-054 实际交付的 `mixed_regions_window`（未修改的
引擎产品，metadata 驱动装配）：它消费本项目的
`generated/mixed-regions/{ui.json,world.at}`，在一个真实 OS 窗口里同时呈现
基础 UI、二维图元与三维几何，并支持组件内区域、条件挂卸、resize。
run.py 只做身份/产物校验与进程启动，不含业务逻辑。

用法:
  python showcases/ui-2d-3d/tools/run.py --engine <mixed_regions_window.exe>
  python showcases/ui-2d-3d/tools/run.py --check        # 只校验身份/产物
  python showcases/ui-2d-3d/tools/run.py --engine <exe> --ac-release <lock>

posted/native 探针与验收走 tools/verify.py + checks/（本文件不传 --probe：
054 交付窗口入口的 --probe 相位绑定其自带夹具，不冒充 AG021 证据）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
APP = TOOLS.parent
REPO = APP.parents[1]
LOCK = REPO / "engine-locks" / "auto-ui-054.json"
PRODUCTS = APP / "generated" / "mixed-regions"
SCHEMA = "autographics.node-ui-mixed-regions/2"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_lock() -> dict:
    return json.loads(LOCK.read_text(encoding="utf-8"))


def check_products() -> dict:
    ui_path = PRODUCTS / "ui.json"
    world_path = PRODUCTS / "world.at"
    for p in (ui_path, world_path, PRODUCTS / "identity.json"):
        if not p.is_file():
            raise SystemExit(f"missing product: {p}")
    ui = json.loads(ui_path.read_text(encoding="utf-8"))
    if ui.get("schema") != SCHEMA:
        raise SystemExit(f"wrong ui schema: {ui.get('schema')} (need {SCHEMA})")
    world_sha = sha256_file(world_path)
    if ui.get("world_sha256") != world_sha:
        raise SystemExit("behavior source identity mismatch: ui.json.world_sha256 != world.at")
    ident = json.loads((PRODUCTS / "identity.json").read_text(encoding="utf-8"))
    if (ident.get("provenance") or {}).get("world_sha256") != world_sha:
        raise SystemExit("identity.json does not bind the world source")
    return {"ui_schema": ui["schema"], "world_sha256": world_sha,
            "generator": ident.get("generator"), "api": ident.get("api")}


def check_engine(engine: Path) -> str:
    lock = load_lock()
    if not engine.is_file():
        raise SystemExit(f"engine binary not found: {engine}")
    actual = sha256_file(engine)
    pin = lock["runner"]["sha256"]
    if actual != pin:
        raise SystemExit(
            f"engine SHA mismatch: {actual} != pinned {pin} "
            f"({lock['runner']['binary']} @ {lock['engine']['commit']})")
    return actual


def ac_tools():
    tools = TOOLS if (TOOLS / "ac_release.py").is_file() else REPO / "tools"
    if str(tools) not in sys.path:
        sys.path.insert(0, str(tools))
    import ac_release

    return ac_release


def check_ac_release(path: Path, products: Path) -> tuple[dict, list[tuple[Path, str]]]:
    ac = ac_tools()
    root, lock = ac.load(path, "showcase")
    row = ac.product(lock, "ui-2d-3d", "main", ("mixed-regions",))
    for filename, field in (
        ("ui.json", "ui_sha256"),
        ("world.at", "world_sha256"),
        ("identity.json", "identity_sha256"),
    ):
        ac.verify(ac.regular_file(products, filename), row.get(field), filename)
    return lock, ac.module_files(root, row)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", type=Path, help="pinned mixed_regions_window executable")
    ap.add_argument("--check", action="store_true", help="validate engine/products identity only")
    ap.add_argument("--app-root", type=Path, default=None)
    ap.add_argument("--ac-release", type=Path, help="Windows AC release lock")
    ap.add_argument("--frames", type=int, help="stop an AC window after this many frames")
    ap.add_argument("--report", type=Path, help="directory for the AC window report")
    args = ap.parse_args()
    if (args.frames is not None or args.report) and not args.ac_release:
        ap.error("--frames and --report require --ac-release")
    if args.frames is not None and (args.frames < 1 or args.report is None):
        ap.error("--frames requires a positive count and --report")

    global PRODUCTS
    if args.app_root:
        PRODUCTS = args.app_root.resolve() / "generated" / "mixed-regions"

    facts = check_products()
    print(f"products ok: {json.dumps(facts, ensure_ascii=False)}")
    native = None
    if args.ac_release:
        ac = ac_tools()
        try:
            native = check_ac_release(args.ac_release, PRODUCTS)
            if args.engine:
                engine = ac.regular_file(args.engine.absolute().parent, args.engine.name)
                ac.verify(engine, native[0]["runner_sha256"], "runner")
        except ac.ReleaseError as error:
            raise SystemExit(str(error)) from error
    if args.check:
        return 0
    if not args.engine:
        raise SystemExit("--engine <mixed_regions_window.exe> is required (or use --check)")
    cmd = [str(args.engine.resolve()),
           "--ui", str(PRODUCTS / "ui.json"),
           "--world", str(PRODUCTS / "world.at")]
    if native:
        lock, payloads = native
        print(f"engine ok: sha256={lock['runner_sha256']} lock={args.ac_release.name}")
        cmd += ["--ac-load", str(payloads[0][0].parent)]
        if args.frames is not None:
            cmd += ["--frames", str(args.frames)]
        if args.report:
            cmd += ["--report", str(args.report.resolve())]
    else:
        engine_sha = check_engine(args.engine.resolve())
        print(f"engine ok: sha256={engine_sha} lock={LOCK.name}")
    print("launch:", " ".join(cmd))
    r = subprocess.run(cmd, cwd=args.app_root.resolve() if args.app_root else APP)
    if r.returncode != 0:
        print(f"engine exited {r.returncode}", file=sys.stderr)
    elif native and args.report:
        try:
            report = ac.read_json(args.report / "mixed-regions-native.json")
        except ac.ReleaseError as error:
            raise SystemExit(str(error)) from error
        if (report.get("schema") != "autographics-mixed-regions-run/1"
                or report.get("behavior_backend") != "ac" or report.get("passed") is not True
                or (args.frames is not None and report.get("frames") != args.frames)):
            raise SystemExit("AC Showcase report did not observe the selected backend and frames")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
