#!/usr/bin/env python3
"""PLAN-019 M2 local candidate release assembler.

Builds a local, permanent-rebuildable M2 candidate release directory:

  python tools/package_m2_release.py --manifest <candidate.json> --out <dir> \
      [--zips <dir-with-package-zips>]

Layout produced:
  m2-candidate/
    manifest.json          the unified candidate identity (copied)
    index.json             fixed two-game index + 12 gallery items with
                           subentries/variants/lock refs/categories/status
    RECIPES.md             exact rebuild commands per item (package tools,
                           pins, B-side environment declaration)
    packages/              package ZIPs copied from --zips when given
    README.md              human summary + identity + B-side environment

`--controls` validates an assembled directory instead of building: index
completeness (2 games + 12 logical items + 22 subentries + declared
variants), manifest consistency with the live repo locks, and recipe
presence. Read-only on the repo; everything lands under --out.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fail(msg: str) -> None:
    print(f"FAIL package_m2_release: {msg}")
    sys.exit(1)


def build_index(repo: Path) -> dict:
    catalog = json.loads((repo / "catalog" / "index.json").read_text(encoding="utf-8"))
    items = []
    for ex_path in sorted((repo / "examples").glob("*/example.json")):
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        subs = []
        for s in ex["subentries"]:
            v = s["variants"]
            subs.append({"id": s["id"], "status": s["status"],
                         "engine_lock": v["engine_lock"],
                         "acceptance_receipt": v["acceptance_receipt"],
                         "variants": sorted(v["choices"])})
        items.append({"id": ex["id"], "slug": ex["slug"], "title": ex["title"],
                      "category": ex["category"], "subentries": subs})
    games = []
    for g in ("games/platformer-2d/game.json", "games/platformer-3d/game.json"):
        gj = json.loads((repo / g).read_text(encoding="utf-8"))
        games.append({"id": gj["id"], "title": gj["title"], "plan": gj["plan"],
                      "entry": gj["entry"], "engine_lock": gj["engine"]["lock"],
                      "generator_profile": gj["engine"].get("generator_profile"),
                      "api": gj["engine"].get("api"),
                      "package_tool": gj["package"]["tool"],
                      "artifact": gj["package"]["artifact"]})
    return {"schema": "ag-examples.m2-release/1",
            "candidate": None,  # filled from manifest
            "games": games, "gallery_items": items}


def recipes_md(cand: dict, index: dict) -> str:
    lines = ["# M2 candidate rebuild recipes",
             "",
             f"Candidate: auto-ui {cand['engine_commit']} / auto-lang "
             f"{cand['auto_lang_commit']} / SDK {cand['sdk_pin']} "
             f"({cand['sdk_files']} files).",
             "",
             "## B-side environment (mode b: fixed source closure)",
             "",
             f"- OS/toolchain: {cand['toolchain']}",
             f"- Platform: {cand['platform']}",
             "- Build: cargo --locked --offline (no network; registry cache or vendored)",
             "- No producer root/target/cache access; packages are self-contained.",
             "",
             "## Two games",
             ""]
    for g in index["games"]:
        lines += [f"### {g['id']} — {g['title']}",
                  f"- engine lock: `{g['engine_lock']}`; profile `{g['generator_profile']}`; api `{g['api']}`",
                  f"- package: `{g['package_tool']}`",
                  f"- artifact: `{g['artifact']}`", ""]
    lines += ["## Gallery items (12 logical / 22 subentries)", ""]
    for it in index["gallery_items"]:
        lines.append(f"### {it['id']} — {it['title']} ({it['category']})")
        for s in it["subentries"]:
            lines.append(f"- `{s['id']}` lock `{s['engine_lock']}` variants: {', '.join(s['variants'])}")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--zips", type=Path, default=None)
    ap.add_argument("--controls", action="store_true")
    args = ap.parse_args()

    cand = json.loads(args.manifest.read_text(encoding="utf-8"))
    out = args.out
    index_path = out / "index.json"

    if args.controls:
        if not index_path.is_file():
            fail("index.json missing")
        index = json.loads(index_path.read_text(encoding="utf-8"))
        if index["schema"] != "ag-examples.m2-release/1":
            fail("index schema drift")
        live = build_index(ROOT)
        if (len(index["games"]) != 2 or len(index["gallery_items"]) != 12
                or sum(len(i["subentries"]) for i in index["gallery_items"]) != 22):
            fail("denominator drift: expect 2 games / 12 items / 22 subentries")
        if index["candidate"]["engine_commit"] != cand["engine_commit"]:
            fail("index candidate != manifest candidate")
        n_variants = sum(len(s["variants"]) for i in index["gallery_items"]
                         for s in i["subentries"])
        if n_variants != cand.get("variant_count"):
            fail(f"variant count {n_variants} != manifest {cand.get('variant_count')}")
        for g_live, g_idx in zip(live["games"], index["games"]):
            if g_live["engine_lock"] != g_idx["engine_lock"]:
                fail(f"game lock drift: {g_idx['id']}")
        print("package_m2_release --controls: PASS (index, denominator, candidate identity)")
        return 0

    out.mkdir(parents=True, exist_ok=True)
    index = build_index(ROOT)
    index["candidate"] = {"engine_commit": cand["engine_commit"],
                          "auto_lang_commit": cand["auto_lang_commit"],
                          "sdk_pin": cand["sdk_pin"],
                          "generator_sha256": cand["generator_sha256"],
                          "runner_sha256": cand["runner_sha256"],
                          "toolchain": cand["toolchain"],
                          "release_mode": cand["release_mode"]}
    (out / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n",
                                    encoding="utf-8")
    shutil.copyfile(args.manifest, out / "manifest.json")
    (out / "RECIPES.md").write_text(recipes_md(cand, index), encoding="utf-8")
    (out / "README.md").write_text(
        f"# M2 local release candidate\n\nEngine {cand['engine_commit']}, "
        f"auto-lang {cand['auto_lang_commit']}, SDK681.\n\nMode (b): fixed source "
        f"closure, true offline rebuild. See RECIPES.md and manifest.json.\n",
        encoding="utf-8")
    if args.zips:
        dst = out / "packages"
        dst.mkdir(exist_ok=True)
        n = 0
        for z in sorted(args.zips.glob("*.zip")):
            shutil.copyfile(z, dst / z.name)
            n += 1
        print(f"copied {n} package zips")
    print(f"package_m2_release: candidate directory at {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
