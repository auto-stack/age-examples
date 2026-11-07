#!/usr/bin/env python3
"""PLAN-019 M2 unified-candidate manifest validation.

Verifies that every live consumption surface of this repository is pinned to
ONE engine candidate: all gallery variant-level locks, both game locks, the
node-authoring REGISTRY constants, and every live acceptance receipt. Mixing
an older engine commit, a missing variant, a stale receipt runner identity,
or candidate drift is a named refusal, not a warning.

Usage:
  python tools/verify_m2_release.py --manifest <candidate.json> --controls [--out DIR]

The manifest records the candidate identity (relocable, no absolute paths):
  {"engine_commit","auto_lang_commit","sdk_pin","sdk_files","sdk_local_packages",
   "generator_sha256","runner_sha256","resource_meta_sha256","toolchain"}

Exit 0 iff every check passed. Read-only: never writes into the repo; --out
receives a JSON report (default: a plan-artifacts-scoped temp dir).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FROZEN_LOCKS = {"engine-locks/auto-ui-021.json"}  # g05 gate negative legs require the frozen 021 pin
PROVENANCE_LOCKS = {"engine-lock.json", "engine-locks/auto-ui-002.json",
                    "engine-locks/auto-ui-004.json", "engine-locks/auto-ui-005.json",
                    "engine-locks/auto-ui-006.json", "engine-locks/auto-ui-012.json",
                    "engine-locks/plan875.json"}


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_node_authoring():
    spec = importlib.util.spec_from_file_location(
        "gallery_node_authoring", ROOT / "tools" / "gallery_node_authoring.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fail(msg: str) -> None:
    print(f"FAIL verify_m2_release: {msg}")
    sys.exit(1)


# H-12: three live receipt families carry the runner identity under three
# field names — node2d/subentry receipts `engine_runner_sha256`, both game
# receipts `runner.sha256`, and the showcase receipt `identity.runner_sha256`.
# The gate must read all three; a live receipt without any runner identity is
# a FAIL, not a silent skip.
RUNNER_FIELD_NAMES = ("engine_runner_sha256", "runner", "identity")


def receipt_runner_sha(doc: dict) -> str | None:
    sha = doc.get("engine_runner_sha256")
    if isinstance(sha, str) and sha:
        return sha
    runner = doc.get("runner")
    if isinstance(runner, dict) and isinstance(runner.get("sha256"), str) and runner["sha256"]:
        return runner["sha256"]
    ident = doc.get("identity")
    if isinstance(ident, dict) and isinstance(ident.get("runner_sha256"), str) and ident["runner_sha256"]:
        return ident["runner_sha256"]
    return None


def self_test_runner_fields(root: Path) -> int:
    """H-12 negative control: each live receipt family's runner field is read,
    and a wrong/removed field would be refused by the same comparison."""
    import copy
    cases = [
        ("previews/g01-shapes/acceptance-node2d.json", "engine_runner_sha256"),
        ("previews/platformer-2d/acceptance.json", "runner.sha256"),
        ("previews/platformer-3d/acceptance.json", "runner.sha256"),
        ("previews/ui-2d-3d/acceptance.json", "identity.runner_sha256"),
    ]
    wrong = "f" * 64
    checks = 0
    for rel, field in cases:
        doc = json.loads((root / rel).read_text(encoding="utf-8"))
        sha = receipt_runner_sha(doc)
        if sha is None or len(sha) != 64:
            fail(f"self-test: {rel} has no readable runner identity ({field})")
        if field == "engine_runner_sha256":
            assert sha == doc["engine_runner_sha256"]
        elif field == "runner.sha256":
            assert sha == doc["runner"]["sha256"]
        else:
            assert sha == doc["identity"]["runner_sha256"]
        if sha == wrong:
            fail(f"self-test: {rel} already carries the wrong-runner value")
        mutated = copy.deepcopy(doc)
        if field == "engine_runner_sha256":
            mutated.pop("engine_runner_sha256", None)
        elif field == "runner.sha256":
            mutated["runner"].pop("sha256", None)
        else:
            mutated["identity"].pop("runner_sha256", None)
        if receipt_runner_sha(mutated) is not None:
            fail(f"self-test: {rel} runner removal was not detected")
        checks += 2
    print(f"PASS verify_m2_release --self-test-runner-fields ({checks} field checks, "
          f"{len(cases)} receipt families)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, default=None)
    ap.add_argument("--controls", action="store_true",
                    help="structural identity validation only (default behavior)")
    ap.add_argument("--self-test-runner-fields", action="store_true",
                    help="H-12 negative control: read/refuse all three receipt runner fields")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    if args.self_test_runner_fields:
        return self_test_runner_fields(ROOT)
    if args.manifest is None:
        fail("--manifest is required unless --self-test-runner-fields is used")

    cand = json.loads(args.manifest.read_text(encoding="utf-8"))
    out = args.out or (Path(tempfile.mkdtemp(prefix="m2-release-")) / "report.json")
    out.parent.mkdir(parents=True, exist_ok=True)

    na = load_node_authoring()
    report: dict = {"checks": [], "candidate": cand}

    def note(ok: bool, name: str, detail: str = ""):
        report["checks"].append({"name": name, "ok": ok, "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))
        if not ok:
            fail(f"{name}: {detail}")

    # 1. every live variant-level lock pins the candidate
    catalog = json.loads((ROOT / "catalog" / "index.json").read_text(encoding="utf-8"))
    live_locks: dict[str, set] = {}
    n_variants = 0
    for ex_path in sorted((ROOT / "examples").glob("*/example.json")):
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        for sub in ex["subentries"]:
            lock_rel = sub["variants"]["engine_lock"]
            live_locks.setdefault(lock_rel, set()).add(sub["id"])
            n_variants += len(sub["variants"]["choices"])
    for g in ("games/platformer-2d/game.json", "games/platformer-3d/game.json"):
        gj = json.loads((ROOT / g).read_text(encoding="utf-8"))
        live_locks.setdefault(gj["engine"]["lock"], set()).add(gj["id"])

    for lock_rel, subs in sorted(live_locks.items()):
        if lock_rel in FROZEN_LOCKS:
            note(True, f"frozen-lock kept: {lock_rel}",
                 f"provenance/frozen by gate design ({sorted(subs)})")
            continue
        lock = json.loads((ROOT / lock_rel).read_text(encoding="utf-8"))
        eng, gen, run = lock.get("engine", {}), lock.get("generator", {}), lock.get("runner", {})
        lang_raw = (gen.get("language_dependencies") or {}).get("auto-lang") or ""
        lang = lang_raw.strip().split()[0] if lang_raw.strip() else ""
        ok = (eng.get("commit") == cand["engine_commit"]
              and lang == cand["auto_lang_commit"]
              and eng.get("sdk_pin") == cand["sdk_pin"]
              and eng.get("sdk_files") == cand["sdk_files"]
              and gen.get("sha256") == cand["generator_sha256"]
              and run.get("sha256") == cand["runner_sha256"]
              and (gen.get("resource_meta_sha256") in (None, cand["resource_meta_sha256"])))
        note(ok, f"lock->candidate: {lock_rel}",
             f"subentries={sorted(subs)}")

    # 2. REGISTRY constants agree with the live locks
    reg = na.REGISTRY
    for sid, spec in sorted(reg.items()):
        lock_rel = spec["lock"]
        if lock_rel in FROZEN_LOCKS:
            continue
        lock = json.loads((ROOT / lock_rel).read_text(encoding="utf-8"))
        ok = (lock["engine"]["commit"] == spec["engine_commit"]
              and lock["engine"]["delivery_commit"] == spec["delivery_commit"]
              and lock["generator"]["sha256"] == spec["generator"]["sha256"]
              and lock["runner"]["sha256"] == spec["runner_sha256"])
        note(ok, f"registry==lock: {sid}")

    # 3. live receipts bind the candidate runner. A receipt's governing lock
    #    is its variant declaration lock (node2d receipts) or the example
    #    lock (legacy example-level acceptance.json); receipts governed by
    #    frozen or provenance locks keep their historical runner identity
    #    (named boundary, same rule as the locks themselves).
    governing: dict[str, str] = {}
    for ex_path in sorted((ROOT / "examples").glob("*/example.json")):
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        slug = ex["slug"]
        governing[str(Path("previews") / slug / "acceptance.json")] = ex["engine"]["lock"]
        for sub in ex["subentries"]:
            v = sub.get("variants")
            if v:
                governing[str(Path("previews") / slug / v["acceptance_receipt"])] = v["engine_lock"]
    # PLAN-021 T-06: the two complete games have their own acceptance receipts;
    # they must be judged against the same candidate runner (no out-of-catalog slit).
    for g in ("platformer-2d", "platformer-3d"):
        gj = json.loads((ROOT / "games" / g / "game.json").read_text(encoding="utf-8"))
        governing[str(Path("previews") / g / "acceptance.json")] = gj["engine"]["lock"]
    kept = FROZEN_LOCKS | PROVENANCE_LOCKS
    receipts = sorted((ROOT / "previews").glob("*/acceptance*.json"))
    n_checked = 0
    for rc in receipts:
        rel = str(rc.relative_to(ROOT))
        gov = governing.get(rel)
        if gov is None:
            note(True, f"out-of-catalog receipt kept: {rel}")
            continue
        if gov in kept:
            note(True, f"historical-receipt kept: {rel} (governed by {gov})")
            continue
        doc = json.loads(rc.read_text(encoding="utf-8"))
        sha = receipt_runner_sha(doc)
        if sha is None:
            note(False, f"receipt->candidate: {rel}", "live receipt carries no runner identity")
            continue
        n_checked += 1
        ok = sha == cand["runner_sha256"]
        note(ok, f"receipt->candidate: {rel}")
    note(True, "receipt coverage", f"{n_checked} live receipts checked")

    # 4. denominator coverage: 22 subentries + 2 games, all variants declared
    n_subs = sum(len(json.loads(p.read_text(encoding="utf-8"))["subentries"])
                 for p in (ROOT / "examples").glob("*/example.json"))
    note(n_subs == len(catalog["subentries"]) == 22, "denominator: 22 subentries",
         f"example.json={n_subs} catalog={len(catalog['subentries'])}")
    note(n_variants == cand.get("variant_count", n_variants), "variant denominator",
         f"{n_variants} declared variants")

    # 5. provenance locks untouched (still historical commits)
    for rel in sorted(PROVENANCE_LOCKS):
        p = ROOT / rel
        if p.exists():
            lock = json.loads(p.read_text(encoding="utf-8"))
            note(lock["engine"]["commit"] != cand["engine_commit"],
                 f"provenance kept: {rel}", lock["engine"]["commit"][:12])

    # 6. AG021 extended-M2 showcase (M2-10): a separate composition lock on the
    #    same candidate, its own delivered window runner, and a receipt that
    #    carries the contract + real-window evidence. It must NOT enter the
    #    Gallery denominator (12/22/47 above stay unchanged).
    sc = cand.get("showcase")
    if sc:
        sl = json.loads((ROOT / sc["lock"]).read_text(encoding="utf-8"))
        note(sl["engine"]["commit"] == cand["engine_commit"],
             f"showcase engine->candidate: {sc['lock']}", sl["engine"]["commit"][:12])
        note(sl["generator"]["sha256"] == cand["generator_sha256"],
             "showcase generator->candidate", sl["generator"]["sha256"][:12])
        lang = (sl["generator"].get("language_dependencies") or {}).get("auto-lang", "")
        lang = lang.strip().split()[0] if lang else ""
        note(lang == cand["auto_lang_commit"], "showcase language->candidate", lang[:12])
        note(sl["runner"]["sha256"] == sc.get("window_runner_sha256"),
             "showcase window runner pin", sl["runner"]["sha256"][:12])
        rc = json.loads((ROOT / sc["receipt"]).read_text(encoding="utf-8"))
        rc_engine = (rc.get("identity") or {}).get("engine_commit") or rc.get("engine_commit")
        note(rc_engine == cand["engine_commit"], "showcase receipt->candidate engine")
        note(receipt_runner_sha(rc) == sc.get("window_runner_sha256"),
             "showcase receipt->window runner", str(receipt_runner_sha(rc))[:12])
        cases = (rc.get("contract") or {}).get("cases") or {}
        note(bool(cases) and all(v == "ok" for v in cases.values()),
             "showcase M2-10 contract cases", f"{len(cases)} cases")
        note((rc.get("windows") or {}).get("ag021_harness", {}).get("passed") is True,
             "showcase real-window evidence")
        note((rc.get("windows") or {}).get("delivered_engine_entry") is not None,
             "showcase delivered-entry control recorded")

    report["passed"] = True
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"verify_m2_release --controls: PASS ({len(report['checks'])} checks), report {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
