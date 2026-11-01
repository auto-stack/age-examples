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
its project dir, and the shipped previews/ receipt state for every declared
subentry.

Suites (--suites NAME, repeatable): the T-05 content-owned oracle battery
that closes A01..A08 and H01..H12. Each suite materializes the standalone
cargo workspace (only deps: fixed driver + AGP, like verify_g12a), copies
checks/g12b/gallery_runtime.rs and runs its section single-threaded with
G12B_SUITES/G12B_EXAMPLES_ROOT/G12B_RECEIPT/G12B_ARTIFACTS/G12B_RUNNER_SHA.
On a full green merge the per-subentry acceptance files are assembled and
written to previews/g12-services/ (acceptance-node2d.json,
acceptance-node2d-hud.json) with the strict consumed-source binding; a
later source change invalidates Ready (gallery validate enforces this).
--no-write skips the write; --check-only compares the shipped files against
a fresh full merge instead. The T-06 package_ab suite stays refused.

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
from pathlib import Path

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
# package_ab stays refused until T-06 delivers the ZIP A->B battery.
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
PENDING_SUITES = {
    "package_ab": "T-06: H11 full ZIP A->B offline battery incl. cold regen from closure only",
}
SUITE_ORDER = ["audio_pcm", "audio_cpu", "hud_cpu", "engine_lifecycle", "hud_gpu"]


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
                         "acceptance instead of writing it")
    ap.add_argument("--no-write", action="store_true",
                    help="run the controls/suites but never write the acceptance files")
    ap.add_argument("--suites", action="append", default=[],
                    help="T-05 oracle suites to run: " + ", ".join(SUITE_ORDER) +
                         " (the T-06 package_ab suite stays refused)")
    args = ap.parse_args()

    for suite in args.suites:
        if suite not in T05_SUITES:
            print(f"REFUSED: oracle suite {suite!r} is not delivered yet "
                  f"({PENDING_SUITES.get(suite, 'unknown suite')}); no unearned green is recorded",
                  file=sys.stderr)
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

    # ---- T-05 oracle suites run FIRST when requested (single instance, one
    # test binary at a time), so a full green write lands the acceptance
    # files BEFORE the controls judge the shipped previews/ state.
    if args.suites:
        ex = json.loads((v.ex("example.json")).read_text(encoding="utf-8"))
        lock = json.loads((v.root / g12b.LOCK_023).read_text(encoding="utf-8"))
        requested = [s for s in SUITE_ORDER if s in args.suites]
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

    rc = v.run_controls()
    if rc != 0 or not args.suites:
        return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
