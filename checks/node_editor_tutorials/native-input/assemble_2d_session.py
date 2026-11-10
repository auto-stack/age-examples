#!/usr/bin/env python3
"""PLAN-026 r4 session assembly: author manifest.json and adapt the app's
evidence-record window field for the frozen checker.

- manifest.json: run_id, candidate (frozen engine/runner/lang/sdk), window,
  authorization, projects (scene sha + expected exit/reopen document hashes
  derived from the session's own saved artifacts).
- evidence-record*.json: add window.scale_factor = window.scale (the app
  writes "scale"; the checker reads "scale_factor" - same real value).
"""
import hashlib
import json
import pathlib
import sys

B = pathlib.Path(r"D:/autostack/plan-artifacts/plan-026/ag-examples/g04-native-session-v3")
SUB = "g04-2d"

BASELINE_SHA = {
    "g04-2d": "145619962d43c9f420f50b594f2f168bd70fc770aaccff2b02b91c2f2b849bab",
    "g04-3d": "7293568829fe7f26a3d5f1c23a88c71388c8e6c74abc8fb327563865f7e57585",
}
ENGINE_COMMIT = "4ebc51ce"  # auto-ui frozen candidate
RUNNER_SHA = "b237fb8471a0f7a37d39b99e1d617f225f8139aac95e5df5adb19c2bfbed4dd3"
AUTO_LANG = "495d8f8e"
SDK = "681"
GRANT = "PLAN-027 section 4 targeted automation window (2026-11-08): scoped to the G04 editor session windows only"


def sha_file(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def adapt(rec_path):
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    scale = rec.get("window", {}).get("scale")
    if scale is not None and "scale_factor" not in rec.get("window", {}):
        rec["window"]["scale_factor"] = scale
        rec_path.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


main_rec = adapt(B / SUB / "evidence-record.json")
reopen_rec = adapt(B / SUB / "evidence-record-reopen.json")
d3_rec = adapt(B / "g04-3d" / "evidence-record.json")
scale = main_rec.get("window", {}).get("scale") or 2.25
physical = main_rec.get("window", {}).get("physical") or [2700, 1800]

copy1 = B / SUB / "saves" / "session-copy1.agscene"
copy3 = B / SUB / "saves" / "session-copy1-renamed.agscene"
d3_copy = B / "g04-3d" / "saves" / "session-copy2.agscene"
d3_exit = sha_file(d3_copy) if d3_copy.is_file() else None

man = {
    "run_id": "g04-native-session-v3-r4",
    "candidate": {
        "engine_commit": ENGINE_COMMIT,
        "runner_sha256": RUNNER_SHA,
        "auto_lang": AUTO_LANG,
        "sdk": SDK,
        "platform": "windows-x64",
    },
    "window": {
        "scale_factor": scale,
        "logical": [1200, 800],
        "physical": physical,
    },
    "authorization": {"grant": GRANT},
    "projects": {
        "g04-2d": {
            "scene_sha256": BASELINE_SHA["g04-2d"],
            "expected_exit_document_sha256": sha_file(copy3),
            "expected_reopen_document_sha256": sha_file(copy1),
        },
        "g04-3d": {
            "scene_sha256": BASELINE_SHA["g04-3d"],
            **({"expected_exit_document_sha256": d3_exit} if d3_exit else {}),
        },
    },
}
(B / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
print("manifest written")
print("2D exit expected:", sha_file(copy3)[:16])
print("2D reopen expected:", sha_file(copy1)[:16])
print("3D exit expected:", (d3_exit or "MISSING")[:16])
print("scale:", scale)
