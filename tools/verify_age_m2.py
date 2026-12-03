#!/usr/bin/env python3
"""PLAN-031 thin M2 joint acceptance receiver & mutation controls (age.m2.acceptance/1).

Preserves M1 `tools/verify_m1_acceptance.py` (/1 and /2) completely untouched.
Independently builds the required gate set (9 core work gates + 4x3 EXT gates +
M2-REVIEW + M2-DELIVERY), validates candidate identity, ABI/source/channel
provenance, and distinguishes `candidate_ready` (work gates) from
`milestone_ready` (requires external T-07 review credential + T-08..10 delivery).

Usage:
  python tools/verify_age_m2.py --candidate <cand.json> [--controls] --out <dir>
"""
from __future__ import annotations

import argparse
import copy
import json
import time
from pathlib import Path

SCHEMA = "age.m2.acceptance/1"
MAX_CASE_SECS = 10.0

CORE_WORK_GATES = (
    "M2-BASE",
    "M2-E",
    "M2-UI-FULL",
    "M2-AGE-SYNTAX",
    "M2-G2",
    "M2-G3",
    "M2-F",
    "M2-OS-REAL",
    "M2-JOINT",
)
EXT_CAPS = ("MAP", "ASSET", "PBR", "CLIP")
BACKENDS = ("av", "ac", "a2r")
CLOSEOUT_GATES = ("M2-REVIEW", "M2-DELIVERY")
FORBIDDEN_PASS_STATUSES = {"NOT_RUN", "UNKNOWN", "WAIVER", "PENDING", "SKIP", "TIMEOUT", "FAIL", "BLOCKED"}


def required_ext_keys() -> list[str]:
    return [f"M2-EXT-{cap}/{be}" for cap in EXT_CAPS for be in BACKENDS]


def evaluate_candidate(cand: dict) -> dict:
    errors: list[str] = []
    if cand.get("schema") != "ag-examples.m2-candidate/1":
        errors.append(f"invalid candidate schema: {cand.get('schema')!r}")

    cand_id = cand.get("candidate_id")
    if not isinstance(cand_id, str) or not cand_id:
        errors.append("missing candidate_id")

    gates = cand.get("gates")
    if not isinstance(gates, dict):
        return {
            "schema": SCHEMA,
            "candidate_id": cand_id,
            "candidate_ready": False,
            "milestone_ready": False,
            "errors": errors + ["missing gates dict"],
            "gate_results": {},
        }

    gate_results: dict[str, str] = {}
    work_keys = list(CORE_WORK_GATES) + required_ext_keys()

    for key in work_keys:
        entry = gates.get(key)
        if not isinstance(entry, dict):
            errors.append(f"{key}: missing gate entry")
            gate_results[key] = "MISSING"
            continue

        status = str(entry.get("status", "UNKNOWN")).upper()
        if status != "PASS" or status in FORBIDDEN_PASS_STATUSES:
            errors.append(f"{key}: status={status} (only PASS accepted)")
            gate_results[key] = status
            continue

        if entry.get("candidate_id") != cand_id:
            errors.append(f"{key}: candidate_id mismatch ({entry.get('candidate_id')!r} != {cand_id!r})")
            gate_results[key] = "CANDIDATE_MISMATCH"
            continue

        if entry.get("waiver") or entry.get("os_channel") == "posted":
            reason = "waiver forbidden" if entry.get("waiver") else "posted cannot substitute for native"
            errors.append(f"{key}: {reason}")
            gate_results[key] = "INVALID_CHANNEL_OR_WAIVER"
            continue

        if key.startswith("M2-EXT-"):
            _, be = key.split("/", 1)
            cap = key.split("-")[2].split("/")[0]
            want_if = f"IF-AGE-GFX-{be.upper()}/{cap}"
            if entry.get("interface_id") != want_if:
                errors.append(f"{key}: interface_id {entry.get('interface_id')!r} != {want_if!r}")
                gate_results[key] = "INTERFACE_MISMATCH"
                continue
            if be == "ac" and (entry.get("abi") != "ac.mod/1" or entry.get("uses_av_guest") is True):
                errors.append(f"{key}: AC gate must use ac.mod/1 without AV guest fallback")
                gate_results[key] = "ABI_MISMATCH"
                continue
            if be == "a2r" and (entry.get("abi") != "a2r.mod/1" or entry.get("rustc_compiled") is not True):
                errors.append(f"{key}: A2R gate must use a2r.mod/1 with rustc_compiled=true")
                gate_results[key] = "A2R_NOT_COMPILED"
                continue

        if key in ("M2-G2", "M2-G3", "M2-JOINT"):
            if set(entry.get("backends", [])) != set(BACKENDS):
                errors.append(f"{key}: requires all 3 backends {list(BACKENDS)}")
                gate_results[key] = "MISSING_BACKEND"
                continue

        gate_results[key] = "PASS"

    work_errors = list(errors)
    candidate_ready = len(work_errors) == 0 and all(gate_results.get(k) == "PASS" for k in work_keys)

    # Closeout gates (T-07 review & T-08..10 delivery)
    for key in CLOSEOUT_GATES:
        entry = gates.get(key)
        if not isinstance(entry, dict):
            errors.append(f"{key}: missing gate entry")
            gate_results[key] = "MISSING"
            continue
        status = str(entry.get("status", "PENDING")).upper()
        if status != "PASS":
            errors.append(f"{key}: status={status}")
            gate_results[key] = status
            continue
        if entry.get("candidate_id") != cand_id:
            errors.append(f"{key}: candidate_id mismatch")
            gate_results[key] = "CANDIDATE_MISMATCH"
            continue
        if key == "M2-REVIEW":
            if entry.get("self_reported") is True or not entry.get("reviewer_context"):
                errors.append("M2-REVIEW: requires external independent reviewer_context (not self_reported)")
                gate_results[key] = "INVALID_REVIEWER"
                continue
        if key == "M2-DELIVERY":
            if not entry.get("landed_commit") or not entry.get("archived_plan"):
                errors.append("M2-DELIVERY: requires landed_commit and archived_plan")
                gate_results[key] = "INCOMPLETE_DELIVERY"
                continue
        gate_results[key] = "PASS"

    milestone_ready = (
        candidate_ready
        and gate_results.get("M2-REVIEW") == "PASS"
        and gate_results.get("M2-DELIVERY") == "PASS"
        and len(errors) == 0
    )

    return {
        "schema": SCHEMA,
        "candidate_id": cand_id,
        "candidate_ready": candidate_ready,
        "milestone_ready": milestone_ready,
        "work_gates_passed": sum(1 for k in work_keys if gate_results.get(k) == "PASS"),
        "work_gates_total": len(work_keys),
        "errors": errors,
        "gate_results": gate_results,
    }


def make_synthetic_valid_candidate() -> dict:
    cid = "cand-synthetic-valid-001"
    gates = {}
    for k in CORE_WORK_GATES:
        g = {"status": "PASS", "candidate_id": cid, "os_channel": "native"}
        if k in ("M2-G2", "M2-G3", "M2-JOINT"):
            g["backends"] = ["av", "ac", "a2r"]
        gates[k] = g
    for cap in EXT_CAPS:
        for be in BACKENDS:
            g = {
                "status": "PASS",
                "candidate_id": cid,
                "interface_id": f"IF-AGE-GFX-{be.upper()}/{cap}",
            }
            if be == "ac":
                g["abi"] = "ac.mod/1"
                g["uses_av_guest"] = False
            elif be == "a2r":
                g["abi"] = "a2r.mod/1"
                g["rustc_compiled"] = True
            gates[f"M2-EXT-{cap}/{be}"] = g
    gates["M2-REVIEW"] = {
        "status": "PASS",
        "candidate_id": cid,
        "reviewer_context": "independent-subagent-test",
        "self_reported": False,
    }
    gates["M2-DELIVERY"] = {
        "status": "PASS",
        "candidate_id": cid,
        "landed_commit": "00000000",
        "archived_plan": "docs/plans/archived/031-age-m2-joint-acceptance-and-signoff.md",
    }
    return {"schema": "ag-examples.m2-candidate/1", "candidate_id": cid, "gates": gates}


def run_controls() -> list[dict]:
    base = make_synthetic_valid_candidate()
    results = []

    def check_ctrl(name: str, mutator, expect_cand: bool, expect_mile: bool) -> None:
        t0 = time.perf_counter()
        c = copy.deepcopy(base)
        mutator(c)
        res = evaluate_candidate(c)
        dt = round(time.perf_counter() - t0, 4)
        if dt > MAX_CASE_SECS:
            raise AssertionError(f"control {name} exceeded {MAX_CASE_SECS}s: {dt}s")
        assert res["candidate_ready"] is expect_cand, f"{name}: candidate_ready={res['candidate_ready']}, errors={res['errors']}"
        assert res["milestone_ready"] is expect_mile, f"{name}: milestone_ready={res['milestone_ready']}, errors={res['errors']}"
        results.append({"case": name, "elapsed_s": dt, "ok": True})

    check_ctrl("ctrl_delete_g2", lambda c: c["gates"].pop("M2-G2"), False, False)
    check_ctrl("ctrl_delete_g3", lambda c: c["gates"].pop("M2-G3"), False, False)
    check_ctrl("ctrl_delete_os", lambda c: c["gates"].pop("M2-OS-REAL"), False, False)
    check_ctrl("ctrl_delete_ext_cap", lambda c: c["gates"].pop("M2-EXT-PBR/a2r"), False, False)
    check_ctrl("ctrl_wrong_candidate", lambda c: c["gates"]["M2-JOINT"].update({"candidate_id": "stale"}), False, False)
    check_ctrl("ctrl_av_for_ac", lambda c: c["gates"]["M2-EXT-MAP/ac"].update({"abi": "av.mod/1", "uses_av_guest": True}), False, False)
    check_ctrl("ctrl_a2r_emit_only", lambda c: c["gates"]["M2-EXT-CLIP/a2r"].update({"rustc_compiled": False}), False, False)
    check_ctrl("ctrl_posted_for_native", lambda c: c["gates"]["M2-BASE"].update({"os_channel": "posted"}), False, False)
    check_ctrl("ctrl_waiver_forbidden", lambda c: c["gates"]["M2-F"].update({"status": "WAIVER"}), False, False)
    check_ctrl("ctrl_skip_forbidden", lambda c: c["gates"]["M2-E"].update({"status": "SKIP"}), False, False)
    check_ctrl("ctrl_self_review_rejected", lambda c: c["gates"]["M2-REVIEW"].update({"self_reported": True}), True, False)
    check_ctrl("ctrl_expired_review_rejected", lambda c: c["gates"]["M2-REVIEW"].update({"candidate_id": "old-cand"}), True, False)
    check_ctrl("ctrl_positive_restore", lambda c: None, True, True)
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-031 M2 joint acceptance verifier")
    ap.add_argument("--candidate", type=Path, required=True)
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    cand = json.loads(args.candidate.read_text(encoding="utf-8"))
    eval_res = evaluate_candidate(cand)
    ctrl_res = run_controls() if args.controls else []

    out_doc = {
        "schema": SCHEMA,
        "evaluation": eval_res,
        "controls": ctrl_res,
        "controls_passed": len(ctrl_res),
    }
    (args.out / "age-m2-acceptance.json").write_text(json.dumps(out_doc, indent=2), encoding="utf-8")
    print(json.dumps(out_doc, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
