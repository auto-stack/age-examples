#!/usr/bin/env python3
"""PLAN-023 producer-side engine snapshot (AV + AC + A2R shared dependency closure).

The public tools take `--engine <root>`: a *materialized* auto-ui delivery root
whose driver `.sdk-source/` matches `sdk/overlay/overlay.json`. Upstream main
checkouts are read-only for this example and their git-ignored `.sdk-source/`
may be stale relative to the committed overlay, so this tool builds a verified
snapshot OUTSIDE any repo checkout:

  <out>/auto-ui/experimental/{autographics-auto-driver,autographics-prototype,age-ace-session}

and materializes the overlay there from an auto-lang checkout (hash-checked by
the upstream `apply_overlay.py`), then runs `prepare_sdk.py --verify-only`.

Never writes to `--auto-ui` or `--auto-lang`. With `--auto-lang-commit`, the
overlay source is a `git archive` export of that commit placed under <out>. Refuses links, `target/` and `.git`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

OVERLAY_ROOTS = ("experimental/ace", "crates/auto-tool-execution", "stdlib/ace", "crates/auto-bindgen")
SKIP_DIRS = {"target", ".git", "__pycache__", ".pytest_cache", ".runner-build", ".runner-scratch"}
UNITS = (
    "experimental/autographics-auto-driver",
    "experimental/autographics-prototype",
    "experimental/age-ace-session",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head(repo: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def copy_tree_clean(src: Path, dst: Path) -> int:
    count = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in sorted(files):
            sp = Path(root) / name
            if sp.is_symlink() or sp.is_junction():
                raise SystemExit(f"link forbidden in engine closure: {sp}")
            if name.endswith(".pyc"):
                continue
            shutil.copy2(sp, target_dir / name)
            count += 1
    return count


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-023 engine snapshot builder")
    ap.add_argument("--auto-ui", type=Path, required=True, help="read-only auto-ui checkout")
    ap.add_argument("--auto-lang", type=Path, required=True, help="read-only auto-lang checkout")
    ap.add_argument(
        "--auto-lang-commit",
        default=None,
        help="export overlay roots from this auto-lang commit via `git archive` "
        "(use when the checkout HEAD has moved past overlay.json's source stamp)",
    )
    ap.add_argument("--out", type=Path, required=True, help="snapshot scope directory (outside repos)")
    args = ap.parse_args()

    auto_ui = args.auto_ui.resolve()
    auto_lang = args.auto_lang.resolve()
    out = args.out.resolve()
    for repo in (auto_ui, auto_lang):
        if out == repo or repo in out.parents or out in repo.parents:
            raise SystemExit(f"--out must be outside the upstream checkouts: {out}")
    dst = out / "auto-ui"
    if dst.exists():
        shutil.rmtree(dst)
    copied = 0
    for unit in UNITS:
        src = auto_ui / unit
        if not src.is_dir():
            raise SystemExit(f"missing engine unit: {src}")
        copied += copy_tree_clean(src, dst / unit)

    driver = dst / "experimental" / "autographics-auto-driver"
    overlay = json.loads((driver / "sdk" / "overlay" / "overlay.json").read_text(encoding="utf-8"))

    overlay_source = auto_lang
    if args.auto_lang_commit:
        sha = subprocess.check_output(
            ["git", "-C", str(auto_lang), "rev-parse", "--verify", args.auto_lang_commit + "^{commit}"],
            text=True,
        ).strip()
        export = out / f"auto-lang-{sha[:10]}"
        if export.exists():
            shutil.rmtree(export)
        export.mkdir(parents=True)
        data = subprocess.check_output(
            ["git", "-C", str(auto_lang), "archive", "--format=tar", sha, "--", *OVERLAY_ROOTS]
        )
        subprocess.run(["tar", "-xf", "-", "-C", str(export)], input=data, check=True)
        overlay_source = export
        auto_lang_commit = sha
    else:
        auto_lang_commit = git_head(auto_lang)

    # Materialize the overlay layer from the auto-lang checkout (hash-checked upstream tool).
    res = subprocess.run(
        [sys.executable, "-I", "tools/apply_overlay.py", str(overlay_source)],
        cwd=str(driver),
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print(res.stdout + res.stderr, file=sys.stderr)
        raise SystemExit(
            "overlay could not be materialized from the given auto-lang checkout "
            "(the checkout must contain the files named by overlay.json byte-for-byte)"
        )
    res = subprocess.run(
        [sys.executable, "-I", "tools/prepare_sdk.py", "--verify-only"],
        cwd=str(driver),
        capture_output=True,
        text=True,
    )
    ok = res.returncode == 0
    print(res.stdout.strip())
    if not ok:
        print(res.stderr, file=sys.stderr)
        raise SystemExit("snapshotted SDK failed prepare_sdk.py --verify-only")

    manifest = {
        "schema": "ag-examples.engine-snapshot/1",
        "auto_ui_commit": git_head(auto_ui),
        "auto_lang_commit": auto_lang_commit,
        "overlay_source": overlay.get("source"),
        "overlay_sha256": sha256_file(driver / "sdk" / "overlay" / "overlay.json"),
        "overlay_files": len(overlay.get("files", {})),
        "sdk_verify": res.stdout.strip(),
        "copied_files": copied,
    }
    (out / "engine-snapshot.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"engine snapshot: {dst} ({copied} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
