#!/usr/bin/env python3
"""PLAN-025 M1 acceptance result gate (V-05).

Combines the structural/manifest gates with the showcase identity, the
de-slot change, the optional 50-process baseline and the optional human
native-gate report into one versioned result:

  {"schema": "ag-examples.m1-acceptance/1", "ready": bool, "checks": [...]}

`ready` is true only when every structural check passes AND a human native report
bound to the candidate window/engine (provenance sidecar) is supplied. posted/
offscreen evidence never substitutes for native. A single real DPI scale OR a
missing human observation note (length sanity only; per-item semantics are
recorded under DEBT-001) blocks by default; it is waived ONLY by a
`docs/plans/debts.md` marker with `owner=user ruling=<recorded>` naming the
matching debt. If no native report is supplied at all, ready stays false.

`--self-test` runs the internal negative controls on synthetic copies (wrong
window runner, missing contract case, native claim without a manual report,
single scale, 3-slot Pair) and exits 0 only when every mutation is rejected.

Usage:
  python tools/verify_m1_acceptance.py --candidate <cand.json> --out <dir>
      [--baseline <baseline.json>] [--native <manual-scale dir>]
      [--skip-gates] [--self-test]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "ag-examples.m1-acceptance/1"
CONTRACT_CASES = 8


def receipt_runner_sha(doc: dict) -> str | None:
    sha = doc.get("engine_runner_sha256")
    if isinstance(sha, str) and sha:
        return sha
    runner = doc.get("runner")
    if isinstance(runner, dict) and isinstance(runner.get("sha256"), str):
        return runner["sha256"]
    ident = doc.get("identity")
    if isinstance(ident, dict) and isinstance(ident.get("runner_sha256"), str):
        return ident["runner_sha256"]
    return None


def showcase_problems(cand: dict, lock: dict, receipt: dict) -> list[str]:
    p: list[str] = []
    window = cand.get("showcase", {}).get("window_runner_sha256")
    if (lock.get("runner") or {}).get("sha256") != window:
        p.append("showcase lock window runner != candidate window runner")
    if receipt_runner_sha(receipt) != window:
        p.append("showcase receipt runner != candidate window runner")
    ident = receipt.get("identity") or {}
    if ident.get("engine_commit") != cand.get("engine_commit"):
        p.append("showcase receipt engine != candidate engine")
    cases = (receipt.get("contract") or {}).get("cases") or {}
    if len(cases) != CONTRACT_CASES or any(v != "ok" for v in cases.values()):
        p.append(f"showcase contract cases incomplete: {len(cases)}/{CONTRACT_CASES}")
    win = (receipt.get("windows") or {}).get("ag021_harness") or {}
    if win.get("passed") is not True:
        p.append("showcase real-window probe not passed")
    channel = str((receipt.get("windows") or {}).get("os_channel", "")).lower()
    if not channel.startswith("posted"):
        p.append("showcase os_channel is not the posted channel (native claims need the manual gate)")
    if (receipt.get("windows") or {}).get("delivered_engine_entry") is None:
        p.append("showcase delivered-entry control missing")
    return p


def deslot_problems(root: Path) -> list[str]:
    p: list[str] = []
    src = (root / "showcases/ui-2d-3d/src/pair.at").read_text(encoding="utf-8")
    if "配对" in src:
        p.append("pair.at still carries the placeholder text slot")
    ui_path = root / "showcases/ui-2d-3d/generated/mixed-regions/ui.json"
    ui = json.loads(ui_path.read_text(encoding="utf-8"))
    defs = ui.get("defs") or {}
    if (defs.get("Pair") or {}).get("texts") != 2:
        p.append(f"Pair texts != 2 ({((defs.get('Pair') or {}).get('texts'))})")
    return p


def parse_waivers(path: Path | None) -> dict:
    """Owner-recorded waivers from docs/plans/debts.md marker lines:
    <!-- age-m1-waiver: DEBT-001,DEBT-002 owner=user ruling=2026-11-07 -->
    Each marker is validated independently; only markers with owner=user AND
    ruling=2026-11-07 contribute their ids. A forged marker never waives an
    id, and its presence is reported (invalid=True)."""
    info = {"ids": set(), "owner": "", "ruling": "", "present": False,
            "invalid": False, "markers": []}
    if path is None or not path.is_file():
        return info
    for line in path.read_text(encoding="utf-8").splitlines():
        if "age-m1-waiver:" not in line:
            continue
        info["present"] = True
        payload = line.split("age-m1-waiver:", 1)[1].replace("-->", "").strip()
        head = payload.split("owner=", 1)[0]
        ids = {x.strip() for x in head.replace(",", " ").split() if x.strip()}
        owner = payload.split("owner=", 1)[1].split()[0] if "owner=" in payload else ""
        ruling = payload.split("ruling=", 1)[1].split()[0] if "ruling=" in payload else ""
        info["markers"].append({"ids": ids, "owner": owner, "ruling": ruling})
        info["owner"], info["ruling"] = owner, ruling
        if owner == "user" and ruling == "2026-11-07":
            info["ids"].update(ids)
        else:
            info["invalid"] = True
    return info


def baseline_problems(b: dict, cand: dict) -> list[str]:
    p: list[str] = []
    if b.get("verdict") != "PASS":
        p.append(f"baseline verdict {b.get('verdict')!r}")
    if b.get("processes") != 50:
        p.append(f"baseline processes {b.get('processes')} != 50")
    if b.get("runner_sha256") != cand.get("runner_sha256"):
        p.append("baseline runner != candidate runner")
    if b.get("failures"):
        p.append(f"baseline failures present: {b.get('failures')[:2]}")
    scenes = b.get("scenes") or {}
    if len(scenes) < 5:
        p.append(f"baseline scenes {len(scenes)} < 5")
    for name, s in scenes.items():
        if s.get("runs") != 10 or s.get("passed") != 10:
            p.append(f"baseline scene {name}: {s.get('passed')}/{s.get('runs')} != 10/10")
        if not s.get("document_stable") or not s.get("capture_stable"):
            p.append(f"baseline scene {name}: document/capture not stable")
        if s.get("working_set_growth_ok") is False:
            p.append(f"baseline scene {name}: working-set growth")
    return p


def sha256_file(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def native_problems(report_dir: Path | None, waiver: set[str] | None = None,
                    cand: dict | None = None
                    ) -> tuple[list[str], list[str], list[str], str]:
    """Return (hard problems, pending reasons, waived reasons, detail)."""
    waiver = waiver or set()
    if report_dir is None:
        return [], ["H-07 pending: no human native report"], [], "absent"
    p = report_dir / "manual-native-gate.json"
    if not p.is_file():
        return [], ["H-07 pending: manual-native-gate.json missing"], [], "missing"
    d = json.loads(p.read_text(encoding="utf-8"))
    obs = d.get("observed") or {}
    problems: list[str] = []
    pending: list[str] = []
    waived: list[str] = []
    if d.get("auto_pass") is not False:
        problems.append("manual report must keep auto_pass=false")
    req = {"tabs": 2, "enters": 2, "clicks": 2, "focus_lost": 1,
           "cursor_left": 1, "resizes": 1}
    for k, v in req.items():
        if int(obs.get(k) or 0) < v:
            problems.append(f"native event missing: {k}>={v} (got {obs.get(k)})")
    # F-02: bind the human evidence to the candidate binaries.
    side = report_dir / "provenance.json"
    if cand is not None:
        if not side.is_file():
            problems.append("native provenance sidecar missing")
        else:
            s = json.loads(side.read_text(encoding="utf-8"))
            if s.get("window_sha256") != (cand.get("showcase") or {}).get("window_runner_sha256"):
                problems.append("native sidecar window sha != candidate window")
            if s.get("engine_commit") != cand.get("engine_commit"):
                problems.append("native sidecar engine commit != candidate engine")
            if s.get("manual_report_sha256") != sha256_file(p):
                problems.append("native sidecar manual report sha mismatch")
    scales = sorted({float(s) for s in (obs.get("scales") or [])})
    if len(scales) < 2:
        msg = f"single real DPI scale only: {scales}"
        if "DEBT-001" in waiver or "H-07" in waiver:
            waived.append(msg + " (waived by owner debt DEBT-001)")
        else:
            problems.append(msg)
    obs_note = report_dir / "observations.md"
    if not obs_note.is_file() or len(obs_note.read_text(encoding="utf-8").strip()) < 80:
        problems.append("human observation note missing or a bare template")
    return problems, pending, waived, f"scales={scales}"


def run(cmd: list[str], cwd: Path) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def self_test() -> int:
    cand = {"engine_commit": "e" * 40, "showcase": {"window_runner_sha256": "a" * 64}}
    lock_ok = {"runner": {"sha256": "a" * 64}}
    receipt_ok = {
        "identity": {"engine_commit": "e" * 40, "runner_sha256": "a" * 64},
        "contract": {"cases": {f"c{i}": "ok" for i in range(CONTRACT_CASES)}},
        "windows": {"ag021_harness": {"passed": True}, "delivered_engine_entry": "x",
                    "os_channel": "posted (WM injection)"},
    }
    if showcase_problems(cand, lock_ok, receipt_ok):
        print("self-test FAIL: valid showcase was rejected", showcase_problems(cand, lock_ok, receipt_ok))
        return 1
    mutations = 0
    bad_lock = {"runner": {"sha256": "b" * 64}}
    if not showcase_problems(cand, bad_lock, receipt_ok):
        print("self-test FAIL: wrong window runner accepted")
        return 1
    mutations += 1
    bad_cases = json.loads(json.dumps(receipt_ok))
    bad_cases["contract"]["cases"].pop("c0")
    if not showcase_problems(cand, lock_ok, bad_cases):
        print("self-test FAIL: missing contract case accepted")
        return 1
    mutations += 1
    bad_native_claim = json.loads(json.dumps(receipt_ok))
    bad_native_claim["windows"]["os_channel"] = "native SendInput + posted"
    if not showcase_problems(cand, lock_ok, bad_native_claim):
        print("self-test FAIL: posted run labelled native accepted")
        return 1
    mutations += 1
    bad_window = json.loads(json.dumps(receipt_ok))
    bad_window["windows"]["ag021_harness"]["passed"] = False
    if not showcase_problems(cand, lock_ok, bad_window):
        print("self-test FAIL: failed window probe accepted")
        return 1
    mutations += 1
    # Native evidence: single scale is only waived by a valid owner debt, and
    # the report must be bound to the candidate window/engine by a sidecar.
    import tempfile
    cand_full = {"engine_commit": "e" * 40, "runner_sha256": "r" * 64,
                 "showcase": {"window_runner_sha256": "a" * 64}}
    with tempfile.TemporaryDirectory() as td:
        nd = Path(td)
        (nd / "manual-native-gate.json").write_text(json.dumps({
            "auto_pass": False,
            "observed": {"tabs": 2, "enters": 2, "clicks": 2, "focus_lost": 1,
                          "cursor_left": 1, "resizes": 1, "scales": [2.0]}}), encoding="utf-8")
        (nd / "observations.md").write_text("x" * 120, encoding="utf-8")
        good_side = {"engine_commit": "e" * 40, "window_sha256": "a" * 64,
                     "manual_report_sha256": sha256_file(nd / "manual-native-gate.json")}
        (nd / "provenance.json").write_text(json.dumps(good_side), encoding="utf-8")
        probs, _, _, _ = native_problems(nd, set(), cand_full)
        if not any("single real DPI scale" in x for x in probs):
            print("self-test FAIL: single-scale native report accepted")
            return 1
        mutations += 1
        probs2, _, waived2, _ = native_problems(nd, {"DEBT-001"}, cand_full)
        if probs2 or not waived2:
            print("self-test FAIL: owner debt waiver not applied", probs2)
            return 1
        mutations += 1
        probs3, _, waived3, _ = native_problems(nd, {"DEBT-999"}, cand_full)
        if not probs3 or waived3:
            print("self-test FAIL: unrelated debt waived the native gate")
            return 1
        mutations += 1
        (nd / "provenance.json").write_text(
            json.dumps({**good_side, "window_sha256": "b" * 64}), encoding="utf-8")
        probs4, _, _, _ = native_problems(nd, set(), cand_full)
        if not any("sidecar window" in x for x in probs4):
            print("self-test FAIL: native evidence from another window accepted")
            return 1
        mutations += 1
        wpath = nd / "debts.md"
        wpath.write_text(
            "<!-- age-m1-waiver: DEBT-001 owner=work ruling=2026-11-07 -->\n",
            encoding="utf-8")
        info = parse_waivers(wpath)
        if info["owner"] == "user" or "DEBT-001" in info["ids"]:
            print("self-test FAIL: forged waiver owner accepted")
            return 1
        mutations += 1
        mixed = nd / "debts-mixed.md"
        mixed.write_text(
            "<!-- age-m1-waiver: DEBT-002 owner=user ruling=2026-11-07 -->\n"
            "<!-- age-m1-waiver: DEBT-001 owner=work ruling=2026-11-07 -->\n",
            encoding="utf-8")
        mi = parse_waivers(mixed)
        if ("DEBT-001" in mi["ids"] or "DEBT-002" not in mi["ids"]
                or not mi["invalid"]):
            print("self-test FAIL: mixed-marker waiver parsed incorrectly")
            return 1
        mutations += 1
    # Baseline must be bound to the candidate runner and carry 5x10 stable rows.
    base_ok = {"verdict": "PASS", "processes": 50, "runner_sha256": "r" * 64,
               "failures": [], "scenes": {f"scene{i}": {
                   "runs": 10, "passed": 10, "document_stable": True,
                   "capture_stable": True, "working_set_growth_ok": True}
                   for i in range(5)}}
    cand_b = {"runner_sha256": "r" * 64}
    if baseline_problems(base_ok, cand_b):
        print("self-test FAIL: valid baseline rejected", baseline_problems(base_ok, cand_b))
        return 1
    bad_b = json.loads(json.dumps(base_ok))
    bad_b["runner_sha256"] = "x" * 64
    if not baseline_problems(bad_b, cand_b):
        print("self-test FAIL: baseline from another runner accepted")
        return 1
    mutations += 1
    bad_b2 = json.loads(json.dumps(base_ok))
    bad_b2["scenes"]["scene0"]["passed"] = 9
    if not baseline_problems(bad_b2, cand_b):
        print("self-test FAIL: short baseline scenes accepted")
        return 1
    mutations += 1
    # de-slot mutation on a synthetic copy
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "showcases/ui-2d-3d"
        (base / "src").mkdir(parents=True)
        (base / "src/pair.at").write_text('text label { text: "配对" }', encoding="utf-8")
        (base / "generated/mixed-regions").mkdir(parents=True)
        (base / "generated/mixed-regions/ui.json").write_text(
            json.dumps({"defs": {"Pair": {"texts": 3}}}), encoding="utf-8")
        if not deslot_problems(Path(td)):
            print("self-test FAIL: placeholder/3-slot Pair accepted")
            return 1
        mutations += 1
    print(f"PASS verify_m1_acceptance --self-test ({mutations} mutations rejected)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--baseline", type=Path, default=None)
    ap.add_argument("--native", type=Path, default=None)
    ap.add_argument("--debts", type=Path, default=None,
                    help="docs/plans/debts.md carrying an age-m1-waiver marker")
    ap.add_argument("--skip-gates", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.candidate is None:
        ap.error("--candidate is required unless --self-test")
    out = (a.out or (Path("D:/autostack/plan-artifacts/plan-025/ag-examples") / "m1-acceptance")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    cand = json.loads(a.candidate.read_text(encoding="utf-8"))
    checks: list[dict] = []
    pending: list[str] = []

    def check(name: str, ok: bool, detail: str = "", blocking: bool = True):
        checks.append({"name": name, "ok": ok, "detail": detail, "blocking": blocking})
        if not ok and blocking:
            pending.append(name)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))

    if not a.skip_gates:
        rc, text = run([sys.executable, "tools/gallery.py", "validate", "--all"], ROOT)
        check("gallery validate --all", rc == 0, text.strip().splitlines()[-1] if text else "")
        rc, text = run([sys.executable, "tools/verify_m2_release.py", "--controls",
                        "--manifest", str(a.candidate),
                        "--out", str(out / "manifest-report.json")], ROOT)
        report = out / "manifest-report.json"
        n = 0
        if report.is_file():
            n = len(json.loads(report.read_text(encoding="utf-8")).get("checks") or [])
        check("verify_m2_release --controls", rc == 0 and n >= 80, f"{n} checks")

    lock_path = ROOT / cand["showcase"]["lock"]
    receipt_path = ROOT / cand["showcase"]["receipt"]
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    problems = showcase_problems(cand, lock, receipt)
    check("showcase identity/contract/window", not problems, "; ".join(problems))
    problems = deslot_problems(ROOT)
    check("showcase de-slot (Pair 2 slots)", not problems, "; ".join(problems))

    if a.baseline:
        b = json.loads(a.baseline.read_text(encoding="utf-8"))
        problems = baseline_problems(b, cand)
        check("50-process baseline", not problems,
              "; ".join(problems) or f"{b.get('processes')} processes, {b.get('verdict')}")
    else:
        check("50-process baseline", False, "not supplied", blocking=False)
        pending.append("baseline evidence not supplied")

    waive = parse_waivers(a.debts)
    if waive["present"] and not waive["ids"]:
        check("debts waiver validity", False,
              f"owner={waive['owner']!r} ruling={waive['ruling']!r} "
              "(must be owner=user ruling=2026-11-07)")
    elif waive["invalid"]:
        check("debts waiver validity", False,
              "a marker lacks owner=user ruling=2026-11-07; its ids are not waived")
    waiver = set(waive["ids"])
    native_probs, native_pending, native_waived, detail = native_problems(
        a.native, waiver, cand)
    check("native OS gate (real events; second scale unless owner-waived)",
          not native_probs and not native_pending,
          "; ".join(native_probs + native_pending + native_waived) or detail)
    pending.extend(native_pending)

    ready = all(c["ok"] for c in checks if c["blocking"]) and not pending
    result = {"schema": SCHEMA, "ready": ready, "candidate": cand.get("engine_commit"),
              "checks": checks, "pending": sorted(set(pending)),
              "waived": sorted(set(native_waived)),
              "debts": sorted(waive["ids"])}
    (out / "m1-acceptance.json").write_text(
        json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"M1 acceptance: ready={ready}; report {out / 'm1-acceptance.json'}")
    for x in sorted(set(pending)):
        print("  pending:", x)
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
