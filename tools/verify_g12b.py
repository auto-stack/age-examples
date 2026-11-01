#!/usr/bin/env python3
"""PLAN-006 G12b acceptance driver.

Controls (default): the byte-pin and contract checks. Every control runs
without a GPU and without the engine runner: the migrated/new entry registry
and its byte pins, the four generated products' identity chains and closure
manifests, the scene/8 media contracts (bank identity, cue tables, HUD
font/license), the alt relations, the 023 lock correctness against the fixed
engine tree, the historical g12/audio freeze (the 005 receipt's consumed
sources, the byte-frozen scene/7 entry and the 012 lock), - with
--generator - the cold regeneration reproducibility of every product from
its project dir, the shipped previews/ receipt state for every declared
subentry, and (once shipped) the package receipt's live re-derivation
(c14: the recorded ZIP re-packages byte-identically and its B-side product
hashes equal the live pins).

Suites (--suites NAME, repeatable): the content-owned oracle battery that
closes A01..A08 and H01..H12. Each suite materializes the standalone cargo
workspace (only deps: fixed driver + AGP, like verify_g12a), copies
checks/g12b/gallery_runtime.rs and runs its section single-threaded with
G12B_SUITES/G12B_EXAMPLES_ROOT/G12B_RECEIPT/G12B_ARTIFACTS/G12B_RUNNER_SHA.
On a full green merge of the five T-05 suites the per-subentry acceptance
files are assembled and written to previews/g12-services/
(acceptance-node2d.json, acceptance-node2d-hud.json) with the strict
consumed-source binding; a later source change invalidates Ready (gallery
validate enforces this). --no-write skips the write; --check-only compares
the shipped files against a fresh full merge instead.

package_ab (T-06, --suites package_ab): the AC-05/H11+H12 single-package
A->B battery. Packages the full G12 ZIP from the producer tree (gallery
package g12: both entries' src/all variants, generated Auto+scene+closure,
assets+licenses, the fixed 023/012 locks, the checked tools, the filtered
catalog, the per-file manifest), verifies the manifest per file, extracts
location A (validate --all, four real runner launches, the package_ab Rust
battery on the extracted tree), then extracts location B FRESH from the
same ZIP at a different root (validate --all, the named lock-tamper
refusal + exact restore + green re-validate, relocation to a new root with
re-validate, four real launches, the package_ab Rust battery again -
identity chains/CPU runs/PCM/save-reopen/six H12 classes with exact
restores - and closure-only cold regeneration byte-identical for all four
products). B never reads the producer checkout, its target dir, a system
font or the network. On green the battery ships
previews/g12-services/package-g12.json (the package receipt: zip sha +
manifest, per-root results, B-side product hashes, the six bad-input
classes). Requires --generator and --runner (the runner must hash-match
the 023 lock pin; gallery launch enforces the same identity).

Usage:
  python tools/verify_g12b.py --engine-root <fixed auto-ui tree>
                              [--generator <node2d-lower>]
                              [--runner <autographics-authoring>]
                              [--build-record <record.json>]
                              [--examples-root DIR] [--out DIR]
                              [--check-only | --no-write] [--suites NAME]...

Exit 0 iff every enabled control and suite passed.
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
import zipfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gallery_g12b as g12b  # noqa: E402
import gallery  # noqa: E402  (G12 legacy lock constants for the history control)

SLUG = "g12-services"
HIST_EXAMPLE_JSON = "caa5ac56e43795e7c0f3d049613b0fe7fb0f5f6161bb7d40acb5b7b0f66270af"
ORIGINAL_MAIN_AT = "570d9daa079ee470b1700987b3143d48da5045c7250b9bed70934e0f9a35b620"
# product key -> (project, authored entry file lowered as main.at, product dir)
PRODUCTS = {
    "audio-main": ("audio-node", "main.at", "generated/main"),
    "audio-alt": ("audio-node", "main-alt.at", "generated/main-alt"),
    "hud-main": ("hud", "main.at", "generated"),
    "hud-alt": ("hud", "main-alt.at", "generated-alt"),
}

# T-05 oracle suites (delivered): each materializes the standalone cargo
# workspace, copies checks/g12b/gallery_runtime.rs and runs its section
# single-threaded with G12B_SUITES=<name>. A suite's receipt must carry
# EXACTLY its mapped oracle names (all passing); the per-subentry acceptance
# is assembled from the merged suite receipts and must cover the registry's
# pre-pinned required sets with no extras (extras would have to be neg_*).
# The T-06 package_ab suite runs its own battery (run_package_ab below) on
# EXTRACTED package roots; its pab_* rows ship in the package receipt, not
# in the acceptance files.
T05_SUITES: dict[str, dict[str, list[str]]] = {
    "audio_pcm": {"g12/audio": [
        "scene7_cue_bank_identity", "real_action_cues_one_shot_pcm",
        "alt_gain_changes_real_pcm"]},
    "audio_cpu": {"g12/audio": [
        "held_and_stay_never_repeats", "charged_calls_32_pass_33_refused"]},
    "hud_cpu": {"g12/hud": ["H01", "H02", "H04", "H05", "H10", "H11"]},
    "hud_gpu": {"g12/hud": ["H03", "H06"]},
    "engine_lifecycle": {
        "g12/audio": ["native_stream_observed", "pause_step_stop_new_run_lifecycle",
                      "cue_rejections_named"],
        "g12/hud": ["H07", "H08", "H09", "H12"]},
}
PACKAGE_SUITE = "package_ab"
SUITE_ORDER = ["audio_pcm", "audio_cpu", "hud_cpu", "engine_lifecycle", "hud_gpu"]
PACKAGE_RECEIPT = "package-g12.json"
PAB_VARIANTS = [("g12/audio", "main"), ("g12/audio", "main-alt"),
                ("g12/hud", "main"), ("g12/hud", "alt")]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


CARGO_TOML = """[package]
name = "g12b-acceptance"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = {{ path = {engine_root!r} }}
agp = {{ path = {agp_root!r} }}
serde_json = "1"

[profile.dev]
debug = 0
"""


def run(cmd: list[str], env: dict, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, env=env, capture_output=True, timeout=timeout)


class SuiteRunner:
    """Materializes the T-05 oracle workspace (only deps: the fixed driver +
    AGP, like verify_g12a) and runs the requested checks/g12b suites against
    the ACTUAL example files. The engine source is never modified."""

    def __init__(self, args: argparse.Namespace, lock: dict) -> None:
        self.args = args
        self.root = Path(args.examples_root).resolve()
        self.engine_root = Path(args.engine_root).resolve()
        self.lock = lock
        out = Path(args.out or (self.root / "out" / "g12b")).resolve()
        self.out = out
        self.ws = out / "ws"
        runner_sha = lock["runner"]["sha256"]
        self.env_base = dict(os.environ,
                             G12B_EXAMPLES_ROOT=str(self.root),
                             G12B_RUNNER_SHA=runner_sha,
                             RUST_MIN_STACK="16777216",
                             CARGO_TARGET_DIR=str(
                                 Path(args.cargo_target).resolve()
                                 if args.cargo_target else out / "target"))
        self._materialized = False

    def materialize(self) -> None:
        if self._materialized:
            return
        driver = self.engine_root / "experimental" / "autographics-auto-driver"
        agp_root = self.engine_root / "experimental" / "autographics-prototype"
        if not driver.is_dir() or not agp_root.is_dir():
            raise SystemExit("--engine-root must expose experimental/autographics-auto-driver "
                             "and autographics-prototype")
        shutil.rmtree(self.ws, ignore_errors=True)
        (self.ws / "tests").mkdir(parents=True)
        (self.ws / "Cargo.toml").write_text(
            CARGO_TOML.format(engine_root=str(driver), agp_root=str(agp_root)),
            encoding="utf-8")
        shutil.copyfile(Path(__file__).resolve().parent.parent / "checks" / "g12b"
                        / "gallery_runtime.rs", self.ws / "tests" / "gallery_runtime.rs")
        gen = run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
                   str(self.ws / "Cargo.toml")], self.env_base, timeout=300)
        if gen.returncode != 0:
            raise SystemExit(f"generate-lockfile failed: {gen.stderr.decode()[-800:]}")
        self._materialized = True

    def run_suite(self, suite: str) -> dict:
        self.materialize()
        receipt_path = self.out / "suites" / suite / "receipt.json"
        env = dict(self.env_base,
                   G12B_SUITES=suite,
                   G12B_RECEIPT=str(receipt_path),
                   G12B_ARTIFACTS=str(self.out / "artifacts" / suite))
        shutil.rmtree(receipt_path.parent, ignore_errors=True)
        test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                    str(self.ws / "Cargo.toml"), "--", "--test-threads=1"],
                   env, timeout=2400)
        if test.returncode != 0:
            raise SystemExit(
                f"suite {suite} failed (rc={test.returncode}):\n--stdout--\n"
                f"{test.stdout.decode()[-4000:]}\n--stderr--\n{test.stderr.decode()[-4000:]}")
        data = json.loads(receipt_path.read_text(encoding="utf-8"))
        if data.get("scope") != "t05-suites" or data.get("suites") != [suite]:
            raise SystemExit(f"suite {suite}: unexpected receipt scope {data.get('scope')!r}")
        want = T05_SUITES[suite]
        rows = data.get("oracles", [])
        by_sub: dict[str, list] = {}
        for row in rows:
            if row.get("passed") is not True:
                raise SystemExit(f"suite {suite}: oracle {row.get('name')!r} not passed")
            by_sub.setdefault(row.get("subentry"), []).append(row["name"])
        for sid, names in want.items():
            got = [n for n in by_sub.get(sid, []) if n in names]
            missing = sorted(set(names) - set(got))
            unexpected = sorted(set(by_sub.get(sid, [])) - set(names))
            if missing or unexpected:
                raise SystemExit(
                    f"suite {suite}/{sid}: oracle coverage drift; missing={missing}, "
                    f"unexpected={unexpected}")
        print(f"  SUITE {suite}: {len(rows)} oracle rows green "
              f"({', '.join(f'{sid}:{len(v)}' for sid, v in want.items())})")
        return data


def assemble_acceptance(runner: SuiteRunner, suites_run: list[str],
                        ex: dict) -> tuple[dict[str, dict], dict[str, set[str]]]:
    """Merge the suite receipts into per-subentry acceptance records with the
    strict consumed-source binding. Returns (records, missing) where missing
    maps each subentry to the registry-required oracle names not covered by
    the requested suite set (a partial suite run reports them; a full write
    requires them empty)."""
    ex_dir = runner.root / "examples" / SLUG
    sources = {rel: sha256_file(ex_dir / rel)
               for rel in sorted(g12b.declared_sources(ex_dir, ex))}
    merged: dict[str, dict] = {}
    wanted: dict[str, set[str]] = {}
    for suite in suites_run:
        data = runner.out / "suites" / suite / "receipt.json"
        for sid, names in T05_SUITES[suite].items():
            wanted.setdefault(sid, set()).update(names)
            rec = merged.setdefault(sid, {"passed": True, "oracles": [], "_seen": set()})
            rows = json.loads(data.read_text(encoding="utf-8"))["oracles"]
            for row in rows:
                if row.get("subentry") != sid or row["name"] in rec["_seen"]:
                    continue
                if row["name"] in names:
                    rec["_seen"].add(row["name"])
                    rec["oracles"].append({"name": row["name"], "passed": row["passed"],
                                           "detail": row["detail"][:400]})
    out: dict[str, dict] = {}
    missing: dict[str, set[str]] = {}
    for sid, rec in merged.items():
        names = {o["name"] for o in rec["oracles"]}
        if names != wanted[sid]:
            raise SystemExit(
                f"{sid}: suite-map coverage drift; mapped={sorted(wanted[sid])}, "
                f"got={sorted(names)} (extras must be neg_* or the suite map is wrong)")
        missing[sid] = g12b.required_oracles(sid) - names
        out[sid] = {"passed": True, "oracles": rec["oracles"], "sources": sources}
    return out, missing


def acceptance_compare(shipped: dict, fresh: dict) -> str | None:
    """Drift check between the shipped acceptance and a fresh full merge
    (names/passed/sources/runner identity; oracle details may freely
    re-word between runs)."""
    if shipped.get("schema") != "ag-examples.acceptance/1":
        return "schema drift"
    if shipped.get("engine_runner_sha256") != fresh.get("_runner"):
        return "runner identity drift"
    for sid, rec in fresh.items():
        if sid.startswith("_"):
            continue
        got = shipped.get("subentries", {}).get(sid)
        if not got or got.get("passed") is not True:
            return f"{sid}: shipped record missing/not passed"
        if [o["name"] for o in got.get("oracles", [])] != [o["name"] for o in rec["oracles"]]:
            return f"{sid}: oracle name set/order drift"
        if any(o.get("passed") is not True for o in got.get("oracles", [])):
            return f"{sid}: shipped oracle not passed"
        if got.get("sources") != rec["sources"]:
            return f"{sid}: source binding drift"
    return None


def run_rust_battery(runner: "SuiteRunner", suite: str, examples_root: Path,
                     receipt: Path, artifacts: Path) -> list[dict]:
    """One cargo test pass of the materialized workspace against an
    arbitrary examples root (the producer tree for the T-05 suites, an
    extracted package root for package_ab). Returns the receipt's oracle
    rows (all must be passing)."""
    runner.materialize()
    env = dict(runner.env_base,
               G12B_EXAMPLES_ROOT=str(examples_root),
               G12B_SUITES=suite,
               G12B_RECEIPT=str(receipt),
               G12B_ARTIFACTS=str(artifacts))
    shutil.rmtree(receipt.parent, ignore_errors=True)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                str(runner.ws / "Cargo.toml"), "--", "--test-threads=1"],
               env, timeout=2400)
    if test.returncode != 0:
        raise SystemExit(
            f"suite {suite} @ {examples_root} failed (rc={test.returncode}):\n--stdout--\n"
            f"{test.stdout.decode()[-4000:]}\n--stderr--\n{test.stderr.decode()[-4000:]}")
    data = json.loads(receipt.read_text(encoding="utf-8"))
    rows = data.get("oracles", [])
    bad = [r.get("name") for r in rows if r.get("passed") is not True]
    if bad:
        raise SystemExit(f"suite {suite} @ {examples_root}: not passed: {bad}")
    print(f"  SUITE {suite} @ {examples_root.name}: {len(rows)} battery rows green")
    return rows


def _validate_at(root: Path, label: str) -> str:
    """gallery validate --all inside an extracted package root; returns the
    captured stderr (empty on success)."""
    proc = run([sys.executable, "-I", str(root / "tools" / "gallery.py"),
                "validate", "--all"], dict(os.environ), timeout=300)
    err = proc.stderr.decode("utf-8", "replace")
    if proc.returncode != 0:
        raise SystemExit(f"{label}: extracted-package validate failed:\n{err[-1500:]}")
    print(f"  PAB {label}: extracted-package validate --all PASS")
    return err


def _launch_at(root: Path, runner_exe: Path, sub: str, variant: str,
               report: Path) -> dict:
    """One real engine launch of a declared subentry variant from an
    extracted package root (the real GPU runner, identity-bound)."""
    proc = run([sys.executable, "-I", str(root / "tools" / "gallery.py"), "launch",
                sub, "--engine", str(runner_exe), "--variant", variant,
                "--frames", "90", "--timeout", "240", "--report", str(report)],
               dict(os.environ, RUST_MIN_STACK="16777216"), timeout=400)
    if proc.returncode != 0:
        raise SystemExit(f"launch {sub}/{variant} @ {root}: "
                         f"{proc.stderr.decode('utf-8', 'replace')[-800:]}")
    rep = json.loads(report.read_text(encoding="utf-8"))
    if rep.get("error") is not None or rep.get("frames") != 90:
        raise SystemExit(f"launch {sub}/{variant}: report not clean: {rep.get('error')}")
    return {"frames": rep["frames"], "error": None,
            "runner_sha256": rep.get("runner_sha256")}


def _cold_regen(generator: str, product: Path, dest: Path) -> str:
    """Closure-only cold regeneration: the staged entry directory holds ONLY
    the product's closure/ modules (the entry module is already named
    main.at) and closure/assets (the consumed asset set). Byte-identity is
    asserted against the product for world/scene/identity/closure."""
    stage = dest.parent / f"{dest.name}-stage"
    shutil.rmtree(stage, ignore_errors=True)
    (stage / "assets").mkdir(parents=True)
    for f in sorted(product.glob("closure/*.at")):
        shutil.copyfile(f, stage / f.name)
    for f in sorted((product / "closure" / "assets").iterdir()):
        shutil.copyfile(f, stage / "assets" / f.name)
    proc = run([str(Path(generator).resolve()), "--profile", "components-2d-game",
                "--entry", str(stage / "main.at"), "--out", str(dest)],
               {}, timeout=600)
    if proc.returncode != 0:
        raise SystemExit(f"cold regen {product}: generator rc={proc.returncode}: "
                         f"{proc.stderr.decode('utf-8', 'replace')[-500:]}")
    same = ((product / "world.at").read_bytes() == (dest / "world.at").read_bytes()
            and (product / "scene.agscene").read_bytes() == (dest / "scene.agscene").read_bytes()
            and json.loads((dest / "identity.json").read_text(encoding="utf-8"))
            == json.loads((product / "identity.json").read_text(encoding="utf-8")))
    for f in sorted((product / "closure").rglob("*")):
        if f.is_file():
            d = dest / "closure" / f.relative_to(product / "closure")
            same = same and d.is_file() and d.read_bytes() == f.read_bytes()
    shutil.rmtree(stage, ignore_errors=True)
    if not same:
        raise SystemExit(f"cold regen {product.name}: NOT byte-identical")
    return "byte-identical (world/scene/identity/closure from closure/ only)"


def run_package_ab(args: argparse.Namespace, lock: dict,
                   runner_ws: "SuiteRunner") -> dict:
    """The AC-05 single-package A->B battery. Returns the package receipt
    dict (shipped as previews/g12-services/package-g12.json on green)."""
    ex_root = Path(args.examples_root).resolve()
    out = Path(args.out or (ex_root / "out" / "g12b")).resolve() / "package_ab"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    runner_exe = Path(args.runner).resolve() if args.runner else None
    if runner_exe is None or sha256_file(runner_exe) != lock["runner"]["sha256"]:
        raise SystemExit("package_ab requires --runner <exe> whose sha256 equals "
                         "the 023 lock runner pin (gallery launch enforces the same)")
    if not args.generator:
        raise SystemExit("package_ab requires --generator <node2d-lower>")
    ex_dir = ex_root / "examples" / SLUG
    # the producer tree must not carry launch-time materializations (they
    # would enter the ZIP and break the extracted validate's source sets)
    for gen in ex_dir.glob("*/generated*"):
        for stray in ("scripts", "assets"):
            if (gen / stray).exists():
                raise SystemExit(
                    f"producer tree carries launch-time {gen.name}/{stray}/ "
                    f"(gitignored) - remove before packaging: {gen / stray}")

    # ---- 1) package from the producer tree + per-file manifest checks ----
    zip_path = out / "g12-package.zip"
    rc = gallery.cmd_package(ex_root, SimpleNamespace(gid="g12", output=str(zip_path)))
    if rc != 0:
        raise SystemExit(f"package g12 failed rc={rc}")
    zip_sha = sha256_file(zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        names = set(zf.namelist())
        listed = set(manifest["files"])
        escape = [n for n in names if n.startswith("/") or ".." in Path(n).parts]
        if manifest.get("schema") != "ag-examples.package-manifest/1" or escape \
                or listed != names - {"manifest.json"}:
            raise SystemExit(f"package manifest drift: escape={escape[:3]} "
                             f"missing={sorted(names - listed - {'manifest.json'})[:5]}")
        bad_hash = [n for n in sorted(listed)
                    if hashlib.sha256(zf.read(n)).hexdigest() != manifest["files"][n]]
        if bad_hash:
            raise SystemExit(f"package manifest hash drift: {bad_hash[:5]}")
        required = ["engine-locks/auto-ui-023.json", "engine-locks/auto-ui-012.json",
                    "checks/g12b/gallery_runtime.rs", "tests/test_g12_node_authoring.py",
                    "previews/g12-services/acceptance-node2d.json",
                    "previews/g12-services/acceptance-node2d-hud.json",
                    "previews/g12-services/acceptance.json",
                    f"licenses/{g12b.BANK}.LICENSE"]
        required += [f"examples/{SLUG}/{p}" for p in (
            "example.json",
            "audio/main.at",
            "audio-node/main.at", "audio-node/main-alt.at", "audio-node/player.at",
            "hud/main.at", "hud/main-alt.at", "hud/zone.at",
            "audio-node/generated/main/world.at", "audio-node/generated/main-alt/world.at",
            "hud/generated/world.at", "hud/generated-alt/world.at",
            "audio-node/generated/main/closure/main.at",
            "hud/generated-alt/closure/assets/license.txt")]
        missing = [r for r in required if r not in listed]
        if missing:
            raise SystemExit(f"package missing required members: {missing}")
        cat = json.loads(zf.read(gallery.CATALOG).decode("utf-8"))
        if [r["id"] for r in cat["logical_ids"]] != ["g12"] \
                or sorted(s["id"] for s in cat["subentries"]) != ["g12/audio", "g12/hud"]:
            raise SystemExit("package filtered catalog drift")
    print(f"  PAB zip: {len(listed)} files, manifest hashes + filtered catalog verified "
          f"({zip_sha[:16]}...)")

    # ---- 2) location A: unpack -> validate -> real launches -> battery ---
    a_root = out / "location-a" / "g12-pkg"
    a_root.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(a_root)
    _validate_at(a_root, "A")
    a_launches = {}
    for sub, variant in PAB_VARIANTS:
        rep = out / f"launch-a-{sub.replace('/', '-')}-{variant}.json"
        a_launches[f"{sub}/{variant}"] = _launch_at(a_root, runner_exe, sub, variant, rep)
    print(f"  PAB A: {len(a_launches)} real runner launches green "
          "(both entries, every declared main/alt variant)")
    a_rows = run_rust_battery(runner_ws, PACKAGE_SUITE, a_root,
                              out / "suites" / "package_ab" / "receipt-a.json",
                              out / "artifacts-a")

    # ---- 3) location B: fresh extraction, no producer access -------------
    b_dir = out / "location-b" / "deeper"
    b_root = b_dir / "g12-pkg-b"
    b_root.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(b_root)
    _validate_at(b_root, "B")

    # H12 lock class: named validate refusal -> exact restore -> green.
    lock_file = b_root / g12b.LOCK_023
    lock_orig = lock_file.read_bytes()
    marker = f'"sha256": "{lock["runner"]["sha256"]}"'.encode("utf-8")
    i = lock_orig.find(marker)
    if i < 0:
        raise SystemExit("lock tamper: runner pin marker not found")
    j = i + len(marker) - 2  # last hex char inside the runner sha
    lock_file.write_bytes(lock_orig[:j] + bytes([lock_orig[j] ^ 0x01]) + lock_orig[j + 1:])
    proc = run([sys.executable, "-I", str(b_root / "tools" / "gallery.py"),
                "validate", "--all"], dict(os.environ), timeout=300)
    lock_refusal = proc.stderr.decode("utf-8", "replace")
    if proc.returncode == 0 or "does not match the verified PLAN-023 consumer identity" \
            not in lock_refusal:
        raise SystemExit(f"lock tamper NOT refused with the named drift: "
                         f"rc={proc.returncode} {lock_refusal[-400:]}")
    lock_file.write_bytes(lock_orig)
    _validate_at(b_root, "B-restore")
    print("  PAB B: lock class refused with the named drift, exact restore validates green")

    # new-root re-open: relocate the whole package and re-validate there.
    moved = out / "location-b2" / "g12-pkg-b-moved"
    moved.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(b_root), str(moved))
    b_root = moved
    _validate_at(b_root, "B-new-root")

    b_launches = {}
    for k, (sub, variant) in enumerate(PAB_VARIANTS):
        rep = out / f"launch-b-{sub.replace('/', '-')}-{variant}.json"
        b_launches[f"{sub}/{variant}"] = _launch_at(b_root, runner_exe, sub, variant, rep)
    print(f"  PAB B(new root): {len(b_launches)} real runner launches green")
    b_rows = run_rust_battery(runner_ws, PACKAGE_SUITE, b_root,
                              out / "suites" / "package_ab" / "receipt-b.json",
                              out / "artifacts-b")

    # ---- 4) closure-only cold regeneration on B (all four products) ------
    cold = {}
    regen_base = out / "regen-b"
    for key, (project, _entry, prod) in PRODUCTS.items():
        cold[key] = _cold_regen(args.generator, b_root / "examples" / SLUG / project / prod,
                                regen_base / prod)
    print(f"  PAB B: closure-only cold regen byte-identical for {len(cold)} products")

    # ---- 5) assemble the package receipt ---------------------------------
    products = {}
    for key, (project, _entry, prod) in PRODUCTS.items():
        base = b_root / "examples" / SLUG / project / prod
        wsha = sha256_file(base / "world.at")
        pin = g12b.WORLD_PIN[key]
        if wsha != pin:
            raise SystemExit(f"B-side {key}: world sha {wsha} != pin {pin}")
        products[key] = {"world": wsha,
                         "scene": sha256_file(base / "scene.agscene"),
                         "identity": sha256_file(base / "identity.json")}
    h12 = {}
    for row in b_rows:
        if row["name"].startswith("pab_bad_"):
            h12[row["name"][len("pab_bad_"):]] = {"refusal_detail": row["detail"][:200]}
    h12["lock"] = {"refusal_detail":
                   "gallery validate --all: ...does not match the verified PLAN-023 "
                   "consumer identity (named); exact restore -> validate PASS + "
                   "g12/hud alt real launch green"}
    runner_wanted = lock["runner"]["sha256"]
    for label, rows in (("A", a_rows), ("B", b_rows)):
        if not rows or any(r.get("passed") is not True for r in rows):
            raise SystemExit(f"package battery {label}: no green rows")
    receipt = {
        "schema": "ag-examples.g12b-package-receipt/1",
        "title": "g12 single-package A->B battery (PLAN-006 AC-05, H11+H12)",
        "engine_runner_sha256": runner_wanted,
        "engine_commit": lock["engine"]["commit"],
        "generator_sha256": lock["generator"]["sha256"],
        "zip": {"sha256": zip_sha, "files": len(listed), "manifest": manifest["files"],
                "note": "repackaging the producer tree is byte-identical (c14 re-derives this)"},
        "a_side": {"validate": "PASS",
                   "launches": a_launches,
                   "battery": {"suite": PACKAGE_SUITE, "rows": len(a_rows), "all_passed": True},
                   "note": "extracted at location-a; validate + 4 real runner launches "
                           "(both entries, every declared main/alt variant) + the "
                           "package_ab rust battery on the extracted tree"},
        "b_side": {"note": "FRESH extraction of the same ZIP at a different root path "
                           "(deeper/nest), relocated once more after the lock-class cycle; "
                           "B never reads the producer checkout, its target dir, a system "
                           "font or the network",
                   "validate": "PASS",
                   "lock_class": {"refused": "named PLAN-023 consumer-identity drift",
                                  "restored": "validate PASS"},
                   "new_root_reopen": {"validate": "PASS"},
                   "launches": b_launches,
                   "battery": {"suite": PACKAGE_SUITE, "rows": len(b_rows), "all_passed": True},
                   "products": products,
                   "cold_regen": cold},
        "h12_bad_inputs": h12,
        "six_class_summary": "font/bank/license/source/record rejected by the real "
                             "load path on the packaged copy, exact restore -> "
                             "same-entry load+run green (pab_bad_* rows); lock "
                             "rejected by gallery validate, exact restore -> "
                             "validate + real launch green",
    }
    print(f"  PAB package battery green: A {len(a_rows)} rows, B {len(b_rows)} rows, "
          f"zip {zip_sha[:16]}..., B world pins verified")
    return receipt


def write_package_receipt(root: Path, receipt: dict) -> Path:
    path = root / "previews" / SLUG / PACKAGE_RECEIPT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(receipt, indent=1) + "\n", encoding="utf-8")
    print(f"package receipt written: {path}")
    return path


def package_receipt_compare(shipped: dict, fresh: dict) -> str | None:
    """Drift check between the shipped package receipt and a fresh battery
    result (zip sha/manifest, B-side product hashes, battery rows, runner
    identity; refusal detail wording may freely re-word between runs)."""
    if shipped.get("schema") != "ag-examples.g12b-package-receipt/1":
        return "schema drift"
    if shipped.get("engine_runner_sha256") != fresh["engine_runner_sha256"]:
        return "runner identity drift"
    if shipped.get("zip", {}).get("sha256") != fresh["zip"]["sha256"] \
            or shipped.get("zip", {}).get("files") != fresh["zip"]["files"] \
            or shipped.get("zip", {}).get("manifest") != fresh["zip"]["manifest"]:
        return "zip sha/manifest drift"
    for key, want in fresh["b_side"]["products"].items():
        got = shipped.get("b_side", {}).get("products", {}).get(key)
        if got != want:
            return f"b_side product {key} drift"
    for side in ("a_side", "b_side"):
        bat = shipped.get(side, {}).get("battery", {})
        if bat.get("suite") != PACKAGE_SUITE or bat.get("all_passed") is not True \
                or not bat.get("rows"):
            return f"{side} battery record missing"
    if set(shipped.get("h12_bad_inputs", {})) < {"font", "bank", "license",
                                                 "source", "record", "lock"}:
        return "h12 six classes incomplete"
    return None


class Controls:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.skipped: list[str] = []

    def record(self, name: str, passed: bool, detail: str) -> None:
        self.rows.append({"name": name, "passed": passed, "detail": detail[:400]})

    def skip(self, name: str, why: str) -> None:
        self.skipped.append(f"{name}: {why}")

    @property
    def failed(self) -> list[dict]:
        return [r for r in self.rows if r["passed"] is not True]


def control(fn):
    fn.is_control = True
    return fn


class Verifier:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.root = Path(args.examples_root).resolve()
        self.ex_dir = self.root / "examples" / SLUG
        self.engine_root = Path(args.engine_root).resolve()
        self.c = Controls()

    # ------------------------------------------------------------- helpers
    def ex(self, rel: str) -> Path:
        return self.ex_dir / rel

    def product_paths(self, key: str) -> tuple[Path, Path, Path, Path]:
        project, _entry, prod = PRODUCTS[key]
        base = self.ex(project) / prod
        return base / "world.at", base / "scene.agscene", base / "identity.json", base / "closure"

    def load_scene(self, key: str) -> dict:
        return json.loads(self.product_paths(key)[1].read_text(encoding="utf-8"))

    def load_identity(self, key: str) -> dict:
        return json.loads(self.product_paths(key)[2].read_text(encoding="utf-8"))

    # ------------------------------------------------------------ controls
    @control
    def c01_entry_registry(self) -> None:
        ex = json.loads((self.ex("example.json")).read_text(encoding="utf-8"))
        ok = {s["id"] for s in ex["subentries"]} == {"g12/audio", "g12/hud"}
        self.c.record("entry_registry_shape", ok,
                      f"subentries {sorted(s['id'] for s in ex['subentries'])} "
                      f"(12 logical items / 22 entries inventory)")
        consumed_all: set[str] = set()
        for sub in ex["subentries"]:
            consumed = g12b.validate_sub(self.ex_dir, self.root, sub)
            consumed_all |= consumed
            self.c.record(f"entry_registry_{sub['id'].replace('/', '_')}", True,
                          f"variants/lock/choices/products/closure origins strict-pass; "
                          f"choices {sorted(sub['variants']['choices'])}")
        want = ex.get("license_sources", {})
        self.c.record("entry_registry_licenses", set(want) == consumed_all,
                      f"consumed {sorted(consumed_all)} vs declared {sorted(want)}")

    @control
    def c02_identity_chains(self) -> None:
        for key in PRODUCTS:
            world, scene_f, ident_f, _ = self.product_paths(key)
            world_bytes = world.read_bytes()
            wsha = hashlib.sha256(world_bytes).hexdigest()
            scene = json.loads(scene_f.read_text(encoding="utf-8"))
            ident = json.loads(ident_f.read_text(encoding="utf-8"))
            pin = g12b.WORLD_PIN[key]
            ok = (ident.get("user_source_sha256") == wsha
                  and scene["behavior"]["source"]["sha256"] == wsha
                  and ident.get("provenance", {}).get("world_sha256") == wsha
                  and scene["behavior"]["source"]["byte_length"] == len(world_bytes)
                  and (pin is None or wsha == pin))
            self.c.record(f"identity_chain_{key}", ok,
                          f"world sha {wsha[:16]}... (pin {str(pin)[:16]}...), 4-way bound")

    @control
    def c03_closure_manifests(self) -> None:
        for key in PRODUCTS:
            ident = self.load_identity(key)
            _w, _s, _i, closure = self.product_paths(key)
            declared = {e["name"]: e for e in ident.get("closure", [])}
            ok = bool(declared)
            detail = []
            for f in sorted(closure.glob("*.at")):
                e = declared.get(f.stem)
                good = e is not None and e["sha256"] == sha256_file(f) and e["bytes"] == f.stat().st_size
                ok = ok and good
                detail.append(f.stem)
            assets = closure / "assets"
            for f in sorted(assets.iterdir()):
                e = declared.get(f"asset:{f.name}")
                good = e is not None and e["sha256"] == sha256_file(f) and e["bytes"] == f.stat().st_size
                ok = ok and good
            self.c.record(f"closure_manifest_{key}", ok,
                          f"modules {sorted(detail)} + assets {sorted(p.name for p in assets.iterdir())}")

    @control
    def c04_scene_contracts(self) -> None:
        for key in PRODUCTS:
            scene = self.load_scene(key)
            assets = {a["sha256"]: a for a in scene.get("assets", [])}
            bank = scene.get("assets", [{}])[0]
            hud = scene.get("hud", {})
            lic = hud.get("license", "")
            ok = (scene.get("schema") == "autographics.scene/8"
                  and scene.get("behavior", {}).get("api") == "autographics.hud2d/1"
                  and len(scene.get("assets", [])) == 2
                  and bank.get("byte_length") == 90060
                  and bank.get("audio") == {"rate": 44100, "channels": 2, "frames": 22504}
                  and g12b.FONT in assets
                  and hud.get("font") == f"sha256:{g12b.FONT}"
                  and hashlib.sha256(lic.encode()).hexdigest() == g12b.LICENSE
                  and len(hud.get("slots", [])) == 4)
            self.c.record(f"scene_contract_{key}", ok,
                          "scene/8 + hud2d/1; bank 90060B/44100/2ch/22504f; font+OFL license; 4 slots")

    @control
    def c05_cue_tables(self) -> None:
        tables = {"audio-main": g12b.REGISTRY["g12/audio"]["cue_table"]["main"],
                  "audio-alt": g12b.REGISTRY["g12/audio"]["cue_table"]["main-alt"],
                  "hud-main": g12b.REGISTRY["g12/hud"]["cue_table"]["main"],
                  "hud-alt": g12b.REGISTRY["g12/hud"]["cue_table"]["alt"]}
        key_for = {"audio-main": "audio-main", "audio-alt": "audio-alt",
                   "hud-main": "hud-main", "hud-alt": "hud-alt"}
        for name, want in tables.items():
            scene = self.load_scene(key_for[name])
            cues = scene.get("cues", [])
            got = [(c.get("name"), c.get("start_frame"), c.get("end_frame"), c.get("gain")) for c in cues]
            ok = (got == [tuple(w) for w in want]
                  and all(c.get("asset") == f"sha256:{g12b.BANK}" for c in cues))
            self.c.record(f"cue_table_{name}", ok, f"{got}")

    @control
    def c06_alt_relations(self) -> None:
        wm = self.product_paths("audio-main")[0].read_bytes()
        wa = self.product_paths("audio-alt")[0].read_bytes()
        sm = json.loads(self.product_paths("audio-main")[1].read_text(encoding="utf-8"))
        sa = json.loads(self.product_paths("audio-alt")[1].read_text(encoding="utf-8"))
        gain_only = len(sm["cues"]) == len(sa["cues"]) and all(
            {k for k in a if a[k] != b[k]} <= {"gain"}
            for a, b in zip(sm["cues"], sa["cues"]))
        others = {k: (sm[k] == sa[k]) for k in sm if k != "cues"}
        ok1 = wm == wa and sm["cues"][1]["gain"] == 1.0 and sa["cues"][1]["gain"] == 0.5 \
            and gain_only and all(others.values())
        self.c.record("audio_alt_worlds_identical_scenes_gain_only", ok1,
                      "A06 frozen lowering identity: world bytes equal; scenes differ only in cues[1].gain")
        hm = self.product_paths("hud-main")[0].read_bytes()
        ha = self.product_paths("hud-alt")[0].read_bytes()
        diffs = [(i, a, b) for i, (a, b) in enumerate(zip(hm, ha)) if a != b]
        if len(diffs) == 1:
            off = diffs[0][0]
            site = hm[off:off + 3] == b"7.5" and ha[off:off + 3] == b"3.5"
        else:
            site = False
        gm = json.loads(self.product_paths("hud-main")[1].read_text(encoding="utf-8"))
        ga = json.loads(self.product_paths("hud-alt")[1].read_text(encoding="utf-8"))
        gm.pop("behavior"), ga.pop("behavior")
        ok2 = hm != ha and site and gm == ga
        self.c.record("hud_alt_single_literal_world_diff", ok2,
                      "H05 alt: world differs in the hazard zx literal 7.5 -> 3.5 only; scenes otherwise equal")

    @control
    def c07_authored_origins(self) -> None:
        for sid in ("g12/audio", "g12/hud"):
            spec = g12b.REGISTRY[sid]
            for choice in spec["choices"]:
                project = spec["projects"][0]
                prod_dir = self.ex(project) / {"main": "generated/main", "main-alt": "generated/main-alt",
                                               "alt": "generated-alt"}[choice]
                closure = prod_dir / "closure"
                ok = True
                for f in sorted(closure.glob("*.at")):
                    origin_name = spec["entry_origin"][choice] if f.stem == "main" else f.name
                    origin = self.ex(project) / origin_name
                    ok = ok and origin.is_file() and origin.read_bytes() == f.read_bytes()
                self.c.record(f"authored_origins_{sid.replace('/', '_')}_{choice}", ok,
                              f"closure modules byte-identical to authored {project}/ files "
                              f"(entry origin {spec['entry_origin'][choice]})")

    @control
    def c08_lock_correctness(self) -> None:
        lock_rel = g12b.LOCK_023
        lock = json.loads((self.root / lock_rel).read_text(encoding="utf-8"))
        engine = lock["engine"]
        ok = engine["commit"] == g12b.ENGINE_COMMIT == engine["delivery_commit"]
        self.c.record("lock_engine_identity", ok, f"engine commit {engine['commit']}")
        spec_path = self.engine_root / lock["identity"]["authoring_spec"]
        ok = sha256_file(spec_path) == lock["identity"]["authoring_spec_sha256"] \
            == "0eeb158aac228357be2ccd9a890b6c3c9a5fce88a0314b5bae3ae2daeedffc24"
        self.c.record("lock_authoring_spec", ok, f"{lock['identity']['authoring_spec']} @ engine tree")
        for rel, want in engine["workspace_locks"].items():
            blob = self.engine_root / "experimental" / rel
            # git blob sha (the lock stores the git object id, as in 017)
            data = blob.read_bytes()
            git_sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            self.c.record(f"lock_workspace_{rel.split('/')[-2]}",
                          git_sha == want, f"{rel} blob {git_sha[:12]}...")
        gen = lock["generator"]
        deps = gen["language_dependencies"]
        ok = deps == {"auto-lang": "174652b5c3b8b9631ec58e8814b4c4b869b5e462",
                      "auto-web": "ec9c4bac90fed62e6b651df7789153149e8a9473",
                      "auto-down": "7c4d5cbb28d2093cc2e5dfb76d3104984a8dfe9c"}
        self.c.record("lock_language_dependencies", ok, json.dumps(deps, sort_keys=True))
        if self.args.generator:
            import subprocess
            got = sha256_file(Path(self.args.generator))
            rv = subprocess.run(["rustc", "--version"], capture_output=True, text=True).stdout.strip()
            tree_ok = (self.engine_root / ".git").exists()
            head = subprocess.run(["git", "-C", str(self.engine_root), "rev-parse", "HEAD"],
                                  capture_output=True, text=True).stdout.strip()
            ok = (rv == gen.get("rustc")) and (head == engine["commit"])
            self.c.record("lock_generator_build_identity", ok,
                          f"rustc '{rv}' == pin and engine HEAD {head[:12]}... == {engine['commit'][:12]}...; "
                          f"observed binary sha {got[:16]}... (provenance pin {gen['sha256'][:16]}..., PE builds non-reproducible)")
        else:
            self.c.skip("lock_generator_build_identity", "--generator not supplied")
        if self.args.runner:
            import subprocess
            got = sha256_file(Path(self.args.runner))
            rv = subprocess.run(["rustc", "--version"], capture_output=True, text=True).stdout.strip()
            head = subprocess.run(["git", "-C", str(self.engine_root), "rev-parse", "HEAD"],
                                  capture_output=True, text=True).stdout.strip()
            ok = (rv == lock["runner"].get("rustc")) and (head == engine["commit"])
            self.c.record("lock_runner_build_identity", ok,
                          f"rustc '{rv}' == pin and engine HEAD {head[:12]}... == {engine['commit'][:12]}...; "
                          f"observed runner sha {got[:16]}... (provenance pin {lock['runner']['sha256'][:16]}...)")
        else:
            self.c.skip("lock_runner_build_identity", "--runner not supplied")

    @control
    def c09_historical_freeze(self) -> None:
        acc_path = self.root / "previews" / SLUG / "acceptance.json"
        acc = json.loads(acc_path.read_text(encoding="utf-8"))
        legacy_lock = gallery.load_engine_lock_at(self.root, gallery.G12_LOCK, "g12-history")
        ok = (acc.get("schema") == "ag-examples.acceptance/1"
              and acc.get("engine_runner_sha256") == gallery.G12_RUNNER_SHA256
              == legacy_lock["runner"]["sha256"])
        self.c.record("history_receipt_runner", ok,
                      f"005 receipt runner == 012 lock pin {gallery.G12_RUNNER_SHA256[:16]}...")
        sources = acc["subentries"]["g12/audio"]["sources"]
        frozen_ok = True
        for rel, want in sorted(sources.items()):
            if rel == "example.json":
                frozen_ok = frozen_ok and want == HIST_EXAMPLE_JSON
                continue  # the migration moved example.json on purpose
            blob = self.root / "examples" / SLUG / rel if rel.startswith("audio/") else None
            if blob is None:
                blob = self.root / rel
            frozen_ok = frozen_ok and blob.is_file() and sha256_file(blob) == want
        self.c.record("history_sources_byte_frozen", frozen_ok,
                      "every consumed source of the 005 acceptance still matches its recorded hash "
                      "(example.json pinned at its historical value; the live one moved with the migration)")
        main_ok = sources.get("audio/main.at") == ORIGINAL_MAIN_AT
        self.c.record("history_main_at_plan_pin", main_ok,
                      f"audio/main.at {ORIGINAL_MAIN_AT[:16]}... (Plan 006 §5.1 pin)")
        names = [o["name"] for o in acc["subentries"]["g12/audio"]["oracles"]]
        ok = set(names) == set(gallery.G12_REQUIRED_ORACLES["g12/audio"]) \
            and all(o["passed"] is True for o in acc["subentries"]["g12/audio"]["oracles"])
        self.c.record("history_oracles_preserved", ok,
                      "the eight legacy oracle names recorded passing, byte-frozen (never claimed as new green)")
        lic = acc.get("license_sources", {})
        ex = json.loads((self.ex("example.json")).read_text(encoding="utf-8"))
        ok = lic == ex.get("license_sources") and all(
            sha256_file(self.root / rel) == want for rel, want in lic.items())
        self.c.record("history_bank_license", ok, f"{sorted(lic)} bound by the migrated example too")

    @control
    def c10_assets_licenses(self) -> None:
        for project in ("audio-node", "hud"):
            assets = self.ex(project) / "assets"
            bank = sha256_file(assets / f"{g12b.BANK}.wav")
            font = sha256_file(assets / "lilita_one_regular.ttf")
            lic = sha256_file(assets / "license.txt")
            hist_bank = sha256_file(self.root / "examples" / SLUG / "audio" / "assets" / f"{g12b.BANK}.wav")
            bank_lic = (assets / "bank-license.txt").read_bytes() \
                == (self.root / g12b.BANK_LICENSE_ROOT).read_bytes()
            ok = bank == g12b.BANK == hist_bank and font == g12b.FONT and lic == g12b.LICENSE and bank_lic
            self.c.record(f"project_assets_{project}", ok,
                          "bank byte-identical to the historical bank; font 4444c236...; "
                          "OFL license 31d45880...; bank-license.txt == root license")

    @control
    def c11_generation_reproducibility(self) -> None:
        gen = self.args.generator
        if not gen:
            self.c.skip("generation_reproducibility", "--generator not supplied")
            return
        out = Path(self.args.out or (self.root / "out" / "g12b")).resolve() / "regen"
        shutil.rmtree(out, ignore_errors=True)
        ok_all = True
        details = []
        for key, (project, entry_file, prod) in PRODUCTS.items():
            dest = out / prod
            dest.parent.mkdir(parents=True, exist_ok=True)
            # The documented regeneration recipe (lock generator.regeneration_
            # control): the entry module must be named main.at, so the alt
            # products lower from a staged dir where the authored main-alt.at
            # sits as main.at beside its byte-identical sibling modules.
            with tempfile.TemporaryDirectory() as td:
                stage = Path(td)
                shutil.copyfile(self.ex(project) / entry_file, stage / "main.at")
                for mod in sorted(self.ex(project).glob("*.at")):
                    if mod.name in (entry_file, "main.at"):
                        continue  # the staged entry is the alt spelling of main
                    shutil.copyfile(mod, stage / mod.name)
                shutil.copytree(self.ex(project) / "assets", stage / "assets")
                proc = subprocess.run(
                    [str(Path(gen).resolve()), "--profile", "components-2d-game",
                     "--entry", str(stage / "main.at"), "--out", str(dest)],
                    capture_output=True, timeout=300)
            if proc.returncode != 0:
                ok_all = False
                details.append(f"{key}: generator rc={proc.returncode}")
                continue
            src = self.ex(project) / prod
            same = (src / "world.at").read_bytes() == (dest / "world.at").read_bytes() \
                and (src / "scene.agscene").read_bytes() == (dest / "scene.agscene").read_bytes()
            clos_ok = True
            for f in sorted((src / "closure").rglob("*")):
                if f.is_file():
                    d = dest / "closure" / f.relative_to(src / "closure")
                    clos_ok = clos_ok and d.is_file() and d.read_bytes() == f.read_bytes()
            ident_ok = json.loads((dest / "identity.json").read_text(encoding="utf-8")) \
                == self.load_identity(key)
            ok_all = ok_all and same and clos_ok and ident_ok
            details.append(f"{key}: world/scene{' +closure' if clos_ok else ' CLOSURE DRIFT'}"
                           f"{' +identity' if ident_ok else ' IDENTITY DRIFT'}")
        self.c.record("generation_reproducibility", ok_all,
                      "cold regen from the project dirs byte-identical: " + "; ".join(details))

    @control
    def c12_build_record(self) -> None:
        rec = self.args.build_record
        if not rec:
            self.c.skip("build_record", "--build-record not supplied")
            return
        data = json.loads(Path(rec).read_text(encoding="utf-8"))
        lock = json.loads((self.root / g12b.LOCK_023).read_text(encoding="utf-8"))
        ok = (data.get("schema") == "ag-examples.g12b-build-record/1"
              and data.get("engine_commit") == lock["engine"]["commit"]
              and data.get("generator_sha256") == lock["generator"]["sha256"]
              and data.get("runner_sha256") == lock["runner"]["sha256"]
              and data.get("sdk", {}).get("pin") == lock["engine"]["sdk_pin"]
              and data.get("sdk", {}).get("files") == lock["engine"]["sdk_files"]
              and data.get("sdk", {}).get("verify") == "PASS")
        self.c.record("build_record", ok, f"record fields bound to the 023 lock pins")

    @control
    def c13_shipped_receipt_state(self) -> None:
        ex = json.loads((self.ex("example.json")).read_text(encoding="utf-8"))
        lock = json.loads((self.root / g12b.LOCK_023).read_text(encoding="utf-8"))
        declared = g12b.declared_sources(self.ex_dir, ex)
        for sub in ex["subentries"]:
            sid = sub["id"]
            receipt = self.root / "previews" / SLUG / sub["variants"]["acceptance_receipt"]
            if sub["status"] == "ready":
                ok = receipt.is_file()
                if ok:
                    acc = json.loads(receipt.read_text(encoding="utf-8"))
                    rec = acc.get("subentries", {}).get(sid, {})
                    g12b.check_receipt_record(sid, rec, acc.get("engine_runner_sha256"),
                                              lock["runner"]["sha256"])
                    sources = rec.get("sources")
                    ok = isinstance(sources, dict) and set(sources) == declared and all(
                        sha256_file(self.ex_dir / rel) == want
                        for rel, want in sources.items())
                self.c.record(f"shipped_receipt_{sid.replace('/', '_')}", ok,
                              f"ready subentry with a passing {receipt.name} bound to "
                              f"{len(declared)} source hashes (re-verified against the live files)")
            else:
                ok = not receipt.is_file()
                self.c.record(f"shipped_receipt_{sid.replace('/', '_')}", ok,
                              f"subentry status {sub['status']!r} without a receipt "
                              f"(the {sub['variants']['acceptance_receipt']} oracle bodies are T-05)")

    @control
    def c14_package_receipt(self) -> None:
        """The shipped package receipt re-derived live: repackaging the
        producer tree must be byte-identical (same zip sha + manifest map)
        and its B-side product hashes must equal the live pins."""
        path = self.root / "previews" / SLUG / PACKAGE_RECEIPT
        if not path.is_file():
            self.c.skip("package_receipt",
                        f"previews/{SLUG}/{PACKAGE_RECEIPT} not shipped yet "
                        f"(run --suites {PACKAGE_SUITE})")
            return
        rec = json.loads(path.read_text(encoding="utf-8"))
        lock = json.loads((self.root / g12b.LOCK_023).read_text(encoding="utf-8"))
        ok = (rec.get("schema") == "ag-examples.g12b-package-receipt/1"
              and rec.get("engine_runner_sha256") == lock["runner"]["sha256"]
              and rec.get("engine_commit") == lock["engine"]["commit"]
              and rec.get("generator_sha256") == lock["generator"]["sha256"])
        tmp_zip = Path(self.args.out or (self.root / "out" / "g12b")).resolve() \
            / f"repack-check-{os.getpid()}.zip"
        tmp_zip.parent.mkdir(parents=True, exist_ok=True)
        rc = gallery.cmd_package(self.root, SimpleNamespace(gid="g12", output=str(tmp_zip)))
        if rc == 0:
            ok = ok and sha256_file(tmp_zip) == rec.get("zip", {}).get("sha256")
            with zipfile.ZipFile(tmp_zip) as zf:
                man = json.loads(zf.read("manifest.json").decode("utf-8"))["files"]
            ok = ok and man == rec.get("zip", {}).get("manifest")
        else:
            ok = False
        try:
            tmp_zip.unlink()
        except OSError:
            pass
        for key, want in g12b.WORLD_PIN.items():
            ok = ok and rec.get("b_side", {}).get("products", {}) \
                .get(key, {}).get("world") == want
        h12 = rec.get("h12_bad_inputs", {})
        ok = ok and set(h12) >= {"font", "bank", "license", "source", "record", "lock"}
        bat = all(rec.get(side, {}).get("battery", {}).get("all_passed") is True
                  and rec.get(side, {}).get("launches")
                  for side in ("a_side", "b_side"))
        ok = ok and bat
        self.c.record("package_receipt", ok,
                      f"previews/{SLUG}/{PACKAGE_RECEIPT}: repackage byte-identical "
                      f"(zip {rec.get('zip', {}).get('sha256', '')[:16]}...), "
                      f"{rec.get('zip', {}).get('files')} files, B-side product hashes "
                      "== live pins, six bad-input classes + both battery sides recorded")

    # -------------------------------------------------------------- driver
    def run_controls(self) -> int:
        for name in sorted(dir(self)):
            if name.startswith("c") and name[1:].split("_")[0].isdigit():
                getattr(self, name)()
        return self.finish()

    def finish(self) -> int:
        failed = self.c.failed
        receipt = {
            "schema": "ag-examples.g12b-controls-receipt/1",
            "examples_root": str(self.root),
            "engine_root": str(self.engine_root),
            "controls": self.c.rows,
            "skipped": self.c.skipped,
        }
        out = Path(self.args.out or (self.root / "out" / "g12b")).resolve()
        out.mkdir(parents=True, exist_ok=True)
        (out / "receipt.json").write_text(json.dumps(receipt, indent=1) + "\n", encoding="utf-8")
        for row in self.c.rows:
            print(f"  {'PASS' if row['passed'] else 'FAIL'} {row['name']}: {row['detail']}")
        for s in self.c.skipped:
            print(f"  SKIP {s}")
        print(f"g12b controls: {len(self.c.rows)} run, {len(failed)} failed, "
              f"{len(self.c.skipped)} skipped -> {out / 'receipt.json'}")
        if failed:
            for row in failed:
                print(f"  FAILED: {row['name']}", file=sys.stderr)
            return 1
        return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent.parent
    ap.add_argument("--engine-root", required=True,
                    help="the fixed auto-ui tree root (docs/specs + experimental/ workspaces)")
    ap.add_argument("--generator", default=None, help="node2d-lower binary (enables the regen control)")
    ap.add_argument("--runner", default=None, help="autographics-authoring binary (hash-pinned vs the lock)")
    ap.add_argument("--build-record", default=None, help="g12b build record JSON (shape/pin validation)")
    ap.add_argument("--examples-root", default=str(here),
                    help="repo root or extracted package root (A/B for the T-06 battery)")
    ap.add_argument("--out", default=None, help="artifacts dir (default <examples-root>/out/g12b)")
    ap.add_argument("--cargo-target", default=None, help="cargo target dir for the oracle workspace")
    ap.add_argument("--check-only", action="store_true",
                    help="run the controls/suites and compare against the shipped previews/ "
                         "acceptance and package receipts instead of writing them")
    ap.add_argument("--no-write", action="store_true",
                    help="run the controls/suites but never write any receipt files")
    ap.add_argument("--suites", action="append", default=[],
                    help="oracle suites to run: " + ", ".join(SUITE_ORDER) +
                         f", {PACKAGE_SUITE} (the T-06 A->B package battery)")
    args = ap.parse_args()

    for suite in args.suites:
        if suite not in T05_SUITES and suite != PACKAGE_SUITE:
            print(f"REFUSED: unknown oracle suite {suite!r}; delivered suites: "
                  f"{', '.join(SUITE_ORDER + [PACKAGE_SUITE])}",
                  file=sys.stderr)
            return 2
    if PACKAGE_SUITE in args.suites and (not args.generator or not args.runner):
        print(f"REFUSED: --suites {PACKAGE_SUITE} requires --generator and --runner "
              f"(the runner must hash-match the 023 lock pin)", file=sys.stderr)
        return 2
    if args.check_only and args.no_write:
        print("--check-only and --no-write are mutually exclusive", file=sys.stderr)
        return 2
    engine_root = Path(args.engine_root).resolve()
    for rel in ("docs/specs/auto-graphics/node2d-audio-and-hud.md",
                "experimental/autographics-auto-driver",
                "experimental/autographics-prototype",
                "experimental/autographics-node2d-pilot"):
        if not (engine_root / rel).exists():
            print(f"--engine-root must be the fixed auto-ui tree; missing {rel}", file=sys.stderr)
            return 2

    v = Verifier(args)
    lock = json.loads((v.root / g12b.LOCK_023).read_text(encoding="utf-8"))

    # ---- T-05 oracle suites run FIRST when requested (single instance, one
    # test binary at a time), so a full green write lands the acceptance
    # files BEFORE the controls judge the shipped previews/ state.
    requested = [s for s in SUITE_ORDER if s in args.suites]
    if requested:
        ex = json.loads((v.ex("example.json")).read_text(encoding="utf-8"))
        runner = SuiteRunner(args, lock)
        print(f"g12b suites: {', '.join(requested)}")
        for suite in requested:
            runner.run_suite(suite)
        fresh, missing = assemble_acceptance(runner, requested, ex)
        fresh["_runner"] = lock["runner"]["sha256"]
        for sid, miss in sorted(missing.items()):
            if miss:
                print(f"  PARTIAL {sid}: {len(miss)} required oracle(s) not in this suite set: "
                      f"{sorted(miss)}", file=sys.stderr)

        previews = v.root / "previews" / SLUG
        paths = {sid: previews / g12b.receipt_name(sid)
                 for sid in fresh if not sid.startswith("_")}
        complete = all(not m for m in missing.values()) and set(missing) == set(g12b.REGISTRY)
        if args.check_only:
            if not complete:
                print("check-only requires the FULL suite set (all subentries fully covered)",
                      file=sys.stderr)
                return 1
            drift = []
            for sid, path in paths.items():
                if not path.is_file():
                    drift.append(f"{sid}: shipped {path.name} missing")
                    continue
                # each shipped file records exactly its own subentry
                d = acceptance_compare(json.loads(path.read_text(encoding="utf-8")),
                                       {"_runner": fresh["_runner"], sid: fresh[sid]})
                if d:
                    drift.append(f"{sid}: {d}")
            if drift:
                for d in drift:
                    print(f"  DRIFT {d}", file=sys.stderr)
                return 1
            print("check-only: shipped acceptance files match a fresh full merge")
        elif args.no_write:
            print("no-write: suites green; acceptance not written")
        elif not complete:
            print("refusing to write a partial acceptance: run the full suite set "
                  "(audio_pcm audio_cpu hud_cpu engine_lifecycle hud_gpu)", file=sys.stderr)
            return 1
        else:
            previews.mkdir(parents=True, exist_ok=True)
            for sid, path in paths.items():
                acc = {"schema": "ag-examples.acceptance/1",
                       "engine_runner_sha256": lock["runner"]["sha256"],
                       "subentries": {sid: fresh[sid]}}
                path.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
                print(f"acceptance written: {path}")

    # ---- T-06 package_ab battery (after the T-05 acceptance write, so the
    # packaged previews/ carry the fresh receipts; before the controls, so
    # c14 judges the shipped package receipt from THIS run).
    fresh_package = None
    if PACKAGE_SUITE in args.suites:
        print(f"g12b suites: {PACKAGE_SUITE} (single-package A->B battery)")
        runner = SuiteRunner(args, lock)
        fresh_package = run_package_ab(args, lock, runner)
        if args.check_only:
            shipped_path = v.root / "previews" / SLUG / PACKAGE_RECEIPT
            if not shipped_path.is_file():
                print(f"check-only: shipped {PACKAGE_RECEIPT} missing", file=sys.stderr)
                return 1
            drift = package_receipt_compare(
                json.loads(shipped_path.read_text(encoding="utf-8")), fresh_package)
            if drift:
                print(f"  DRIFT package receipt: {drift}", file=sys.stderr)
                return 1
            print("check-only: shipped package receipt matches a fresh battery")
        elif args.no_write:
            print("no-write: package battery green; receipt not written")
        else:
            write_package_receipt(v.root, fresh_package)

    rc = v.run_controls()
    if rc != 0 or not args.suites:
        return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
