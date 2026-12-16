#!/usr/bin/env python3
"""Deterministic single-PCK packager for 《风栖桃源》 (WindRest Haven).

Stages ONLY runtime assets (`game.json`, `src/*.at`, `assets/**`) into a clean
temporary folder and invokes `age-2d-studio.exe` (`export_pck`) so no build
artifacts, executables, or save files leak into `WindRestHaven.pck`.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

WINDREST_ROOT = Path(__file__).resolve().parents[1]
AGE_EXAMPLES = WINDREST_ROOT.parents[1]
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_studio(auto_ui: Path) -> Path:
    for cand in [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / "age-2d-studio.exe",
        auto_ui / "target" / "release" / "age-2d-studio.exe",
    ]:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"age-2d-studio.exe not found under {auto_ui}")


def build_windrest_pck(
    project_root: Path,
    auto_ui: Path,
    out_pck: Path,
    out_manifest: Path,
) -> dict:
    studio_exe = _find_studio(auto_ui)
    assert (project_root / "game.json").is_file(), f"missing game.json in {project_root}"
    assert (project_root / "src").is_dir(), f"missing src/ in {project_root}"
    assert (project_root / "assets").is_dir(), f"missing assets/ in {project_root}"

    with tempfile.TemporaryDirectory(prefix="windrest_stage_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        stage.mkdir(parents=True, exist_ok=True)

        shutil.copy2(project_root / "game.json", stage / "game.json")
        shutil.copytree(project_root / "src", stage / "src")
        shutil.copytree(project_root / "assets", stage / "assets")

        script_path = tmp_path / "pack_script.json"
        script_path.write_text(
            json.dumps(
                [
                    {
                        "op": "export_pck",
                        "title": "WindRestHaven",
                        "platform": "desktop_win64",
                        "entry_point": "game.json",
                        "out_pck": "WindRestHaven.pck",
                        "out_manifest": "WindRestHaven.manifest.json",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "pack_report.json"

        proc = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(script_path),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"age-2d-studio export_pck failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
            )

        out_pck.parent.mkdir(parents=True, exist_ok=True)
        out_manifest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_dir / "WindRestHaven.pck", out_pck)
        shutil.copy2(out_dir / "WindRestHaven.manifest.json", out_manifest)
        return json.loads(rep_path.read_text(encoding="utf-8"))


def build_pure_auto_pck(
    project_root: Path,
    auto_ui: Path,
    out_pck: Path,
    out_manifest: Path,
) -> dict:
    """Packs Zero-Rust Pure-Auto WindRest Haven (`project.json` + `zones/` + `scripts/` + `ui/` + `assets/`)."""
    studio_exe = _find_studio(auto_ui)
    for req_file in ["project.json", "ui/windrest_hud.json"]:
        assert (project_root / req_file).is_file(), f"missing {req_file} in {project_root}"
    for req_dir in ["zones", "scripts", "assets"]:
        assert (project_root / req_dir).is_dir(), f"missing {req_dir}/ in {project_root}"

    with tempfile.TemporaryDirectory(prefix="windrest_pure_auto_stage_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        stage.mkdir(parents=True, exist_ok=True)

        shutil.copy2(project_root / "project.json", stage / "project.json")
        shutil.copytree(project_root / "zones", stage / "zones")
        shutil.copytree(project_root / "scripts", stage / "scripts")
        shutil.copytree(project_root / "ui", stage / "ui")
        shutil.copytree(project_root / "assets", stage / "assets")

        script_path = tmp_path / "pack_script.json"
        script_path.write_text(
            json.dumps(
                [
                    {
                        "op": "export_pck",
                        "title": "WindRestHavenAuto",
                        "platform": "desktop_win64",
                        "entry_point": "project.json",
                        "out_pck": "WindRestHavenAuto.pck",
                        "out_manifest": "WindRestHavenAuto.manifest.json",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "pack_report.json"

        proc = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(script_path),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"age-2d-studio export_pck (pure-auto) failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
            )

        out_pck.parent.mkdir(parents=True, exist_ok=True)
        out_manifest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_dir / "WindRestHavenAuto.pck", out_pck)
        shutil.copy2(out_dir / "WindRestHavenAuto.manifest.json", out_manifest)
        return json.loads(rep_path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=WINDREST_ROOT)
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--pure-auto", action="store_true")
    parser.add_argument("--out-pck", type=Path, default=None)
    parser.add_argument("--out-manifest", type=Path, default=None)
    args = parser.parse_args()

    if args.pure_auto:
        out_pck = args.out_pck or (WINDREST_ROOT / "WindRestHavenAuto.pck")
        out_man = args.out_manifest or (WINDREST_ROOT / "dist" / "WindRestHavenAuto.manifest.json")
        rep = build_pure_auto_pck(args.project, args.auto_ui, out_pck, out_man)
    else:
        out_pck = args.out_pck or (WINDREST_ROOT / "dist" / "WindRestHaven.pck")
        out_man = args.out_manifest or (WINDREST_ROOT / "dist" / "WindRestHaven.manifest.json")
        rep = build_windrest_pck(args.project, args.auto_ui, out_pck, out_man)
    entries = rep.get("pck_verified_entries", 0)
    size_mb = out_pck.stat().st_size / (1024.0 * 1024.0)
    print(f"[PASS] Packed {out_pck} ({size_mb:.2f} MiB, {entries} verified VFS entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
