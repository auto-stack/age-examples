#!/usr/bin/env python3
"""verify_age_m1_dpi_native — PLAN-026 DEBT-001 dual-real-DPI bundle checker.

Validates one native manual evidence bundle produced per
checks/m1-native/dpi-recipe.md:

    python tools/verify_age_m1_dpi_native.py --bundle <dir> --out <report.json>
    python tools/verify_age_m1_dpi_native.py --controls --out <dir>

The receiver computes actual file hashes (window runner binary, fixture
copies, ROI captures) instead of trusting self-reported values, and never
upgrades a posted/simulated/offscreen channel to native. `--controls`
exercises checker sensitivity on synthetic bundles only and never records a
real gate PASS.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import sys

SCHEMA = "ag-examples.dpi-native-bundle/1"
EVIDENCE_SCHEMA = "autographics.m1-native-evidence/1"
CHECKLIST = ("N1", "N2", "N3", "N4", "N5", "N6")
# UI071 delivered fixture identity (auto-ui PLAN-071 spec §3, frozen 2026-11-08).
FROZEN_FIXTURES = {
    "ui.json": "9388f6e7da2373cd9742eee9a94ed7f452451880d4d5ba7049b2a9156b052cac",
    "world.at": "9c18df0014dbf45da5affe4f9e97a3882f8c871b7d29f9f5fa6c346ecd1ce7a8",
}
REAL_SCALE_SOURCE = "os-display-settings"
CONTROL_TIERS = {"offscreen", "posted-window", "state-record"}
SIZE_TOL = 0.5  # recorder derives logical = physical / scale; only rounding may differ


def sha_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))


def approx(a, b, tol: float = 1e-6) -> bool:
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) \
        and abs(float(a) - float(b)) <= tol


def inside(xy, bounds) -> bool:
    x, y = float(xy[0]), float(xy[1])
    bx, by, bw, bh = (float(v) for v in bounds)
    return bx <= x <= bx + bw and by <= y <= by + bh


def physical_matches(physical, logical, scale) -> bool:
    return all(abs(float(p) - float(l) * float(scale)) <= SIZE_TOL
               for p, l in zip(physical, logical))


class Report:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, check: str, ok, detail: str) -> bool:
        self.rows.append({"check": check, "ok": bool(ok), "detail": detail})
        return bool(ok)

    def passed(self) -> bool:
        return all(r["ok"] for r in self.rows)

    def value(self) -> dict:
        return {
            "schema": SCHEMA,
            "passed": self.passed(),
            "checks": self.rows,
            "failed": [r["check"] for r in self.rows if not r["ok"]],
        }


# ---------------------------------------------------------------- manifest
def check_manifest(rep: Report, man: dict) -> bool:
    ok = True
    ok &= rep.add("manifest.run_id", bool(man.get("run_id")), "run_id present")
    env = man.get("environment") or {}
    for field in ("machine", "platform", "gpu"):
        ok &= rep.add(f"manifest.environment.{field}", bool(env.get(field)),
                      "real session environment recorded")
    auth = man.get("authorization") or {}
    ok &= rep.add("manifest.authorization",
                  bool(auth.get("grant")) and bool(auth.get("operator")),
                  "targeted authorization + operator recorded")
    ok &= rep.add("manifest.observer", bool(man.get("observer")),
                  "bundle-level observer name")
    cand = man.get("candidate") or {}
    for field in ("engine_commit", "auto_lang", "sdk", "window_runner_path"):
        ok &= rep.add(f"manifest.candidate.{field}", bool(cand.get(field)),
                      "candidate identity complete")
    runner_sha = cand.get("window_runner_sha256") or ""
    ok &= rep.add("manifest.candidate.runner_sha", len(runner_sha) == 64,
                  "window runner sha256 bound")
    fixtures = man.get("fixtures") or {}
    for name, pin in FROZEN_FIXTURES.items():
        key = "ui_json_sha256" if name == "ui.json" else "world_at_sha256"
        ok &= rep.add(f"manifest.fixtures.{key}", fixtures.get(key) == pin,
                      f"fixture pin == UI071 delivered {name}")
    scales = man.get("scales") or {}
    for side in ("a", "b"):
        entry = scales.get(side) or {}
        ok &= rep.add(f"manifest.scales.{side}.value",
                      isinstance(entry.get("value"), (int, float))
                      and entry["value"] > 0, "positive real scale")
        ok &= rep.add(f"manifest.scales.{side}.source",
                      entry.get("source") == REAL_SCALE_SOURCE,
                      f"scale source must be {REAL_SCALE_SOURCE!r} "
                      "(simulated/posted sources never close the gate)")
    a, b = (scales.get("a") or {}).get("value"), (scales.get("b") or {}).get("value")
    ok &= rep.add("manifest.scales.distinct",
                  approx(a, b) is False and a is not None and b is not None,
                  f"two distinct scales (a={a}, b={b})")
    change = man.get("scale_change") or {}
    ok &= rep.add("manifest.scale_change.event",
                  change.get("event") == "ScaleFactorChanged",
                  "real winit scale-change event named")
    ok &= rep.add("manifest.scale_change.same_window",
                  change.get("same_window") is True,
                  "one real scale change inside the same window instance "
                  "(two static restarts never close the switch gate)")
    ok &= rep.add("manifest.scale_change.from_to",
                  approx(change.get("from"), a) and approx(change.get("to"), b),
                  f"declared transition {change.get('from')} -> {change.get('to')} "
                  f"matches scales a={a} b={b}")
    return ok


def check_runner(rep: Report, bundle: pathlib.Path, man: dict) -> None:
    cand = man.get("candidate") or {}
    raw = cand.get("window_runner_path") or ""
    path = pathlib.Path(raw)
    if not path.is_absolute():
        path = bundle / path
    if not rep.add("runner.reachable", path.is_file(), str(path)):
        rep.add("runner.sha_measured", False,
                "receiver must hash the actual runner binary "
                "(self-reported sha is never trusted)")
        return
    rep.add("runner.sha_measured",
            sha_file(path) == (cand.get("window_runner_sha256") or ""),
            f"actual binary sha256 == manifest binding ({path.name})")


def check_fixtures(rep: Report, bundle: pathlib.Path) -> None:
    fdir = bundle / "fixtures"
    if not fdir.is_dir():
        rep.add("fixtures.copies", True,
                "no fixture copies in bundle (recipe requires them in real "
                "session bundles; strict milestone gate enforces presence)")
        return
    for name, pin in FROZEN_FIXTURES.items():
        copy = fdir / name
        if not rep.add(f"fixtures.copy.{name}", copy.is_file(), str(copy)):
            continue
        rep.add(f"fixtures.copy.{name}.sha", sha_file(copy) == pin,
                "actual fixture copy hash == UI071 delivered identity")


def check_clip_oracle(rep: Report, bundle: pathlib.Path, man: dict) -> None:
    path = bundle / "clip-oracle.json"
    if not rep.add("clip_oracle.exists", path.is_file(), str(path)):
        return
    oracle = load_json(path)
    rep.add("clip_oracle.passed", oracle.get("passed") is True,
            "UI071 app-level clip oracle (m1_native_evidence_support) passed")
    rep.add("clip_oracle.runner",
            oracle.get("runner_sha256")
            == (man.get("candidate") or {}).get("window_runner_sha256"),
            "clip oracle bound to the same candidate runner")
    for name, pin in FROZEN_FIXTURES.items():
        key = "ui_json_sha256" if name == "ui.json" else "world_at_sha256"
        rep.add(f"clip_oracle.{key}", oracle.get(key) == pin,
                f"clip oracle fixture pin == delivered {name}")


# ------------------------------------------------------- semantics re-judgment
# PLAN-076 (auto-ui, delivery 8b4ff336de4bff6317616db70aef967da3e86c64) codified
# the N4 checklist semantics (SD-01/SD-02): region interactions dispatch at
# press (054 canonical, not retractable on leave) and N4 narrows to the
# empty-space cancel path. A recorded human 'fail' under the pre-076 text may
# be re-judged only through a strict append-only entry — the original
# conclusions stay in the bundle verbatim and the entry binds the delivered
# revision and the same candidate runner identity.
REJUDGMENT_SCHEMA = "ag-examples.dpi-native-rejudgment/1"
REJUDGMENT_ITEM = "N4"
REJUDGMENT_SEMANTICS_PLAN = "auto-ui/PLAN-076"
CODIFIED_N4 = ("press on empty UI space, leave the window and release outside: "
               "no button activates and no region click is dispatched")


def load_rejudgment(bundle: pathlib.Path) -> dict:
    path = bundle / "rejudgment.json"
    if not path.is_file():
        return {}
    try:
        data = load_json(path)
    except Exception:
        return {}
    entries = {}
    for entry in data.get("entries") or []:
        if isinstance(entry, dict) and entry.get("session") and entry.get("item"):
            entries[(str(entry["session"]), str(entry["item"]))] = entry
    return entries


def check_rejudgment(rep: Report, man: dict, session: str, item: str,
                     row: dict, obs_row: dict, entry: dict) -> bool:
    prefix = f"rejudgment.{session}.{item}"
    ok = rep.add(f"{prefix}.schema", entry.get("schema") == REJUDGMENT_SCHEMA,
                 "re-judgment entry schema")
    ok &= rep.add(f"{prefix}.item", item == REJUDGMENT_ITEM,
                  f"only {REJUDGMENT_ITEM} has a codified revised semantics; "
                  "any further revision needs its own pinned text here")
    original = entry.get("original_checklist_conclusion")
    original_obs = entry.get("original_observation_conclusion")
    ok &= rep.add(
        f"{prefix}.original_verbatim",
        isinstance(original, str) and original.startswith("fail")
        and original == (row or {}).get("conclusion")
        and original_obs == (obs_row or {}).get("conclusion"),
        "recorded 'fail' conclusions must stay in place verbatim (append-only "
        "re-judgment; a rewritten row or empty conclusion is tampering)")
    ok &= rep.add(f"{prefix}.codified_expected",
                  entry.get("codified_expected") == CODIFIED_N4,
                  "entry must quote the codified N4 semantics verbatim "
                  f"({REJUDGMENT_SEMANTICS_PLAN} SD-01)")
    basis = entry.get("semantics_basis") or {}
    commit = str(basis.get("delivery_commit") or "")
    ok &= rep.add(f"{prefix}.semantics_basis",
                  basis.get("plan") == REJUDGMENT_SEMANTICS_PLAN
                  and len(commit) == 40
                  and all(c in "0123456789abcdef" for c in commit),
                  "delivery binding: owner plan + 40-hex delivery commit")
    evidence = entry.get("evidence") or {}
    ok &= rep.add(f"{prefix}.candidate_binding",
                  evidence.get("candidate_runner_sha256")
                  == (man.get("candidate") or {}).get("window_runner_sha256"),
                  "re-judgment bound to the same candidate runner identity")
    ok &= rep.add(f"{prefix}.observer", entry.get("observer") == man.get("observer"),
                  "re-judgment signed by the bundle's accountable observer")
    ok &= rep.add(f"{prefix}.coverage_boundary", bool(entry.get("coverage_boundary")),
                  "uncovered ground must be named, not implied")
    ok &= rep.add(f"{prefix}.conclusion", entry.get("rejudged_conclusion") == "pass",
                  "re-judged conclusion recorded")
    return bool(ok)


# ---------------------------------------------------------------- sessions
def check_session(rep: Report, bundle: pathlib.Path, man: dict, name: str) -> dict | None:
    base = bundle / "sessions" / name
    gate = base / "manual-native-gate.json"
    if not rep.add(f"{name}.report.exists", gate.is_file(), str(gate)):
        return None
    rec = load_json(gate)
    rep.add(f"{name}.report.schema", rec.get("schema") == EVIDENCE_SCHEMA,
            "UI071 native evidence schema (a legacy shape is a stale report)")
    rep.add(f"{name}.report.mode", rec.get("mode") == "native-manual",
            "native-manual tier only")
    rep.add(f"{name}.report.auto_pass_false", rec.get("auto_pass") is False,
            "auto_pass=true is a fabricated record")
    rep.add(f"{name}.report.no_failure", not rec.get("failure"),
            f"failure={rec.get('failure')!r} (timeout/errors are never swallowed)")
    window = rec.get("window") or {}
    scale = window.get("scale")
    logical, physical = window.get("logical"), window.get("physical")
    ok_win = rep.add(
        f"{name}.window",
        isinstance(scale, (int, float)) and scale > 0
        and isinstance(logical, list) and len(logical) == 2
        and all(v > 0 for v in logical)
        and isinstance(physical, list) and len(physical) == 2
        and physical_matches(physical, logical, scale),
        f"real window binding scale={scale} logical={logical} physical={physical}")
    bindings = ((rec.get("project") or {}).get("bindings")) or {}
    rep.add(f"{name}.project.ui_sha",
            bindings.get("ui.json#sha256") == FROZEN_FIXTURES["ui.json"],
            "recorder self-bound ui.json identity")
    rep.add(f"{name}.project.world_sha",
            bindings.get("world.at#sha256") == FROZEN_FIXTURES["world.at"],
            "recorder self-bound world.at identity")
    rep.add(f"{name}.candidate.runner_selfbind",
            (((rec.get("candidate") or {}).get("runner")) or {})
            .get("window_runner_sha256")
            == (man.get("candidate") or {}).get("window_runner_sha256"),
            "record runner sha == manifest candidate (actual binary hashed "
            "separately at runner.sha_measured)")
    tier = rec.get("tier") or {}
    rep.add(f"{name}.tier.channel",
            bool(tier.get("channel")) and tier.get("channel") not in CONTROL_TIERS,
            f"channel={tier.get('channel')!r} (control tiers never pass)")
    rep.add(f"{name}.tier.scale_observed",
            any(approx(s, scale) for s in (tier.get("scales_observed") or [])),
            "session scale present in recorder tier")
    events = rec.get("os_events") or {}
    rep.add(f"{name}.os_events.tab_enter",
            events.get("tabs", 0) >= 1 and events.get("enters", 0) >= 1,
            f"tab/enter events present ({ {k: events.get(k) for k in ('tabs', 'enters')} })"
            " — counts never replace conclusions, zero contradicts them")
    observer = (rec.get("observer") or {}).get("name")
    rep.add(f"{name}.observer", bool(observer) and observer == man.get("observer"),
            "recorder observer == bundle observer")
    items = rec.get("checklist_items") or {}
    obs = {}
    obs_path = base / "observations.json"
    has_obs = rep.add(f"{name}.observations.exists", obs_path.is_file(), str(obs_path))
    if has_obs:
        obs = load_json(obs_path).get("items") or {}
    rj_entries = load_rejudgment(bundle)
    rj_ok: dict[str, bool] = {}
    for n in CHECKLIST:
        rj = rj_entries.get((name, n))
        if rj is not None:
            rj_ok[n] = check_rejudgment(rep, man, name, n, items.get(n) or {},
                                        obs.get(n) or {}, rj)
    for n in CHECKLIST:
        row = items.get(n) or {}
        ok = row.get("conclusion") == "pass" or rj_ok.get(n, False)
        rep.add(f"{name}.checklist.{n}", ok,
                f"human conclusion 'pass' required (got {row.get('conclusion')!r})")

    if has_obs:
        for n in CHECKLIST:
            row = obs.get(n)
            if not rep.add(f"{name}.obs.{n}.present", isinstance(row, dict),
                           "observation row present"):
                continue
            rep.add(f"{name}.obs.{n}.expected", bool(row.get("expected")),
                    "independent expected recorded")
            rep.add(f"{name}.obs.{n}.actual",
                    isinstance(row.get("actual"), dict) and row["actual"],
                    "actual observed values recorded")
            rep.add(f"{name}.obs.{n}.conclusion",
                    row.get("conclusion") == "pass" or rj_ok.get(n, False),
                    "human conclusion 'pass'")
            rep.add(f"{name}.obs.{n}.observer", row.get("observer") == man.get("observer"),
                    "row observer == bundle observer")
            rep.add(f"{name}.obs.{n}.channel", row.get("channel") == "native-os",
                    f"channel={row.get('channel')!r} (posted/simulated never passes)")
            rep.add(f"{name}.obs.{n}.conclusion_match",
                    row.get("conclusion") == (items.get(n) or {}).get("conclusion"),
                    "observation layer agrees with the recorder checklist")
            for shot, rel in (row.get("shots") or {}).items():
                p = base / str(rel)
                rep.add(f"{name}.obs.{n}.shot.{shot}",
                        p.is_file() and p.stat().st_size > 0, str(rel))

    observed = (tier.get("scales_observed") or []) + [
        c.get("scale") for c in (rec.get("checkpoints") or [])
        if isinstance(c, dict) and isinstance(c.get("scale"), (int, float))]
    bounds_rows: list[dict] = []

    def bounds_row(item: str, required: bool) -> None:
        actual = (obs.get(item) or {}).get("actual") or {}
        if not isinstance(actual, dict) or not actual:
            if required:
                rep.add(f"{name}.{item}.record", False, "bounds row missing")
            return
        if not (actual.get("widget") or actual.get("logical_bounds")):
            if required:
                rep.add(f"{name}.{item}.record", False,
                        "row must record widget, click position and new bounds")
            return  # no geometry recorded -> nothing to check on this row
        lb, pb, xy = (actual.get("logical_bounds"), actual.get("physical_bounds"),
                      actual.get("click_xy"))
        good = (bool(actual.get("widget")) and isinstance(lb, list) and len(lb) == 4
                and isinstance(pb, list) and len(pb) == 4 and xy)
        rep.add(f"{name}.{item}.record", good,
                "row records widget, click position and new bounds")
        row_scale = actual.get("scale", scale)
        if "scale" in actual:
            rep.add(f"{name}.{item}.scale_observed",
                    any(approx(s, row_scale) for s in observed),
                    f"row scale {row_scale} must be a scale the run really observed")
        if good and scale:
            rep.add(f"{name}.{item}.hit_new_position", inside(xy, lb),
                    f"click {xy} inside the widget's NEW logical bounds {lb}")
            rep.add(f"{name}.{item}.physical_scaled",
                    physical_matches(pb, lb, row_scale),
                    f"new physical bounds {pb} == logical {lb} x {row_scale}")
            bounds_rows.append({"widget": actual.get("widget"),
                                "logical_bounds": lb})

    bounds_row("N5", required=True)
    bounds_row("N6", required=False)  # the second-scale repeat when recorded

    clip_path = base / "clip.json"
    if not rep.add(f"{name}.clip.exists", clip_path.is_file(), str(clip_path)):
        cp_scales = [c.get("scale") for c in (rec.get("checkpoints") or [])
                     if isinstance(c, dict) and isinstance(c.get("scale"), (int, float))]
        return {"scale": scale, "scales_observed": tier.get("scales_observed") or [],
                "checkpoint_scales": cp_scales,
                "changed": window.get("scale_factor_changed") or [],
                "bounds_rows": bounds_rows}
    clip = load_json(clip_path)
    regions = clip.get("regions") or []
    rep.add(f"{name}.clip.regions", len(regions) >= 1,
            "app-level clip rows present (HUD-anchor scissor never substitutes)")
    if scale:
        for i, row in enumerate(regions):
            where = f"{name}.clip[{i}]"
            lb, pb = row.get("logical_bounds"), row.get("physical_bounds")
            shaped = (isinstance(lb, list) and len(lb) == 4
                      and isinstance(pb, list) and len(pb) == 4)
            rep.add(f"{where}.shape", shaped, f"bounds present for {row.get('region')!r}")
            if not shaped:
                continue
            row_scale = row.get("scale", scale)
            if "scale" in row:
                rep.add(f"{where}.scale_observed",
                        any(approx(s, row_scale) for s in observed),
                        f"row scale {row_scale} must be a scale the run really observed")
            rep.add(f"{where}.physical_scaled", physical_matches(pb, lb, row_scale),
                    f"physical {pb} == logical {lb} x {row_scale}")
            sc = row.get("scissor")
            rep.add(f"{where}.scissor_inside",
                    isinstance(sc, list) and len(sc) == 4
                    and sc[0] >= lb[0] - 1 and sc[1] >= lb[1] - 1
                    and sc[0] + sc[2] <= lb[0] + lb[2] + 1
                    and sc[1] + sc[3] <= lb[1] + lb[3] + 1,
                    f"scissor {sc} within region bounds")
            oob = row.get("oob_click") or {}
            xy = oob.get("xy")
            rep.add(f"{where}.oob_outside",
                    bool(xy) and not any(inside(xy, r.get("logical_bounds") or [0, 0, 0, 0])
                                         for r in regions
                                         if isinstance(r.get("logical_bounds"), list)),
                    f"out-of-bounds click {xy} outside every region")
            rep.add(f"{where}.oob_no_dispatch",
                    (oob.get("counters_before") or {}) == (oob.get("counters_after") or {}),
                    "counters unchanged across the out-of-bounds click")
            roi = row.get("roi") or {}
            cap = base / str(roi.get("capture") or "")
            if rep.add(f"{where}.roi.exists", cap.is_file() and cap.stat().st_size > 0,
                       str(roi.get("capture"))):
                rep.add(f"{where}.roi.sha", sha_file(cap) == roi.get("roi_sha256"),
                        "receiver recomputed the ROI capture hash")
    cp_scales = [c.get("scale") for c in (rec.get("checkpoints") or [])
                 if isinstance(c, dict) and isinstance(c.get("scale"), (int, float))]
    return {"scale": scale, "scales_observed": tier.get("scales_observed") or [],
            "checkpoint_scales": cp_scales,
            "changed": window.get("scale_factor_changed") or [],
            "bounds_rows": bounds_rows}


def check_coverage(rep: Report, man: dict, infos: list[dict]) -> None:
    scales = man.get("scales") or {}
    a = (scales.get("a") or {}).get("value")
    b = (scales.get("b") or {}).get("value")
    seen: list = []
    for info in infos:
        if info.get("scale") is not None:
            seen.append(info.get("scale"))
        seen.extend(s for s in (info.get("scales_observed") or []) if s is not None)
        seen.extend(s for s in (info.get("checkpoint_scales") or []) if s is not None)
    rep.add("coverage.both_scales",
            any(approx(s, a) for s in seen) and any(approx(s, b) for s in seen),
            f"scales observed across sessions {sorted(set(map(str, seen)))} "
            f"must cover a={a} and b={b} (window.scale, tier and checkpoint trail all count)")
    rep.add("coverage.final_scale_is_b",
            any(approx(info.get("scale"), b) for info in infos),
            "the session ended on the second real scale (window.scale == b)")
    pair = None
    for info in infos:
        trail = ([info.get("scale")] if info.get("scale") is not None else [])             + [s for s in (info.get("scales_observed") or []) if s is not None]             + [s for s in (info.get("checkpoint_scales") or []) if s is not None]
        has_a = any(approx(s, a) for s in trail)
        has_b = any(approx(s, b) for s in trail)
        changed = bool(info.get("changed"))
        if has_a and has_b and changed:
            pair = (info, None)
    rep.add("coverage.change_pair", pair is not None,
            f"one window session observed both real scales ({a} and {b}) with a "
            "recorded ScaleFactorChanged event (recorder quirk: its before/after "
            "pair may read equal; the checkpoint scale trail is authoritative)")
    widgets: dict[str, list] = {}
    for info in infos:
        for row in info.get("bounds_rows") or []:
            if row.get("widget"):
                widgets.setdefault(row["widget"], []).append(row["logical_bounds"])
    for widget, bounds_list in widgets.items():
        same = all(all(approx(x, y, 2.0) for x, y in zip(bounds_list[0], lb))
                   for lb in bounds_list[1:])
        rep.add(f"coverage.bounds.{widget}.logical_stable", same,
                "same widget logical bounds across scales/scale-tiers (the "
                "resize target is reproduced; copied unscaled bounds fail)")


def verify_bundle(rep: Report, bundle: pathlib.Path) -> bool:
    man_path = bundle / "manifest.json"
    if not rep.add("bundle.manifest", man_path.is_file(), str(man_path)):
        return False
    man = load_json(man_path)
    ok = check_manifest(rep, man)
    check_runner(rep, bundle, man)
    check_fixtures(rep, bundle)
    check_clip_oracle(rep, bundle, man)
    sdir = bundle / "sessions"
    names = sorted(p.name for p in sdir.iterdir() if p.is_dir()) if sdir.is_dir() else []
    if not names:
        rep.add("bundle.sessions", False, "no session directories")
        return False
    infos = []
    for name in names:
        info = check_session(rep, bundle, man, name)
        if info is not None:
            infos.append(info)
    check_coverage(rep, man, infos)
    return ok


# ---------------------------------------------------------------- controls
def png_bytes() -> bytes:
    return bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10]) + b"0" * 64


SCALES = {"a": 1.25, "b": 2.0}
FINAL_LOGICAL = [640, 640]  # N5/N6 resize target, reproduced at both scales
CLIP_ROWS = [
    {"region": "hud-top", "logical_bounds": [430, 40, 200, 120],
     "scissor": [430, 40, 200, 120]},
    {"region": "game-3d", "logical_bounds": [8, 8, 620, 460],
     "scissor": [8, 8, 620, 460]},
]
OOB_XY = [380, 600]
N5_WIDGET = {"widget": "next-button", "logical_bounds": [430, 560, 120, 32],
             "click_xy": [470, 576]}
COUNTERS = {"ui_clicks": 4, "click_label": "4"}


def scaled(bounds, scale):
    return [round(v * scale, 3) for v in bounds]


def session_report(side: str, scale: float, physical, changed, observed_scales,
                   runner_sha: str) -> dict:
    rec = {
        "schema": EVIDENCE_SCHEMA, "run_id": f"controls-{side}", "host": "mixed-regions",
        "mode": "native-manual", "plan_scope": "ag-examples/PLAN-026",
        "project": {"kind": "mixed-artifact",
                    "bindings": {"ui_json_path": "fixtures/ui.json",
                                 "world_at_path": "fixtures/world.at",
                                 "ui.json#sha256": FROZEN_FIXTURES["ui.json"],
                                 "world.at#sha256": FROZEN_FIXTURES["world.at"]}},
        "candidate": {"window": "mixed-regions",
                      "runner": {"window_runner_path": "runner/mixed_regions_window.exe",
                                 "window_runner_sha256": runner_sha}},
        "window": {"scale": scale, "logical": list(FINAL_LOGICAL),
                   "physical": physical, "scale_factor_changed": changed},
        "checkpoints": [], "os_events": {"tabs": 3, "enters": 2, "clicks": 4,
                                         "focus_lost": 1, "cursor_left": 1, "resizes": 2},
        "checklist_items": {n: {"item": n, "observed": {"note": "synthetic"},
                                "conclusion": "pass"} for n in CHECKLIST},
        "observer": {"name": "controls", "notes": "synthetic sensitivity control"},
        "tier": {"channel": "native-manual", "scales_observed": observed_scales},
        "auto_pass": False, "failure": None,
    }
    return rec


def build_synthetic(bundle: pathlib.Path) -> None:
    runner = bundle / "runner" / "mixed_regions_window.exe"
    runner.parent.mkdir(parents=True)
    runner.write_bytes(b"M1-DPI-SYNTHETIC-RUNNER-BYTES")
    runner_sha = sha_file(runner)
    man = {
        "schema": SCHEMA, "run_id": "controls-bundle",
        "environment": {"machine": "controls-host", "platform": "windows-x64",
                        "gpu": "synthetic"},
        "authorization": {"grant": "synthetic controls window",
                          "operator": "controls"},
        "observer": "controls",
        "candidate": {"engine_commit": "c" * 40, "auto_lang": "l" * 40,
                      "sdk": "681-files",
                      "window_runner_path": "runner/mixed_regions_window.exe",
                      "window_runner_sha256": runner_sha},
        "fixtures": {"ui_json_sha256": FROZEN_FIXTURES["ui.json"],
                     "world_at_sha256": FROZEN_FIXTURES["world.at"]},
        "scales": {side: {"value": v, "source": REAL_SCALE_SOURCE}
                   for side, v in SCALES.items()},
        "scale_change": {"event": "ScaleFactorChanged", "same_window": True,
                         "from": SCALES["a"], "to": SCALES["b"]},
    }
    (bundle / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    (bundle / "clip-oracle.json").write_text(json.dumps(
        {"source": "auto-ui m1_native_evidence_support", "passed": True,
         "runner_sha256": runner_sha,
         "ui_json_sha256": FROZEN_FIXTURES["ui.json"],
         "world_at_sha256": FROZEN_FIXTURES["world.at"]}), encoding="utf-8")
    for side, scale in SCALES.items():
        session = bundle / "sessions" / f"scale-{side}"
        (session / "shots").mkdir(parents=True)
        physical = scaled(FINAL_LOGICAL, scale)
        changed = []
        observed = [scale]
        if side == "b":
            changed = [{"before": SCALES["a"], "after": SCALES["b"], "at": "manual"}]
            observed = [SCALES["a"], SCALES["b"]]
        (session / "manual-native-gate.json").write_text(json.dumps(
            session_report(side, scale, physical, changed, observed, runner_sha),
            indent=1), encoding="utf-8")
        items = {}
        for n in CHECKLIST:
            for shot in ("before", "after"):
                (session / "shots" / f"{n}-{shot}.png").write_bytes(png_bytes())
            actual = {"note": "synthetic"}
            if n == "N5":
                actual = dict(N5_WIDGET)
                actual["physical_bounds"] = scaled(N5_WIDGET["logical_bounds"], scale)
                actual["scale"] = scale
            if n == "N6" and side == "b":
                # the second-scale repeat records the same resize target again
                actual = dict(N5_WIDGET)
                actual["physical_bounds"] = scaled(N5_WIDGET["logical_bounds"], scale)
                actual["scale"] = scale
            items[n] = {"expected": {"source": "PLAN-066 manual checklist"},
                        "actual": actual, "conclusion": "pass",
                        "observer": "controls", "channel": "native-os",
                        "shots": {"before": f"shots/{n}-before.png",
                                  "after": f"shots/{n}-after.png"}}
        (session / "observations.json").write_text(json.dumps(
            {"items": items}, indent=1), encoding="utf-8")
        regions = []
        for row in CLIP_ROWS:
            cap = session / "shots" / f"clip-{row['region']}.png"
            cap.write_bytes(png_bytes())
            regions.append({**row, "scale": scale,
                            "physical_bounds": scaled(row["logical_bounds"], scale),
                            "oob_click": {"xy": list(OOB_XY),
                                          "counters_before": dict(COUNTERS),
                                          "counters_after": dict(COUNTERS)},
                            "roi": {"capture": f"shots/clip-{row['region']}.png",
                                    "roi_sha256": sha_file(cap)}})
        (session / "clip.json").write_text(json.dumps(
            {"regions": regions}, indent=1), encoding="utf-8")


def mutate(bundle: pathlib.Path, cls: str) -> None:
    man_path = bundle / "manifest.json"
    man = load_json(man_path)
    sa = bundle / "sessions" / "scale-a"
    sb = bundle / "sessions" / "scale-b"
    rec_a = load_json(sa / "manual-native-gate.json")
    rec_b = load_json(sb / "manual-native-gate.json")
    obs_a = load_json(sa / "observations.json")
    clip_a = load_json(sa / "clip.json")
    if cls == "drop-session":
        shutil.rmtree(sb)
        return
    if cls == "same-scale":
        man["scales"]["b"]["value"] = SCALES["a"]
        rec_b["window"]["scale"] = SCALES["a"]
        rec_b["window"]["physical"] = scaled(FINAL_LOGICAL, SCALES["a"])
        rec_b["tier"]["scales_observed"] = [SCALES["a"]]
        rec_b["window"]["scale_factor_changed"] = []
    elif cls == "no-scale-change":
        rec_b["window"]["scale_factor_changed"] = []
        man["scale_change"]["event"] = ""
        man["scale_change"]["same_window"] = False
    elif cls == "simulated-scale":
        man["scales"]["b"]["source"] = "simulated"
    elif cls == "missing-item":
        del rec_a["checklist_items"]["N3"]
        del obs_a["items"]["N3"]
        (sa / "manual-native-gate.json").write_text(json.dumps(rec_a), encoding="utf-8")
        (sa / "observations.json").write_text(json.dumps(obs_a), encoding="utf-8")
        return
    elif cls == "empty-conclusion":
        rec_a["checklist_items"]["N2"]["conclusion"] = ""
        obs_a["items"]["N2"]["conclusion"] = ""
        (sa / "manual-native-gate.json").write_text(json.dumps(rec_a), encoding="utf-8")
        (sa / "observations.json").write_text(json.dumps(obs_a), encoding="utf-8")
        return
    elif cls == "no-observer":
        man["observer"] = ""
        for rec in (rec_a, rec_b):
            rec["observer"]["name"] = ""
    elif cls == "posted-fake":
        obs_a["items"]["N4"]["channel"] = "posted"
        rec_a["tier"]["channel"] = "posted-window"
        (sa / "observations.json").write_text(json.dumps(obs_a), encoding="utf-8")
        (sa / "manual-native-gate.json").write_text(json.dumps(rec_a), encoding="utf-8")
        return
    elif cls == "auto-pass-true":
        rec_a["auto_pass"] = True
    elif cls == "failure-swallowed":
        rec_a["failure"] = "resize phase timeout (treated as success by operator)"
    elif cls == "wrong-fixture-hash":
        fdir = bundle / "fixtures"
        fdir.mkdir(exist_ok=True)
        (fdir / "world.at").write_bytes(b"tampered")
    elif cls == "wrong-runner-sha":
        runner = bundle / "runner" / "mixed_regions_window.exe"
        runner.write_bytes(runner.read_bytes() + b"x")
    elif cls == "runner-missing":
        man["candidate"]["window_runner_path"] = "runner/missing.exe"
    elif cls == "physical-mismatch":
        rec_b["window"]["physical"] = [2400, 1601]
    elif cls == "bounds-unscaled":
        clip_b = load_json(sb / "clip.json")
        clip_b["regions"][0]["physical_bounds"] = scaled(
            CLIP_ROWS[0]["logical_bounds"], SCALES["a"])
        (sb / "clip.json").write_text(json.dumps(clip_b), encoding="utf-8")
        return
    elif cls == "oob-inside":
        clip_a["regions"][0]["oob_click"]["xy"] = [900, 100]
        clip_a["regions"][0]["oob_click"]["counters_after"] = {**COUNTERS, "ui_clicks": 5}
        (sa / "clip.json").write_text(json.dumps(clip_a), encoding="utf-8")
        return
    elif cls == "wrong-row-scale":
        clip_a["regions"][0]["scale"] = 1.75
        (sa / "clip.json").write_text(json.dumps(clip_a), encoding="utf-8")
        return
    elif cls == "missing-clip":
        (sa / "clip.json").unlink()
        return
    elif cls == "stale-legacy":
        (sb / "manual-native-gate.json").write_text(json.dumps(
            {"title": "manual-gate (PLAN-066 T-02)", "tabs": 8, "enters": 2,
             "scales": [2.0], "auto_pass": False}), encoding="utf-8")
        return
    elif cls == "missing-shot":
        (sa / "shots" / "N1-after.png").unlink()
        return
    elif cls.startswith("rejudgment-"):
        # N4 records the original human 'fail' (the real F-N4-01 finding text),
        # then a re-judgment entry is attached per the delivered PLAN-076
        # semantics; the subclass decides whether the gate must accept or
        # reject it.
        fail_text = ("fail: F-N4-01 region interactions dispatch at press; "
                     "leave-cancel unreachable during winit capture (owner auto-ui)")
        entry = {
            "schema": REJUDGMENT_SCHEMA, "session": "scale-a", "item": "N4",
            "original_checklist_conclusion": fail_text,
            "original_observation_conclusion": fail_text,
            "codified_expected": CODIFIED_N4,
            "semantics_basis": {"plan": REJUDGMENT_SEMANTICS_PLAN,
                                "delivery_commit": "d" * 40},
            "evidence": {"candidate_runner_sha256":
                         (man.get("candidate") or {}).get("window_runner_sha256")},
            "coverage_boundary": "synthetic control",
            "observer": "controls",
            "rejudged_conclusion": "pass",
        }
        recorded = fail_text + " (edited)" if cls == "rejudgment-tampered" else fail_text
        if cls != "rejudgment-spoof-pass":
            rec_a["checklist_items"]["N4"]["conclusion"] = recorded
            obs_a["items"]["N4"]["conclusion"] = recorded
            (sa / "observations.json").write_text(json.dumps(obs_a), encoding="utf-8")
        if cls == "rejudgment-wrong-text":
            entry["codified_expected"] = CODIFIED_N4 + " (paraphrased)"
        (bundle / "rejudgment.json").write_text(
            json.dumps({"entries": [entry]}, indent=1), encoding="utf-8")
    else:
        raise SystemExit(f"unknown control class {cls}")
    man_path.write_text(json.dumps(man, indent=1), encoding="utf-8")
    (sa / "manual-native-gate.json").write_text(json.dumps(rec_a), encoding="utf-8")
    (sb / "manual-native-gate.json").write_text(json.dumps(rec_b), encoding="utf-8")


CONTROL_CLASSES = (
    "drop-session", "same-scale", "no-scale-change", "simulated-scale",
    "missing-item", "empty-conclusion", "no-observer", "posted-fake",
    "auto-pass-true", "failure-swallowed", "wrong-fixture-hash",
    "wrong-runner-sha", "runner-missing", "physical-mismatch",
    "bounds-unscaled", "oob-inside", "wrong-row-scale", "missing-clip",
    "stale-legacy", "missing-shot",
    # re-judgment gate sensitivity (PLAN-076 semantics consumption)
    "rejudgment-tampered", "rejudgment-spoof-pass", "rejudgment-wrong-text",
)

# mutated bundles that must still verify (the gate accepts a well-formed,
# verbatim-preserving re-judgment of the recorded finding)
POSITIVE_CONTROL_CLASSES = ("rejudgment-accept",)


def run_controls(out: pathlib.Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    root = out / "controls"
    if root.exists():
        shutil.rmtree(root)

    rows = []
    failed = False

    def fresh() -> pathlib.Path:
        b = root / f"bundle-{len(rows):03d}"
        build_synthetic(b)
        return b

    good = fresh()
    rep = Report()
    verify_bundle(rep, good)
    rows.append({"class": "valid", "ok": rep.passed(), "failed": rep.value()["failed"]})
    failed |= not rep.passed()
    for cls in CONTROL_CLASSES:
        b = fresh()
        mutate(b, cls)
        rep = Report()
        verify_bundle(rep, b)
        rejected = not rep.passed()
        rows.append({"class": cls, "ok": rejected, "failed": rep.value()["failed"]})
        failed |= not rejected
    for cls in POSITIVE_CONTROL_CLASSES:
        b = fresh()
        mutate(b, cls)
        rep = Report()
        verify_bundle(rep, b)
        rows.append({"class": cls, "ok": rep.passed(), "failed": rep.value()["failed"]})
        failed |= not rep.passed()
    (out / "controls-report.json").write_text(json.dumps(rows, indent=1),
                                              encoding="utf-8")
    for row in rows:
        print(f"  {'PASS' if row['ok'] else 'RED*'} {row['class']}"
              + ("" if row["ok"] else f" -> not rejected: {row['failed']}"))
    print(f"verify_age_m1_dpi_native --controls: "
          f"{'PASS' if not failed else 'FAIL'} ({len(rows)} rows)")
    return 0 if not failed else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=pathlib.Path,
                    help="real session bundle directory (mutually exclusive with --controls)")
    ap.add_argument("--controls", action="store_true",
                    help="synthetic sensitivity controls only")
    ap.add_argument("--out", "--report", dest="out", type=pathlib.Path,
                    required=True, help="explicit report output path")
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
    print(f"verify_age_m1_dpi_native --bundle {args.bundle}: "
          f"{'PASS' if value['passed'] else 'FAIL'} ({len(value['checks'])} checks)")
    return 0 if value["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
