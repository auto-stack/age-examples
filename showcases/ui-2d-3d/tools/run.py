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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", type=Path, help="pinned mixed_regions_window executable")
    ap.add_argument("--check", action="store_true", help="validate engine/products identity only")
    ap.add_argument("--app-root", type=Path, default=None)
    args = ap.parse_args()

    global PRODUCTS
    if args.app_root:
        PRODUCTS = args.app_root.resolve() / "generated" / "mixed-regions"

    facts = check_products()
    print(f"products ok: {json.dumps(facts, ensure_ascii=False)}")
    if args.check:
        return 0
    if not args.engine:
        raise SystemExit("--engine <mixed_regions_window.exe> is required (or use --check)")
    engine_sha = check_engine(args.engine.resolve())
    print(f"engine ok: sha256={engine_sha} lock={LOCK.name}")

    cmd = [str(args.engine.resolve()),
           "--ui", str(PRODUCTS / "ui.json"),
           "--world", str(PRODUCTS / "world.at")]
    print("launch:", " ".join(cmd))
    r = subprocess.run(cmd, cwd=APP)
    if r.returncode != 0:
        print(f"engine exited {r.returncode}", file=sys.stderr)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
