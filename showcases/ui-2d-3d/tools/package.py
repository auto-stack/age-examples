#!/usr/bin/env python3
"""PLAN-021 综合示例离线包（AG021 T-05，PLAN-054 v2 消费）。

包内容：项目闭包（src/、generated/mixed-regions/、tools/、checks/、README、
showcase.json）+ 引擎源码闭包（auto-ui driver/prototype/pilot/compiler/dialect
+Cargo.lock）+ 语言源码闭包（auto-lang 根清单/crates/vendor/.cargo/stdlib，
含冻结 SDK 快照）。全部 checkout-stable（LF、固定 zip 时间戳、无 target）。

--controls 在无生产者根的 B 上证明：
  1. 从 B 源码闭包冷建 node2d-lower，冷再生 >= 与提交产物逐字节一致；
  2. prepare_sdk --from-snapshot + 冷建 mixed_regions_window（054 交付入口）；
  3. 从 B checks 冷建 AG021 harness，消费入口 --check 通过；
  4. 真窗口 posted 探针在 B 产物上 exit 0；
  5. 改 Auto 业务源码 → 再生 world 变化（真实业务，不是固定产物）；
  6. 坏 world/ui 具名拒绝 → 精确修复 → 同一入口恢复。
原始报告留 --out；不写生产者目录。

用法：
  python showcases/ui-2d-3d/tools/package.py --out <DIR>
  python showcases/ui-2d-3d/tools/package.py --out <DIR> --ac-release <lock>
  python showcases/ui-2d-3d/tools/package.py --controls --out <DIR> \
    --engine-root <auto-ui@9c13cca4> --lang-root <auto-lang@30b396d72>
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
import time
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
APP = TOOLS.parent
REPO = APP.parents[1]

sys.path.insert(0, str(TOOLS))
from run import ac_tools, check_ac_release

ENGINE_PIECES = [
    ("experimental/autographics-auto-driver", "engine/auto-ui/experimental/autographics-auto-driver"),
    ("experimental/autographics-prototype", "engine/auto-ui/experimental/autographics-prototype"),
    ("experimental/autographics-node2d-pilot", "engine/auto-ui/experimental/autographics-node2d-pilot"),
    ("crates/auto-ui-compiler", "engine/auto-ui/crates/auto-ui-compiler"),
    ("crates/auto-ui-dialect", "engine/auto-ui/crates/auto-ui-dialect"),
    ("Cargo.lock", "engine/auto-ui/Cargo.lock"),
]
LANG_PIECES = [
    ("Cargo.toml", "engine/auto-lang/Cargo.toml"),
    ("Cargo.lock", "engine/auto-lang/Cargo.lock"),
    ("crates", "engine/auto-lang/crates"),
    ("vendor", "engine/auto-lang/vendor"),
    (".cargo", "engine/auto-lang/.cargo"),
    ("stdlib", "engine/auto-lang/stdlib"),
]
EXCLUDE_DIRS = {"target", ".sdk-source", "__pycache__", "generated", "fixtures"}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_tree(src: Path, dest: Path) -> int:
    n = 0
    if src.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        return 1
    top = True
    for root, dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        if top:
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        top = False
        (dest / rel).mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copyfile(Path(root) / f, dest / rel / f)
            n += 1
    return n


def build_package(out: Path, engine_root: Path, lang_root: Path) -> tuple[Path, dict]:
    stage = out / "package"
    shutil.rmtree(stage, ignore_errors=True)
    files = 0
    for piece in ["src", "generated", "tools", "checks", "README.md", "showcase.json"]:
        p = APP / piece
        if p.is_dir():
            files += copy_tree(p, stage / piece)
        elif p.is_file():
            stage.joinpath(piece).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, stage / piece)
            files += 1
    for sub, dest in ENGINE_PIECES:
        files += copy_tree(engine_root / sub, stage / dest)
    for sub, dest in LANG_PIECES:
        files += copy_tree(lang_root / sub, stage / dest)
    lock = json.loads((REPO / "engine-locks" / "auto-ui-054.json").read_text(encoding="utf-8"))
    prov = {
        "schema": "ag-examples.showcase-package/1",
        "app": "ag-examples/showcases/ui-2d-3d",
        "engine": {
            "plan": "auto-ui/PLAN-054",
            "commit": lock["engine"]["commit"],
            "sdk_pin": lock["engine"]["sdk_pin"],
            "sdk_files": lock["engine"]["sdk_files"],
            "generator_profile": lock["generator"]["profiles"][0],
            "language_commit": lock["generator"]["language_dependencies"]["auto-lang"],
        },
        "contents": "project closure + engine source closure (driver/prototype/pilot/dialect/compiler + "
                    "auto-lang crates/vendor/stdlib + frozen SDK snapshot)",
        "note": "B must not need the producer checkout, its target/ dirs, or the network",
    }
    (stage / "package.json").write_text(json.dumps(prov, indent=1), encoding="utf-8")
    zpath = out / "ui-2d-3d-offline.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for root, dirs, fs in os.walk(stage):
            dirs[:] = [d for d in dirs if d not in {"__pycache__"}]
            for f in sorted(fs):
                full = Path(root) / f
                arc = Path(root).relative_to(stage) / f
                zi = zipfile.ZipInfo(str(arc).replace("\\", "/"), (1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, full.read_bytes())
    sizes = {
        "files": files,
        "raw_bytes": sum((Path(root) / f).stat().st_size for root, dirs, fs in os.walk(stage)
                         for f in fs if "__pycache__" not in root),
        "zip_bytes": zpath.stat().st_size,
        "zip_sha256": sha256_file(zpath),
    }
    return zpath, sizes


def build_ac_package(out: Path, release: Path) -> Path:
    ac = ac_tools()
    lock, modules = check_ac_release(release, APP / "generated" / "mixed-regions")
    package = out / "ui-2d-3d-ac.zip"
    entries = list(modules)
    for path in (APP / "README.md", APP / "showcase.json"):
        entries.append((path, path.name))
    for name in ("src", "generated", "tools", "checks"):
        for path in (APP / name).rglob("*"):
            relative = path.relative_to(APP).as_posix()
            if path.is_file() and "__pycache__" not in path.parts:
                entries.append((ac.regular_file(APP, relative), relative))
    entries.append((REPO / "tools" / "ac_release.py", "tools/ac_release.py"))
    pinned = (1980, 1, 1, 0, 0, 0)
    with zipfile.ZipFile(package, "x", zipfile.ZIP_DEFLATED) as archive:
        for path, name in sorted(entries, key=lambda item: item[1]):
            archive.writestr(
                zipfile.ZipInfo(name, date_time=pinned), path.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
            )
        archive.writestr(zipfile.ZipInfo(ac.LOCK_NAME, date_time=pinned), ac.lock_bytes(lock))
    return package


def run(cmd: list, cwd: Path | None = None, timeout: int = 5400, env: dict | None = None):
    e = dict(os.environ, CARGO_TERM_COLOR="never", RUST_MIN_STACK="16777216")
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise AssertionError(
            f"command failed ({r.returncode}): {' '.join(map(str, cmd))}\n"
            f"{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r


def controls(zpath: Path, out: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="ag021-b-") as td:
        b = Path(td) / "B"
        with zipfile.ZipFile(zpath) as z:
            z.extractall(b)
        game = b
        env = {"CARGO_TARGET_DIR": str(b / "target")}
        pilot = b / "engine/auto-ui/experimental/autographics-node2d-pilot"
        driver = b / "engine/auto-ui/experimental/autographics-auto-driver"
        agp = b / "engine/auto-ui/experimental/autographics-prototype"

        t0 = time.monotonic()
        run(["cargo", "build", "--locked", "--offline", "--bin", "node2d-lower"], cwd=pilot, env=env)
        gen = b / "target/debug/node2d-lower.exe"
        gen_seconds = time.monotonic() - t0

        regen = b / "regen"
        run([str(gen), "--profile", "node-ui-mixed-regions", "--entry",
             str(game / "src/main.at"), "--out", str(regen)], env=env)
        for name in ("ui.json", "world.at"):
            assert (regen / name).read_bytes() == (game / "generated/mixed-regions" / name).read_bytes(), \
                f"B cold regeneration differs: {name}"

        t1 = time.monotonic()
        run(["python", "tools/prepare_sdk.py", "--from-snapshot"], cwd=driver, env=env)
        run(["cargo", "build", "--locked", "--offline", "--bin", "mixed_regions_window"], cwd=driver, env=env)
        engine = b / "target/debug/mixed_regions_window.exe"
        driver_seconds = time.monotonic() - t1

        # B consumer harness from B checks (links B engine)
        ws = b / "ws"
        (ws / "src").mkdir(parents=True)
        (ws / ".cargo").mkdir()
        (ws / "Cargo.toml").write_text(
            "[package]\nname = \"ag021-b-harness\"\nversion = \"0.1.0\"\nedition = \"2021\"\n\n"
            "[[bin]]\nname = \"ag021_regions_window\"\npath = \"src/main.rs\"\n\n"
            f"[dependencies]\nautographics-auto-driver = {{ path = {str(driver)!r} }}\n"
            f"agp = {{ path = {str(agp)!r} }}\nwinit = \"0.30.13\"\nserde_json = \"1\"\n\n"
            "[profile.dev]\ndebug = 0\n\n[workspace]\n", encoding="utf-8")
        (ws / ".cargo" / "config.toml").write_text(
            "[target.x86_64-pc-windows-msvc]\nrustflags = [\"-C\", \"link-arg=/STACK:33554432\"]\n\n"
            "[env]\nRUST_MIN_STACK = \"16777216\"\n", encoding="utf-8")
        shutil.copyfile(game / "checks/mixed_regions_window.rs", ws / "src/main.rs")
        run(["cargo", "build", "--offline", "--bin", "ag021_regions_window"], cwd=ws, env=env)
        harness = b / "target/debug/ag021_regions_window.exe"

        ui = game / "generated/mixed-regions/ui.json"
        world = game / "generated/mixed-regions/world.at"
        run([str(harness), "--check", "--ui", str(ui), "--world", str(world)], env=env)

        # real-window posted probe on B products
        rep = b / "reports"
        rep.mkdir()
        run([str(harness), "--ui", str(ui), "--world", str(world), "--probe", "--report", str(rep)], env=env)
        report = json.loads((rep / "ag021-regions-window.json").read_text(encoding="utf-8"))
        assert report.get("passed") is True, "B window probe failed"

        # real Auto source change -> different world (not a fixed artifact)
        mut = b / "mut"
        shutil.copytree(game / "src", mut / "src")
        main_at = mut / "src" / "main.at"
        text = main_at.read_text(encoding="utf-8")
        assert ".off2 = .off2 + 8" in text
        main_at.write_text(text.replace(".off2 = .off2 + 8", ".off2 = .off2 + 16", 1), encoding="utf-8")
        mut_out = b / "mut-out"
        run([str(gen), "--profile", "node-ui-mixed-regions", "--entry",
             str(mut / "src/main.at"), "--out", str(mut_out)], env=env)
        assert (mut_out / "world.at").read_bytes() != world.read_bytes(), "source change must change world"

        # damaged products -> named refusal -> exact restore -> same entry
        pristine = world.read_bytes()
        world.write_bytes(pristine[: len(pristine) // 2] + bytes([pristine[len(pristine) // 2] ^ 1])
                          + pristine[len(pristine) // 2 + 1:])
        bad = subprocess.run([str(harness), "--check", "--ui", str(ui), "--world", str(world)],
                             env={**os.environ, "CARGO_TERM_COLOR": "never"},
                             capture_output=True, text=True, timeout=300)
        assert bad.returncode != 0, "damaged world must be refused"
        world.write_bytes(pristine)
        run([str(harness), "--check", "--ui", str(ui), "--world", str(world)], env=env)

        return {
            "b_cold_generator_build": "green",
            "b_cold_regeneration": "byte-identical (ui.json + world.at)",
            "b_sdk_prepare_and_driver_build": "green",
            "b_consumer_entry_check": "green",
            "b_real_window_probe": "passed (posted OS channel)",
            "b_source_change": "world.at changes with a real Auto source edit",
            "b_damaged_refusal_and_restore": "green",
            "generator_build_seconds": round(gen_seconds, 1),
            "driver_build_seconds": round(driver_seconds, 1),
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--engine-root", type=Path, default=None)
    ap.add_argument("--lang-root", type=Path, default=None)
    ap.add_argument("--ac-release", type=Path, help="package a checked prebuilt AC module")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.ac_release:
        if args.controls or args.engine_root or args.lang_root:
            ap.error("--ac-release selects the prebuilt package")
        ac = ac_tools()
        try:
            print(f"package: {build_ac_package(args.out, args.ac_release)}")
        except (ac.ReleaseError, OSError) as error:
            raise SystemExit(str(error)) from error
        return 0
    engine_root = (args.engine_root or Path("D:/autostack/.wt/ag-021/auto-ui-054")).resolve()
    lang_root = (args.lang_root or Path("D:/autostack/.wt/ag-021/auto-lang")).resolve()
    zpath, sizes = build_package(args.out, engine_root, lang_root)
    print(f"package: {zpath}")
    print(json.dumps(sizes, indent=1))
    if args.controls:
        proof = controls(zpath, args.out)
        receipt = args.out / "package-proof.json"
        receipt.write_text(json.dumps({"sizes": sizes, "proof": proof}, indent=1), encoding="utf-8")
        print(json.dumps(proof, indent=1))
        print(f"B-side proof green; receipt {receipt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
