#!/usr/bin/env python3
"""verify_age_m1_editor_native — PLAN-027 DEBT-002 native-stage bundle checker.

Validates one real-OS editor session bundle produced per
checks/node_editor_tutorials/native-stages.md:

    python tools/verify_age_m1_editor_native.py --bundle <session-dir> \
        --out <explicit-report.json>
    python tools/verify_age_m1_editor_native.py --controls --out <dir>

The checker only judges recorded evidence; it never upgrades a posted/
synthetic channel to native and never trusts an auto_pass-style field.
`--controls` exercises checker sensitivity on synthetic bundles only and
never records a real stage PASS.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import sys

SCHEMA = "ag-examples.editor-native-bundle/1"
EVIDENCE_SCHEMA = "autographics.m1-native-evidence/1"
BASELINE_SHA = {
    "g04-2d": "145619962d43c9f420f50b594f2f168bd70fc770aaccff2b02b91c2f2b849bab",
    "g04-3d": "7293568829fe7f26a3d5f1c23a88c71388c8e6c74abc8fb327563865f7e57585",
}
REQUIRED_STAGES = {
    "g04-2d": [f"p{i}" for i in range(20)] + ["e1", "e2", "e3", "e4"],
    "g04-3d": [f"p{i}" for i in range(34)] + ["e1"],
}
NUMERIC_CHECKS = {
    # stage -> (kind, key, expected, tolerance)
    "g04-2d": {
        "p4": ("pixel_delta", "circle", (40.0, 20.0), 3.0),
        "p5": ("panel", "zoom2d", 1.100, 0.001),
        "p8": ("world", "circle_translation", (-35.0, 10.0), 1.2),
        "p12": ("panel", "zoom2d", 6.080, 0.01),
        "p17": ("panel", "zoom2d", 6.080, 0.01),
        "p19": ("panel", "zoom2d", 1.000, 0.001),
        "e1": ("scene_field", "row3.translation", (-35.0, 10.0), 0.05),
    },
    "g04-3d": {
        "p22": ("panel", "mode3d", "Perspective", None),
        "e1": ("scene_field", "row1.translation_x_snapped", None, 0.05),
    },
}


def sha_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))


class Report:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, check: str, ok: bool, detail: str) -> bool:
        self.rows.append({"check": check, "ok": ok, "detail": detail})
        return ok

    def passed(self) -> bool:
        return all(r["ok"] for r in self.rows)

    def value(self) -> dict:
        return {
            "schema": SCHEMA,
            "passed": self.passed(),
            "checks": self.rows,
            "failed": [r["check"] for r in self.rows if not r["ok"]],
        }


# ---------------------------------------------------------------- refusals
def check_manifest(rep: Report, bundle: pathlib.Path, man: dict) -> bool:
    ok = True
    ok &= rep.add("manifest.run_id", bool(man.get("run_id")), "run_id present")
    cand = man.get("candidate") or {}
    for field in ("engine_commit", "runner_sha256", "auto_lang", "sdk", "platform"):
        ok &= rep.add(f"manifest.candidate.{field}", bool(cand.get(field)),
                      "candidate identity complete")
    win = man.get("window") or {}
    scale = win.get("scale_factor") or 0
    logical = win.get("logical") or [0, 0]
    physical = win.get("physical") or [0, 0]
    ok &= rep.add("manifest.window", scale > 0 and logical[0] > 0
                  and abs(physical[0] - logical[0] * scale) < 2
                  and abs(physical[1] - logical[1] * scale) < 2,
                  f"real window binding scale={scale}")
    ok &= rep.add("manifest.authorization", bool((man.get("authorization") or {}).get("grant")),
                  "targeted input authorization recorded")
    projects = man.get("projects") or {}
    for sub in BASELINE_SHA:
        proj = projects.get(sub) or {}
        ok &= rep.add(f"manifest.projects.{sub}.sha", proj.get("scene_sha256") == BASELINE_SHA[sub],
                      "opened product copy is byte-identical to the delivered baseline")
    return ok


def check_evidence_record(rep: Report, bundle: pathlib.Path, man: dict, sub: str) -> dict | None:
    path = bundle / sub / "evidence-record.json"
    if not rep.add(f"{sub}.evidence-record.exists", path.exists(), str(path)):
        return None
    rec = load_json(path)
    rep.add(f"{sub}.evidence-record.schema", rec.get("schema") == EVIDENCE_SCHEMA,
            "UI071 state-record schema")
    rep.add(f"{sub}.evidence-record.mode", rec.get("mode") == "state-record",
            "binding tier (never native-pass by itself)")
    rep.add(f"{sub}.evidence-record.auto_pass_false", rec.get("auto_pass") is False,
            "auto_pass must be false (a true value is a forged record)")
    rep.add(f"{sub}.evidence-record.no_failure", not (rec.get("failure") or {}).get("reason"),
            "recorded failure would be a swallowed session error")
    status = (rec.get("status") or {})
    rep.add(f"{sub}.evidence-record.status", status.get("state") in (None, "pending", "pass"),
            f"record status={status.get('state')}")
    proj = (rec.get("project") or {})
    bind = proj.get("bindings") or {}
    rep.add(f"{sub}.evidence-record.project_binding",
            bool(bind.get("open_path")) and bool(bind.get("document_sha256")),
            "open path + exit document sha bound")
    cand = (rec.get("candidate") or {})
    runner = (cand.get("runner") or {})
    rep.add(f"{sub}.evidence-record.runner_sha",
            runner.get("runner_sha256") == (man.get("candidate") or {}).get("runner_sha256"),
            "exit record runner sha == session manifest candidate")
    win = (rec.get("window") or {})
    mwin = man.get("window") or {}
    rep.add(f"{sub}.evidence-record.window",
            abs((win.get("scale_factor") or 0) - (mwin.get("scale_factor") or -1)) < 1e-9,
            "same real window scale as manifest")
    return rec


def check_observations(rep: Report, bundle: pathlib.Path, sub: str) -> dict:
    path = bundle / sub / "observations.json"
    if not rep.add(f"{sub}.observations.exists", path.exists(), str(path)):
        return {}
    obs = load_json(path)
    stages = obs.get("stages") or {}
    required = REQUIRED_STAGES[sub]
    ids = list(stages.keys())
    rep.add(f"{sub}.stages.complete",
            all(s in stages for s in required),
            f"required {len(required)} stages; missing "
            f"{[s for s in required if s not in stages]}")
    extra = [s for s in ids if s not in required]
    rep.add(f"{sub}.stages.no_unknown", not extra, f"unknown stage ids {extra}")
    rep.add(f"{sub}.stages.no_duplicate", len(ids) == len(set(ids)), "no duplicate stage rows")
    for s in required:
        row = stages.get(s)
        if not isinstance(row, dict):
            continue
        where = f"{sub}.{s}"
        rep.add(f"{where}.expected", bool(row.get("expected")), "independent expected recorded")
        rep.add(f"{where}.actual", row.get("actual") not in (None, "", {}, []),
                "actual value recorded")
        rep.add(f"{where}.observer", bool(row.get("observer")), "observer recorded")
        rep.add(f"{where}.channel", row.get("channel") == "native-os",
                f"channel={row.get('channel')!r} (posted/synthetic never passes)")
        for shot, rel in (row.get("shots") or {}).items():
            p = bundle / sub / str(rel)
            rep.add(f"{where}.shot.{shot}", p.exists() and p.stat().st_size > 0,
                    "screenshot present")
    return stages


def check_trace(rep: Report, bundle: pathlib.Path, sub: str, stages: dict) -> int:
    path = bundle / sub / "trace.jsonl"
    if not rep.add(f"{sub}.trace.exists", path.exists(), str(path)):
        return 0
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))
    rep.add(f"{sub}.trace.nonempty", bool(entries), f"{len(entries)} real input actions")
    bad = [e for e in entries if e.get("channel") != "native-os"]
    rep.add(f"{sub}.trace.channel", not bad,
            f"{len(bad)} non-native entries (posted/synthetic refused)")
    covered = {e.get("stage") for e in entries}
    missing = [s for s in REQUIRED_STAGES[sub] if s not in covered]
    rep.add(f"{sub}.trace.covers_stages", not missing, f"stages without trace entries {missing}")
    order = [REQUIRED_STAGES[sub].index(e.get("stage")) for e in entries
             if e.get("stage") in REQUIRED_STAGES[sub]]
    rep.add(f"{sub}.trace.order", order == sorted(order), "stage execution not reordered")
    kinds = {e.get("kind") for e in entries}
    rep.add(f"{sub}.trace.families", "wheel" in kinds and "key" in kinds and "mouse" in kinds,
            f"input families seen: {sorted(k for k in kinds if k)}")
    if stages:
        orphan = [s for s in covered
                  if s in REQUIRED_STAGES[sub] and s not in stages]
        rep.add(f"{sub}.trace.observed", not orphan, f"traced but unobserved stages {orphan}")
    return len(entries)


def check_numeric(rep: Report, sub: str, stages: dict) -> None:
    for stage, (kind, key, expected, tol) in NUMERIC_CHECKS[sub].items():
        row = stages.get(stage) or {}
        actual = (row.get("actual") or {}) if isinstance(row.get("actual"), dict) else {}
        where = f"{sub}.{stage}.value"
        if kind == "panel":
            got = actual.get(key)
            ok = isinstance(got, (int, float, str)) and str(got) != "" and (
                tol is None and str(got) == expected
                or tol is not None and abs(float(got) - expected) <= tol)
            rep.add(where, ok, f"{key} expected {expected} got {got!r}")
        elif kind == "pixel_delta":
            got = actual.get(key) or {}
            dx, dy = got.get("dx"), got.get("dy")
            ok = dx is not None and dy is not None and abs(dx - expected[0]) <= tol \
                and abs(dy - expected[1]) <= tol
            rep.add(where, ok, f"{key} delta expected ~{expected} got ({dx},{dy})")
        elif kind == "world":
            got = actual.get(key)
            ok = isinstance(got, (list, tuple)) and len(got) == 2 \
                and all(isinstance(v, (int, float)) for v in got) \
                and abs(got[0] - expected[0]) <= tol and abs(got[1] - expected[1]) <= tol
            rep.add(where, ok, f"{key} expected {expected}±{tol} got {got}")
        elif kind == "scene_field":
            got = actual.get(key)
            rep.add(where, got is not None and got != "",
                    f"{key} must carry the parsed artifact value (got {got!r}); "
                    f"expected bound {expected!r}")


def check_artifacts(rep: Report, bundle: pathlib.Path, sub: str, rec: dict | None,
                    man: dict) -> None:
    saves = bundle / sub / "saves"
    rep.add(f"{sub}.saves.dir", saves.is_dir() and any(saves.iterdir()),
            "session save artifacts present")
    baseline_ref = bundle / sub / "baseline-scene.agscene"
    if baseline_ref.exists() and sha_file(baseline_ref) != BASELINE_SHA[sub]:
        rep.add(f"{sub}.baseline_unchanged", False,
                "session baseline copy drifted from the delivered product bytes")
    else:
        rep.add(f"{sub}.baseline_unchanged", True,
                "no baseline copy or byte-identical")
    proj = (man.get("projects") or {}).get(sub) or {}
    expected = proj.get("expected_exit_document_sha256")
    if rec:
        bind = ((rec.get("project") or {}).get("bindings")) or {}
        exit_sha = bind.get("document_sha256")
        rep.add(f"{sub}.exit_document_identity", exit_sha == expected,
                f"exit document hash {str(exit_sha)[:16]} vs declared expected "
                f"{str(expected)[:16]} (app content hash, calibrated on the opened file)")
    else:
        rep.add(f"{sub}.exit_document_identity", False, "no evidence record")
    reopen_path = bundle / sub / "evidence-record-reopen.json"
    expected_reopen = proj.get("expected_reopen_document_sha256")
    if expected_reopen:
        if not rep.add(f"{sub}.reopen_record.exists", reopen_path.exists(),
                       str(reopen_path)):
            return
        rrec = load_json(reopen_path)
        rbind = ((rrec.get("project") or {}).get("bindings")) or {}
        rep.add(f"{sub}.reopen_document_identity",
                rbind.get("document_sha256") == expected_reopen,
                "reopened-session exit hash == declared expected")
        rep.add(f"{sub}.reopen_auto_pass_false", rrec.get("auto_pass") is False,
                "reopen record auto_pass false")


def check_report(rep: Report, bundle: pathlib.Path, sub: str) -> None:
    path = bundle / sub / "report.json"
    if not rep.add(f"{sub}.report.exists", path.exists(), str(path)):
        return
    rpt = load_json(path)
    rep.add(f"{sub}.report.error_null", rpt.get("error") is None,
            f"runner error={rpt.get('error')!r} (timeout/failure is not a PASS)")
    probe_like = any(rpt.get(k) for k in
                     ("probe", "interaction_check", "viewport2d_check", "viewport3d_check",
                      "spatial_check", "character_check", "play_check", "asset_check",
                      "hierarchy_check"))
    rep.add(f"{sub}.report.no_probe_substitution", not probe_like,
            "posted-tier probe runs are expected sources only, never the native session")
    rep.add(f"{sub}.report.runner_sha",
            rpt.get("runner_sha256") == (load_json(bundle / "manifest.json")
                                         .get("candidate") or {}).get("runner_sha256"),
            "report runner sha bound to candidate")


# ---------------------------------------------------------------- controls
def png_bytes() -> bytes:
    return bytes([0x89]) + b"PNG" + bytes([13,10,26,10]) + b"0" * 64


def build_synthetic(bundle: pathlib.Path, sub: str) -> None:
    """One synthetic session for project `sub` under bundle/<sub>/."""
    session = bundle / sub
    (session / "shots").mkdir(parents=True)
    (session / "saves").mkdir(parents=True)
    stages = {}
    trace = []
    for s in REQUIRED_STAGES[sub]:
        num = NUMERIC_CHECKS.get(sub, {}).get(s)
        actual = {"note": "synthetic"}
        if num:
            kind, key, expected, _tol = num
            if kind == "panel":
                actual = {"note": "synthetic", key: expected}
            elif kind == "pixel_delta":
                actual = {"note": "synthetic", key: {"dx": expected[0], "dy": expected[1]}}
            elif kind == "world":
                actual = {"note": "synthetic", key: list(expected)}
            elif kind == "scene_field":
                actual = {"note": "synthetic", key: "synthetic-parsed-value"}
        stages[s] = {
            "expected": {"source": "original-probe-contract"},
            "actual": actual,
            "observer": "controls",
            "channel": "native-os",
            "shots": {"before": f"shots/{s}-before.png", "after": f"shots/{s}-after.png"},
        }
        for shot in ("before", "after"):
            (session / "shots" / f"{s}-{shot}.png").write_bytes(png_bytes())
        trace.append({"ts": 0, "stage": s, "action": "synthetic", "kind": "mouse",
                      "channel": "native-os"})
    trace[2]["kind"] = "wheel"
    trace[3]["kind"] = "key"
    (session / "trace.jsonl").write_text(
        chr(10).join(json.dumps(e) for e in trace) + chr(10), encoding="utf-8")
    (session / "observations.json").write_text(
        json.dumps({"stages": stages}), encoding="utf-8")
    rec = {
        "schema": EVIDENCE_SCHEMA, "host": "authoring-editor", "mode": "state-record",
        "auto_pass": False, "failure": {}, "status": {"state": "pending"},
        "project": {"bindings": {"open_path": str(session / "saves" / "open.agscene"),
                                 "document_sha256": "f" * 64}},
        "candidate": {"runner": {"runner_sha256": "e" * 64}},
        "window": {"scale_factor": 2.0},
    }
    (session / "evidence-record.json").write_text(json.dumps(rec), encoding="utf-8")
    (session / "report.json").write_text(json.dumps(
        {"error": None, "probe": False, "runner_sha256": "e" * 64}), encoding="utf-8")
    (session / "saves" / "open.agscene").write_bytes(b"{}")
    rec["project"]["bindings"]["document_sha256"] = sha_file(
        session / "saves" / "open.agscene")
    (session / "evidence-record.json").write_text(json.dumps(rec), encoding="utf-8")
    (session / "evidence-record-reopen.json").write_text(json.dumps(rec), encoding="utf-8")
    man_path = bundle / "manifest.json"
    if man_path.exists():
        man = json.loads(man_path.read_text(encoding="utf-8"))
    else:
        man = {"run_id": f"controls-{sub}",
               "candidate": {"engine_commit": "c" * 40, "runner_sha256": "e" * 64,
                             "auto_lang": "l" * 40, "sdk": "681",
                             "platform": "windows-x64"},
               "window": {"scale_factor": 2.0, "logical": [1200, 800],
                          "physical": [2400, 1600]},
               "authorization": {"grant": "synthetic controls window"},
               "projects": {}}
    man["projects"][sub] = {"scene_sha256": BASELINE_SHA[sub],
                            "expected_exit_document_sha256": sha_file(
                                session / "saves" / "open.agscene"),
                            "expected_reopen_document_sha256": sha_file(
                                session / "saves" / "open.agscene")}
    man_path.write_text(json.dumps(man), encoding="utf-8")


def mutate(bundle: pathlib.Path, sub: str, cls: str) -> None:
    obs_path = bundle / sub / "observations.json"
    obs = load_json(obs_path)
    stages = obs["stages"]
    rec = load_json(bundle / sub / "evidence-record.json")
    if cls == "drop-stage":
        stages.pop(REQUIRED_STAGES[sub][-1])
    elif cls == "reorder":
        tr_path = bundle / sub / "trace.jsonl"
        tr = [json.loads(x) for x in tr_path.read_text(encoding="utf-8").splitlines() if x]
        a, b = tr[2], tr[5]
        a["stage"], b["stage"] = b["stage"], a["stage"]
        tr_path.write_text(chr(10).join(json.dumps(e) for e in tr) + chr(10),
                           encoding="utf-8")
        return
    elif cls == "posted-fake":
        stages[REQUIRED_STAGES[sub][3]]["channel"] = "posted"
    elif cls == "wrong-value":
        target = next(s for s in REQUIRED_STAGES[sub] if s in NUMERIC_CHECKS[sub])
        stages[target]["actual"] = {"note": "synthetic", "zoom2d": 9.999}
    elif cls == "auto-pass-true":
        rec["auto_pass"] = True
    elif cls == "missing-observer":
        stages[REQUIRED_STAGES[sub][2]]["observer"] = ""
    elif cls == "missing-shot":
        (bundle / sub / "shots" / f"{REQUIRED_STAGES[sub][1]}-after.png").unlink()
    elif cls == "truncated":
        stages.pop(REQUIRED_STAGES[sub][0])
    elif cls == "failure-swallowed":
        rec["failure"] = {"reason": "viewport2d phase 5 timeout"}
    elif cls == "probe-substitution":
        rpt = load_json(bundle / sub / "report.json")
        rpt["probe"] = True
        (bundle / sub / "report.json").write_text(json.dumps(rpt), encoding="utf-8")
        return
    elif cls == "wrong-exit-sha":
        rec["project"]["bindings"]["document_sha256"] = "0" * 64
    else:
        raise SystemExit(f"unknown control class {cls}")
    obs_path.write_text(json.dumps(obs), encoding="utf-8")
    (bundle / sub / "evidence-record.json").write_text(json.dumps(rec), encoding="utf-8")


def verify_bundle(rep: Report, bundle: pathlib.Path) -> bool:
    man_path = bundle / "manifest.json"
    if not rep.add("bundle.manifest", man_path.exists(), str(man_path)):
        return False
    man = load_json(man_path)
    ok = check_manifest(rep, bundle, man)
    for sub in BASELINE_SHA:
        if sub not in (man.get("projects") or {}):
            rep.add(f"bundle.session.{sub}", False, "session missing")
            continue
        rec = check_evidence_record(rep, bundle, man, sub)
        stages = check_observations(rep, bundle, sub)
        check_trace(rep, bundle, sub, stages)
        check_numeric(rep, sub, stages)
        check_artifacts(rep, bundle, sub, rec, man)
        check_report(rep, bundle, sub)
    return ok


def run_controls(out: pathlib.Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    root = out / "controls"
    if root.exists():
        shutil.rmtree(root)

    def fresh() -> pathlib.Path:
        b = root / f"bundle-{len(rows):03d}"
        for sub in BASELINE_SHA:
            build_synthetic(b, sub)
        return b

    rows = []
    failed = False
    good = fresh()
    rep = Report()
    verify_bundle(rep, good)
    rows.append({"class": "valid", "ok": rep.passed(),
                 "failed": rep.value()["failed"]})
    failed |= not rep.passed()
    for sub in BASELINE_SHA:
        for cls in ("drop-stage", "reorder", "posted-fake", "wrong-value", "auto-pass-true",
                    "missing-observer", "missing-shot", "truncated", "failure-swallowed",
                    "probe-substitution", "wrong-exit-sha"):
            b = fresh()
            mutate(b, sub, cls)
            rep = Report()
            verify_bundle(rep, b)
            rejected = not rep.passed()
            rows.append({"class": f"{sub}:{cls}", "ok": rejected,
                         "failed": rep.value()["failed"]})
            failed |= not rejected
    (out / "controls-report.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    for row in rows:
        print(f"  {'PASS' if row['ok'] else 'RED*'} {row['class']}"
              + ("" if row["ok"] else f" -> not rejected: {row['failed']}"))
    print(f"verify_age_m1_editor_native --controls: "
          f"{'PASS' if not failed else 'FAIL'} ({len(rows)} rows)")
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=pathlib.Path,
                    help="real session bundle directory (mutually exclusive with --controls)")
    ap.add_argument("--controls", action="store_true",
                    help="synthetic sensitivity controls only")
    ap.add_argument("--out", type=pathlib.Path, required=True,
                    help="explicit report output path")
    args = ap.parse_args()
    if args.controls:
        if args.bundle:
            ap.error("--controls does not consume a bundle")
        return run_controls(args.out)
    if not args.bundle:
        ap.error("one of --bundle / --controls is required")
    rep = Report()
    verify_bundle(rep, args.bundle)
    value = rep.value()
    value["bundle"] = str(args.bundle.resolve())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(value, indent=1), encoding="utf-8")
    for row in value["failed"]:
        print(f"  RED {row}")
    print(f"verify_age_m1_editor_native --bundle {args.bundle}: "
          f"{'PASS' if value['passed'] else 'FAIL'} ({len(value['checks'])} checks)")
    return 0 if value["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
