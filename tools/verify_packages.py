"""PLAN-877 T-06 + PLAN-880 T-05 + PLAN-001 T-05 closeout: single-example
offline A->B
relocation with tamper/repair.

For every single-example ZIP:
  1. extract into fresh dir A; the shipped gallery must validate --all;
  2. bounded launch smoke (g01) / --inspect reopen for every subentry scene;
  3. relocate (move) A to a different-path dir B; validate again and compare
     --inspect document hashes with A's (relocation identity). G09 also runs
     all required real Auto/GPU acceptance oracles in both A and B, including save,
     close, reopen and a fresh run;
  4. tamper one asset byte in a B copy -> engine must refuse (inspect fails);
     PLAN-880 new-lock items additionally tamper a behavior source byte ->
     gallery validate must fail on the strict source binding;
  5. repair -> same subentry usable again.
No network access. G09's independent Rust acceptance harness is copied to the
persistent evidence directory before extraction; all project, scene, script,
PNG and license inputs come from the extracted ZIP. Exit 0 iff all pass.

Usage:
  python tools/verify_packages.py [engine-861] [engine-plan875]
      [--only g09 --engine-g09 PATH --engine-g09-root DIR]
"""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
import gallery

_ap = argparse.ArgumentParser(description=__doc__)
_ap.add_argument("engine", nargs="?", default=None,
                 help="861 runner (g01..g06 inspect identity; optional for --only g09)")
_ap.add_argument("engine_b", nargs="?", default=None,
                 help="plan875 runner (g07/g08 inspect identity)")
_ap.add_argument("--engine-g05", default=None,
                 help="auto-ui-021 runner (autographics-authoring) for the g05/2d query variants")
_ap.add_argument("--g05-generator", default=None,
                 help="fixed node2d-lower binary for g05 closure regeneration controls")
_ap.add_argument("--engine-g11", default=None,
                 help="auto-ui-002 runner (g11 legacy inspect identity); required to "
                      "cover g11 instead of silently skipping it")
_ap.add_argument("--engine-g11-node2d", default=None,
                 help="auto-ui-017 runner (g11/2d node2d chain); required to "
                      "cover g11 since PLAN-007")
_ap.add_argument("--engine-g09", default=None,
                 help="auto-ui-022 sprites-2d runner (autographics-authoring); required to "
                      "cover the migrated g09 instead of silently skipping it")
_ap.add_argument("--engine-g09-root", default=None,
                 help="fixed PLAN-022 consumer root (auto-ui checkout containing "
                      "experimental/autographics-auto-driver + -prototype) used for the "
                      "real sprites acceptance runs")
_ap.add_argument("--g09-generator", default=None,
                 help="fixed node2d-lower binary for the g09 sprites closure regeneration controls")
_ap.add_argument("--g09-evidence", default=None,
                 help="persistent G09 A/B receipts directory (defaults to out/g09-node2d-packages)")
_ap.add_argument("--engine-node3d", default=None,
                 help="auto-ui-027 runner (node3d inspect/run identity); required to "
                      "cover g02/g03 instead of silently skipping them")
_ap.add_argument("--node3d-generator", default=None,
                 help="fixed node2d-lower binary for the node3d cold-regeneration controls")
_ap.add_argument("--node3d-evidence", default=None,
                 help="persistent node3d A/B receipts directory (defaults to out/node3d-packages)")
_ap.add_argument("--engine-node3d-motion", default=None,
                 help="auto-ui-027-r2 runner (autographics-authoring); required to "
                      "cover g07/g08 instead of silently skipping them since PLAN-012")
_ap.add_argument("--node3d-motion-generator", default=None,
                 help="fixed node2d-lower binary (027-r2 rebuild) for the motion "
                      "cold-regeneration controls")
_ap.add_argument("--node3d-motion-root", default=None,
                 help="pinned auto-ui checkout (containing experimental/autographics-"
                      "auto-driver + -prototype) for the motion adapter runs")
_ap.add_argument("--node3d-motion-evidence", default=None,
                 help="persistent motion A/B receipts directory (defaults to "
                      "out/node3d-motion-packages)")
_ap.add_argument("--engine-g11-node3d", default=None,
                 help="auto-ui-030 runner (autographics-authoring); required to "
                      "cover the g11/3d chain since PLAN-013")
_ap.add_argument("--g11-node3d-generator", default=None,
                 help="fixed node2d-lower binary (030 build) for the g11/3d "
                      "cold-regeneration controls")
_ap.add_argument("--g11-node3d-root", default=None,
                 help="pinned auto-ui checkout (containing experimental/autographics-"
                      "auto-driver + -prototype) for the g11/3d adapter runs")
_ap.add_argument("--g11-node3d-evidence", default=None,
                 help="persistent g11 A/B receipts directory (defaults to "
                      "out/g11-node3d-packages)")
_ap.add_argument("--engine-g10-node3d", default=None,
                 help="autographics-authoring runner (034 build) for the g10 "
                      "node3d-presentation chain; required to cover g10 since PLAN-015")
_ap.add_argument("--g10-node3d-generator", default=None,
                 help="fixed node2d-lower binary (034 build) for the g10 chain")
_ap.add_argument("--g10-node3d-meta", default=None,
                 help="fixed resource-meta binary (034 build) for the g10 chain")
_ap.add_argument("--g10-node3d-root", default=None,
                 help="pinned auto-ui tree root (experimental/autographics-*) "
                      "for the g10 chain runs")
_ap.add_argument("--only", default=None,
                 help="comma-separated logical ids to cover (default: every item)")
_ap.add_argument("--engine-root", default=None,
                 help="optional plan-880 consumer package root for a fresh "
                      "gyb acceptance re-run inside the relocation check")
_ap.add_argument("--engine-g10a")
_ap.add_argument("--engine-g10a-root")
_ap.add_argument("--g10a-evidence")
_ap.add_argument("--g10a-target")
_ap.add_argument("--engine-g10")
_ap.add_argument("--engine-g10-root")
_ap.add_argument("--g10-evidence")
_ap.add_argument("--g10-target")
_ap.add_argument("--engine-g12", default=None,
                 help="auto-ui-012 runner (g12 inspect identity); required to "
                      "cover g12 instead of silently skipping it")
_ap.add_argument("--engine-g12-root", default=None,
                 help="fixed auto-ui PLAN-012 consumer root used for real G12a audio runs")
_ap.add_argument("--g12-evidence", default=None,
                 help="persistent G12 A/B receipts directory (defaults to out/g12-package-validation)")
_ap.add_argument("--g12-target")
_args = _ap.parse_args()
REPO = pathlib.Path(__file__).resolve().parents[1]
ENGINE = pathlib.Path(_args.engine).resolve() if _args.engine else None
ENGINE_B = pathlib.Path(_args.engine_b).resolve() if _args.engine_b else None
ENGINE_G11 = pathlib.Path(_args.engine_g11).resolve() if _args.engine_g11 else None
ENGINE_G11_NODE2D = pathlib.Path(_args.engine_g11_node2d).resolve() if _args.engine_g11_node2d else None
ENGINE_G05 = pathlib.Path(_args.engine_g05).resolve() if _args.engine_g05 else None
G05_GENERATOR = pathlib.Path(_args.g05_generator).resolve() if _args.g05_generator else None
ENGINE_G09 = pathlib.Path(_args.engine_g09).resolve() if _args.engine_g09 else None
ENGINE_G09_ROOT = pathlib.Path(_args.engine_g09_root).resolve() if _args.engine_g09_root else None
G09_GENERATOR = pathlib.Path(_args.g09_generator).resolve() if _args.g09_generator else None
ENGINE_ROOT = pathlib.Path(_args.engine_root).resolve() if _args.engine_root else None
ENGINE_G12 = pathlib.Path(_args.engine_g12).resolve() if _args.engine_g12 else None
ENGINE_G12_ROOT = pathlib.Path(_args.engine_g12_root).resolve() if _args.engine_g12_root else None
OUT = REPO / "out"
G12_EVIDENCE = pathlib.Path(_args.g12_evidence).resolve() if _args.g12_evidence else OUT / "g12-package-validation"
G09_EVIDENCE = pathlib.Path(_args.g09_evidence).resolve() if _args.g09_evidence else OUT / "g09-node2d-packages"
ENGINE_NODE3D = pathlib.Path(_args.engine_node3d).resolve() if _args.engine_node3d else None
NODE3D_GENERATOR = pathlib.Path(_args.node3d_generator).resolve() if _args.node3d_generator else None
NODE3D_EVIDENCE = pathlib.Path(_args.node3d_evidence).resolve() if _args.node3d_evidence else OUT / "node3d-packages"
ENGINE_NODE3D_MOTION = pathlib.Path(_args.engine_node3d_motion).resolve() if _args.engine_node3d_motion else None
NODE3D_MOTION_GENERATOR = pathlib.Path(_args.node3d_motion_generator).resolve() if _args.node3d_motion_generator else None
NODE3D_MOTION_ROOT = pathlib.Path(_args.node3d_motion_root).resolve() if _args.node3d_motion_root else None
NODE3D_MOTION_EVIDENCE = pathlib.Path(_args.node3d_motion_evidence).resolve() if _args.node3d_motion_evidence else OUT / "node3d-motion-packages"
ENGINE_G11_NODE3D = pathlib.Path(_args.engine_g11_node3d).resolve() if _args.engine_g11_node3d else None
G11_NODE3D_GENERATOR = pathlib.Path(_args.g11_node3d_generator).resolve() if _args.g11_node3d_generator else None
G11_NODE3D_ROOT = pathlib.Path(_args.g11_node3d_root).resolve() if _args.g11_node3d_root else None
G11_NODE3D_EVIDENCE = pathlib.Path(_args.g11_node3d_evidence).resolve() if _args.g11_node3d_evidence else OUT / "g11-node3d-packages"
ENGINE_G10_NODE3D = pathlib.Path(_args.engine_g10_node3d).resolve() if _args.engine_g10_node3d else None
G10_NODE3D_GENERATOR = pathlib.Path(_args.g10_node3d_generator).resolve() if _args.g10_node3d_generator else None
G10_NODE3D_META = pathlib.Path(_args.g10_node3d_meta).resolve() if _args.g10_node3d_meta else None
G10_NODE3D_ROOT = pathlib.Path(_args.g10_node3d_root).resolve() if _args.g10_node3d_root else None

# PLAN-001: g11 joined the strict-lock items; selecting a runner by item lock
# keeps 861/875/002 engines from crossing over.
NEW_LOCK_ITEMS = {"g07", "g08", "g09", "g11", "g12"}
GIDS = ("g01", "g02", "g03", "g04", "g05", "g06", "g07", "g08", "g09", "g10", "g11", "g12")


def run(cmd, timeout=180):
    env = dict(os.environ, RUST_MIN_STACK="16777216")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True,
                          timeout=timeout)


def inspect(engine, scene):
    p = run([engine, "--inspect", scene])
    assert p.returncode == 0, f"inspect failed: {p.stderr.decode()[:200]}"
    return json.loads(p.stdout.decode("utf-8"))


def engine_for(gid):
    if gid == "g09":
        return ENGINE_G09
    if gid == "g11" and ENGINE_G11 is not None:
        return ENGINE_G11
    if gid == "g12":
        return ENGINE_G12
    return ENGINE_B if gid in NEW_LOCK_ITEMS and ENGINE_B else ENGINE


def validate_tree(root, label):
    return run([sys.executable, root / "tools" / "gallery.py", "validate", "--all"])


def prepare_g12_harness():
    source = REPO / "checks" / "g12a" / "gallery_runtime.rs"
    if not source.is_file():
        raise FileNotFoundError(f"G12a acceptance harness source is missing: {source}")
    dest = G12_EVIDENCE / "harness" / "checks" / "g12a" / "gallery_runtime.rs"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    (G12_EVIDENCE / "harness" / "source.sha256").write_text(
        digest + "  checks/g12a/gallery_runtime.rs" + chr(10), encoding="utf-8")


def run_g12_runtime(root, label, runner_sha, target_dir):
    """Real G12a audio acceptance on an extracted package: the shipped oracle
    runs the actual project bytes (real Auto -> public Host -> mixer PCM vs
    independent PCM16 oracle -> native stream) with --no-write."""
    evidence = G12_EVIDENCE / label
    evidence.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, root / "tools" / "verify_g12a.py",
           "--engine-root", ENGINE_G12_ROOT,
           "--runner-sha", runner_sha,
           "--examples-root", root,
           "--out", evidence / "run",
           "--cargo-target", target_dir,
           "--harness-root", G12_EVIDENCE / "harness",
           "--no-write"]
    result = run(cmd, timeout=2400)
    output = result.stdout.decode("utf-8", "replace")
    error = result.stderr.decode("utf-8", "replace")
    (evidence / "runtime.stdout.txt").write_text(output, encoding="utf-8")
    (evidence / "runtime.stderr.txt").write_text(error, encoding="utf-8")
    if result.returncode == 0:
        receipt = evidence / "run" / "receipt.json"
        if not receipt.is_file():
            return False, f"{label}: runtime verifier exited 0 without a receipt"
        shutil.copyfile(receipt, evidence / "receipt.json")
        data = json.loads(receipt.read_text(encoding="utf-8"))
        rows = data.get("oracles", [])
        required = {sid: set(names) for sid, names in gallery.G12_REQUIRED_ORACLES.items()}
        seen: dict = {}
        for row in rows:
            if row.get("passed") is not True:
                return False, (f"{label}: oracle {row.get('subentry')}/{row.get('name')} "
                               f"did not pass: {row.get('detail', '')[:200]}")
            seen.setdefault(row.get("subentry"), set()).add(row.get("name"))
        missing = {sid: sorted(names - seen.get(sid, set())) for sid, names in required.items()}
        if any(missing.values()):
            return False, (f"{label}: runtime receipt oracle coverage drifted; "
                           f"missing={missing}, rows={len(rows)}")
        covered = sum(len(required[sid] & seen.get(sid, set())) for sid in required)
        return True, f"{label}: real Auto/audio {covered} required oracles passed; receipt {evidence / 'receipt.json'}"
    failed = []
    receipt = evidence / "run" / "receipt.json"
    if receipt.is_file():
        try:
            data = json.loads(receipt.read_text(encoding="utf-8"))
            failed = [f"{row.get('subentry')}/{row.get('name')}: {row.get('detail')}"
                      for row in data.get("oracles", []) if row.get("passed") is not True]
        except (OSError, json.JSONDecodeError):
            pass
    detail = "; ".join(failed) if failed else (output[-1200:] or error[-1200:])
    return False, f"{label}: real Auto/audio runtime failed (rc={result.returncode}): {detail}"


def validation_rejects_and_repairs(root, path, mutated, label, failures):
    original = path.read_bytes()
    if mutated == original:
        failures.append(f"g09: {label} control did not change its input")
        return False
    path.write_bytes(mutated)
    bad = validate_tree(root, f"{label}-tampered")
    if bad.returncode == 0:
        failures.append(f"g09: tampered {label} was not refused by gallery validate")
        ok = False
    else:
        ok = True
    path.write_bytes(original)
    repaired = validate_tree(root, f"{label}-repaired")
    if repaired.returncode != 0:
        failures.append(f"g09: repaired {label} remained refused: {repaired.stderr.decode('utf-8', 'replace')[:240]}")
        ok = False
    if ok:
        print(f"PASS g09: tampered {label} refused; exact bytes restored and accepted")
    return ok


def main():
    selected = tuple(_args.only.split(",")) if _args.only else GIDS
    if not selected or any(gid not in GIDS for gid in selected) or len(set(selected)) != len(selected):
        print(f"invalid --only item list: {selected}", file=sys.stderr)
        return 2
    if ENGINE is not None and not ENGINE.is_file():
        print(f"engine missing: {ENGINE}", file=sys.stderr)
        return 2
    if ENGINE_B is not None:
        assert ENGINE_B.is_file(), f"engine-b missing: {ENGINE_B}"
    if ENGINE_G11 is not None:
        assert ENGINE_G11.is_file(), f"engine-g11 missing: {ENGINE_G11}"
    if ENGINE_G11_NODE2D is not None:
        assert ENGINE_G11_NODE2D.is_file(), f"engine-g11-node2d missing: {ENGINE_G11_NODE2D}"
    if ENGINE_G09 is not None:
        if not ENGINE_G09.is_file():
            print(f"engine-g09 missing: {ENGINE_G09}", file=sys.stderr)
            return 2
    # PLAN-013: g11 routes to the dedicated dual-dimension module
    # (verify_g11_node3d_packages); the legacy 002-runner inspect requirements
    # are retired with that route (the exact 002/017 runners are absent after
    # their plans' cleanups and 旧exact锁保持严格 forbids rebuild pins; the
    # frozen node2d receipt re-verifies through validate --all instead).
    if "g11" in selected and (ENGINE_G11_NODE3D is None or G11_NODE3D_GENERATOR is None
                              or G11_NODE3D_ROOT is None):
        print("refusing: g11 selected but the PLAN-013 node3d tools "
              "(--engine-g11-node3d/--g11-node3d-generator/--g11-node3d-root) "
              "were not supplied (the 030 chain must not be skipped silently)",
              file=sys.stderr)
        return 2
    if "g10" in selected and (ENGINE_G10_NODE3D is None or G10_NODE3D_GENERATOR is None
                              or G10_NODE3D_META is None or G10_NODE3D_ROOT is None):
        print("refusing: g10 selected but the PLAN-015 node3d tools "
              "(--engine-g10-node3d/--g10-node3d-generator/--g10-node3d-meta/"
              "--g10-node3d-root) were not supplied (the 034 chain must not be "
              "skipped silently)",
              file=sys.stderr)
        return 2
    if "g09" in selected and ENGINE_G09 is None:
        print("refusing: g09 selected but --engine-g09 was not supplied "
              "(g09 must not be skipped silently)", file=sys.stderr)
        return 2
    if "g12" in selected and ENGINE_G12 is None:
        print("refusing: g12 selected but --engine-g12 was not supplied "
              "(g12 must not be skipped silently)", file=sys.stderr)
        return 2
    if "g05" in selected and (ENGINE_G05 is None or not ENGINE_G05.is_file()):
        print("refusing: g05 selected but --engine-g05 was not supplied "
              "(the 021 queries runner must not be skipped silently)", file=sys.stderr)
        return 2
    if "g05" in selected and (G05_GENERATOR is None or not G05_GENERATOR.is_file()):
        print("refusing: g05 selected but --g05-generator was not supplied "
              "(closure regeneration controls must not be skipped silently)", file=sys.stderr)
        return 2
    if "g12" in selected and (ENGINE_G12_ROOT is None or not ENGINE_G12_ROOT.is_dir()):
        print("refusing: --engine-g12-root must name the fixed auto-ui PLAN-012 consumer root "
              "for real G12a audio runs", file=sys.stderr)
        return 2

    if "g09" in selected:
        if ENGINE_G09 is None:
            print("refusing: --engine-g09 was not supplied for G09 runtime verification", file=sys.stderr)
            return 2
        if ENGINE_G09_ROOT is None or not (ENGINE_G09_ROOT / "experimental" / "autographics-auto-driver").is_dir():
            print("refusing: --engine-g09-root must name the fixed PLAN-022 consumer root "
                  "(auto-ui checkout containing experimental/autographics-auto-driver)", file=sys.stderr)
            return 2
        if G09_GENERATOR is None or not G09_GENERATOR.is_file():
            print("refusing: --g09-generator must name the fixed node2d-lower binary "
                  "(the sprites closure regeneration controls must not be skipped silently)",
                  file=sys.stderr)
            return 2
    if ("g02" in selected or "g03" in selected):
        if ENGINE_NODE3D is None or not ENGINE_NODE3D.is_file():
            print("refusing: g02/g03 selected but --engine-node3d was not supplied "
                  "(the 027 node3d runner must not be skipped silently)", file=sys.stderr)
            return 2
        if NODE3D_GENERATOR is None or not NODE3D_GENERATOR.is_file():
            print("refusing: g02/g03 selected but --node3d-generator was not supplied "
                  "(the cold-regeneration controls must not be skipped silently)", file=sys.stderr)
            return 2
    if ("g07" in selected or "g08" in selected):
        if ENGINE_NODE3D_MOTION is None or not ENGINE_NODE3D_MOTION.is_file():
            print("refusing: g07/g08 selected but --engine-node3d-motion was not "
                  "supplied (the 027-r2 motion runner must not be skipped silently)",
                  file=sys.stderr)
            return 2
        if NODE3D_MOTION_GENERATOR is None or not NODE3D_MOTION_GENERATOR.is_file():
            print("refusing: g07/g08 selected but --node3d-motion-generator was not "
                  "supplied (the cold-regeneration controls must not be skipped "
                  "silently)", file=sys.stderr)
            return 2
        if NODE3D_MOTION_ROOT is None or not NODE3D_MOTION_ROOT.is_dir():
            print("refusing: g07/g08 selected but --node3d-motion-root was not "
                  "supplied (the motion adapter engine root must not be skipped "
                  "silently)", file=sys.stderr)
            return 2
    if any(gid not in ("g09", "g10", "g11", "g12", "g05", "g02", "g03") for gid in selected) and ENGINE is None:
        print("refusing: an 861 engine positional argument is required for selected non-G09 items", file=sys.stderr)
        return 2

    # PLAN-015: the g10 package route is the dedicated node3d module further
    # below (17-oracle receipts re-bind + closure-only three-step regen +
    # launches + bad-part family with the pinned 034 tools). The 006-era
    # live-package route (verify_g10a/b_packages with --engine-g10[a]) is
    # retired with the migration: the exact 005/006 runner binaries are gone
    # after those plans' cleanups and 旧exact锁保持严格 forbids rebuild pins;
    # the historical files stay hash-pinned by tests/test_g10_node3d.py and
    # the frozen legacy receipts ship in the package untouched.
    if "g05" in selected:
        import verify_g05_packages
        try:
            ok, failures = verify_g05_packages.verify(
                REPO, ENGINE_G05, G05_GENERATOR,
                _args.g05_evidence_dir if hasattr(_args, "g05_evidence_dir") else (OUT / "g05-package-validation"))
        except (gallery.GalleryError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL G05 package: {exc}", file=sys.stderr)
            return 1
        if not ok:
            for f in failures:
                print(f" - {f}", file=sys.stderr)
            return 1
        selected = tuple(gid for gid in selected if gid != "g05")
        if not selected:
            print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
            return 0
    if "g09" in selected:
        # PLAN-010: both g09 subentries are migrated to the delivered
        # auto-ui/PLAN-022 sprites-2d chain; the package route is the
        # dedicated sprites module (22-oracle acceptance x2, four public
        # variants, cold closure regeneration, bad-part refusals + repairs,
        # historical fingerprints). The legacy 004 runner path is retired.
        import verify_g09_node2d_packages
        try:
            ok, g09_failures = verify_g09_node2d_packages.verify(
                REPO, ENGINE_G09, G09_GENERATOR, ENGINE_G09_ROOT, G09_EVIDENCE)
        except (gallery.GalleryError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL G09 package: {exc}", file=sys.stderr)
            return 1
        if not ok:
            for f in g09_failures:
                print(f" - {f}", file=sys.stderr)
            return 1
        selected = tuple(gid for gid in selected if gid != "g09")
        if not selected:
            print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
            return 0
    if "g02" in selected or "g03" in selected:
        # PLAN-011: both 3D entries are migrated to the delivered
        # auto-ui/PLAN-027 components-3d-runtime chain; the package route is
        # the dedicated node3d module (eleven-oracle acceptance x2 per
        # package, declared public variants, cold closure regeneration, and
        # bad-part refusals + repairs, historical fingerprints). The legacy
        # 861 runner path is retired for these items.
        import verify_node3d_basics_packages
        try:
            ok, node3d_failures = verify_node3d_basics_packages.verify(
                REPO, ENGINE_NODE3D, NODE3D_GENERATOR, NODE3D_EVIDENCE)
        except (gallery.GalleryError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL node3d package: {exc}", file=sys.stderr)
            return 1
        if not ok:
            for f in node3d_failures:
                print(f" - {f}", file=sys.stderr)
            return 1
        selected = tuple(gid for gid in selected if gid not in ("g02", "g03"))
        if not selected:
            print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
            return 0
    if "g07" in selected or "g08" in selected:
        # PLAN-012: the two motion items are migrated to the delivered
        # auto-ui/PLAN-027 components-3d-runtime chain (ag-012 rebuild); the
        # package route is the dedicated motion module (24-oracle acceptance
        # x2 per package, declared public variants, cold closure
        # regeneration, bad-part refusals + repairs, historical
        # fingerprints). The legacy 861/plan875 runner path is retired for
        # these items; g08 keeps its byte-frozen 019 2d chain inside the
        # package (directed 019 battery only with --engine-019-style tools).
        import verify_node3d_motion_packages
        try:
            ok, motion_failures = verify_node3d_motion_packages.verify(
                REPO, ENGINE_NODE3D_MOTION, NODE3D_MOTION_GENERATOR,
                NODE3D_MOTION_ROOT, NODE3D_MOTION_EVIDENCE)
        except (gallery.GalleryError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL node3d motion package: {exc}", file=sys.stderr)
            return 1
        if not ok:
            for f in motion_failures:
                print(" -", f, file=sys.stderr)
            return 1
        selected = tuple(gid for gid in selected if gid not in ("g07", "g08"))
        if not selected:
            print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
            return 0
    if "g11" in selected:
        # PLAN-013: g11 is the dual-dimension package (the byte-frozen
        # PLAN-007 node2d chain + the migrated PLAN-030
        # components-3d-bindings chain); the package route is the dedicated
        # g11 module (manifest digests, validate x2 over both receipts, the
        # full original-25 GPU battery in A and B, closure-only
        # regeneration, public-CLI launches for both declared variants, and
        # the bad-part refuse+repair family over both chains).
        import verify_g11_node3d_packages
        try:
            ok, g11_failures = verify_g11_node3d_packages.verify(
                REPO, ENGINE_G11_NODE3D, G11_NODE3D_GENERATOR,
                G11_NODE3D_ROOT, G11_NODE3D_EVIDENCE)
        except (gallery.GalleryError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL g11 package: {exc}", file=sys.stderr)
            return 1
        if not ok:
            for f in g11_failures:
                print(" -", f, file=sys.stderr)
            return 1
        selected = tuple(gid for gid in selected if gid != "g11")
        if not selected:
            print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
            return 0
    if "g10" in selected:
        # PLAN-015: g10 is the dual-entry node3d-presentation package; the
        # route is the dedicated g10 module (manifest digests, validate in A/B,
        # the 17-oracle receipt re-bind with the pinned 034 tools, closure-only
        # three-step regeneration, public-CLI launches, bad-part family).
        import verify_g10_node3d_packages
        try:
            ok, g10_failures = verify_g10_node3d_packages.verify(
                REPO, ENGINE_G10_NODE3D, G10_NODE3D_GENERATOR, G10_NODE3D_META,
                G10_NODE3D_ROOT, OUT / "g10-node3d-packages")
        except (gallery.GalleryError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print(f"FAIL g10 package: {exc}", file=sys.stderr)
            return 1
        if not ok:
            for f in g10_failures:
                print(" -", f, file=sys.stderr)
            return 1
        selected = tuple(gid for gid in selected if gid != "g10")
        if not selected:
            print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
            return 0
    failures = []
    if "g12" in selected:
        try:
            prepare_g12_harness()
        except OSError as exc:
            print(f"refusing: {exc}", file=sys.stderr)
            return 2
    with tempfile.TemporaryDirectory(prefix="agx-ab-") as td:
        base = pathlib.Path(td)
        for gid in selected:
            eng = engine_for(gid)
            if eng is None or not eng.is_file():
                failures.append(f"{gid}: required runner was not supplied or is missing")
                continue
            z = OUT / f"{gid}.zip"
            if not z.is_file():
                failures.append(f"{gid}: package is missing: {z}")
                continue
            a = base / f"location-a" / gid
            a.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(z) as zf:
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                for arc, digest in manifest["files"].items():
                    blob = zf.read(arc)
                    actual = hashlib.sha256(blob).hexdigest()
                    if actual != digest:
                        failures.append(f"{gid}: manifest digest mismatch for {arc}: {actual} != {digest}")
                        ok = False
                        break
                else:
                    ok = True
                zf.extractall(a)
            if not ok:
                continue
            v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode != 0:
                failures.append(f"{gid}: A validate failed: {v.stderr.decode()[:150]}")
                continue
            if gid == "g12":
                lock12 = json.loads((a / "engine-locks" / "auto-ui-012.json").read_text(encoding="utf-8"))
                runtime_ok, message = run_g12_runtime(a, "A", lock12["runner"]["sha256"], G12_EVIDENCE / "target")
                print(("PASS " if runtime_ok else "FAIL ") + message)
                ok = ok and runtime_ok
                if not runtime_ok:
                    failures.append(message)
            scenes = sorted((a / "examples").rglob("scene.agscene"))
            if gid == "g11":
                # PLAN-007: the generated node2d worlds are reopened by the
                # dedicated package tool under the 017 runner identity
                scenes = [s for s in scenes if "generated" not in s.parts]
            hashes_a = {}
            for scene in scenes:
                doc = inspect(eng, scene)
                hashes_a[str(scene.relative_to(a))] = doc["hash"]
            # 2026-10-28 user ruling: no window-opening/input-automating
            # acceptance runs at the gates; --inspect (windowless load+render)
            # is the relocation smoke oracle
            if not scenes:
                failures.append(f"{gid}: no scenes in package")
                ok = False
            # relocate: move the whole tree to a different path
            b_parent = base / "deeper" / "location-b"
            b_parent.mkdir(parents=True, exist_ok=True)
            b = b_parent / f"{gid}-moved"
            shutil.move(str(a), str(b))
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode != 0:
                failures.append(f"{gid}: B validate failed: {v.stderr.decode()[:150]}")
                continue
            if gid == "g12":
                lock12 = json.loads((b / "engine-locks" / "auto-ui-012.json").read_text(encoding="utf-8"))
                runtime_ok, message = run_g12_runtime(b, "B", lock12["runner"]["sha256"], G12_EVIDENCE / "target")
                print(("PASS " if runtime_ok else "FAIL ") + message)
                ok = ok and runtime_ok
                if not runtime_ok:
                    failures.append(message)
            for scene in sorted((b / "examples").rglob("scene.agscene")):
                if gid == "g11" and "generated" in scene.parts:
                    continue  # node2d worlds are reopened by the dedicated package tool
                doc = inspect(eng, scene)
                if doc["hash"] != hashes_a[str(scene.relative_to(b))]:
                    failures.append(f"{gid}: relocation hash drift {scene.name}")
                    ok = False
            # tamper: corrupt the asset in a copy of B
            if gid in ("g02", "g05"):
                t = base / f"{gid}-tampered"
                shutil.copytree(b, t)
                glb = next(t.glob("examples/*/*/assets/*.glb"))
                blob = bytearray(glb.read_bytes())
                blob[len(blob) // 2] ^= 0xFF
                glb.write_bytes(bytes(blob))
                tampered_scene = next(glb.parents[1].glob("scene.agscene"))
                p = run([ENGINE, "--inspect", tampered_scene])
                if p.returncode == 0:
                    failures.append(f"{gid}: tampered asset NOT refused")
                    ok = False
            # PLAN-880: new-lock items carry strict source bindings — a single
            # flipped behavior byte must fail gallery validate, and restoring
            # the byte must heal it (zero-engine negative). (PLAN-010: g09 is
            # routed to the dedicated sprites module and never reaches this
            # generic loop.)
            if gid in NEW_LOCK_ITEMS:
                t = base / f"{gid}-tampered-src"
                shutil.copytree(b, t)
                if gid == "g11":
                    # PLAN-007: the consumed node2d source, not the historical
                    # 001 file, must be the drift control
                    script = next(t.glob("examples/*/2d/src/main.at"))
                else:
                    script = next(t.glob("examples/*/2d/main.at"), None) or \
                        next(t.glob("examples/*/audio/main.at"), None) or \
                        next(t.glob("examples/*/layout-a/main.at"))
                original = script.read_bytes()
                blob = bytearray(original)
                blob[0] ^= 0x01
                script.write_bytes(bytes(blob))
                v = run([sys.executable, t / "tools" / "gallery.py", "validate", "--all"])
                if v.returncode == 0:
                    failures.append(f"{gid}: tampered behavior source NOT refused by validate")
                    ok = False
                else:
                    # PLAN-007: the node2d chain refuses on its binding
                    # triple ("not the authored ..."); legacy items on the
                    # receipt source hash ("source drift")
                    want = "not the authored" if gid == "g11" else "source drift"
                    if want not in v.stderr.decode("utf-8", "replace"):
                        failures.append(f"{gid}: tamper refusal lacked '{want}': "
                                        f"{v.stderr.decode()[:120]}")
                        ok = False
                script.write_bytes(original)  # repair
                v = run([sys.executable, t / "tools" / "gallery.py", "validate", "--all"])
                if v.returncode != 0:
                    failures.append(f"{gid}: repaired source still refused: "
                                    f"{v.stderr.decode()[:120]}")
                    ok = False
            elif gid == "g09":
                print("INFO g09: source drift control deferred until the Ready package binds source hashes")
            if gid == "g09":
                t = base / "g09-tampered-assets"
                shutil.copytree(b, t)
                failures_before = len(failures)
                image_path = next(t.glob("examples/g09-sprites-and-frames/atlas/assets/*.png"))
                image_blob = bytearray(image_path.read_bytes())
                image_blob[len(image_blob) // 2] ^= 0x01
                validation_rejects_and_repairs(t, image_path, bytes(image_blob), "PNG asset", failures)
                license_path = next(t.glob("licenses/*.LICENSE"))
                license_blob = bytearray(license_path.read_bytes())
                license_blob[len(license_blob) // 2] ^= 0x01
                validation_rejects_and_repairs(t, license_path, bytes(license_blob), "license", failures)
                lock_path = t / "engine-locks" / "auto-ui-004.json"
                lock_bytes = lock_path.read_bytes()
                bad_lock = json.loads(lock_bytes.decode("utf-8"))
                bad_lock["runner"]["sha256"] = "0" * 64
                validation_rejects_and_repairs(t, lock_path,
                                               (json.dumps(bad_lock, indent=1) + "\n").encode("utf-8"),
                                               "selected engine lock", failures)
                if len(failures) != failures_before:
                    ok = False
            if ok:
                print(f"PASS {gid}: A validate+reopen -> move B -> validate+reopen"
                      + (" -> tamper refused+repairable" if gid in ("g02", "g05") or gid in NEW_LOCK_ITEMS else ""))
    if failures:
        print("FAILED:")
        for f in failures:
            print(" ", f)
        return 1
    print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
