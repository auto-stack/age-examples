# ag-examples — AutoGraphics Gallery basic six (PLAN-877 / GY-A)

Local content repository for the six basic AutoGraphics gallery examples
(G01..G06, ten subentries). Engine work never happens here: the AutoGraphics
engine (frozen `autographics-dev` commit, see `engine-lock.json`) is a fixed
external dependency and is passed explicitly to the launcher with `--engine`.

## Layout

- `catalog/index.json` — machine-readable catalog (six logical IDs, ten subentries).
- `engine-lock.json` — pinned engine identity (commit, SDK, locks, runner SHA-256).
- `examples/<slug>/` — one directory per logical ID: `README.md`, `example.json`,
  one project directory per subentry (`scene.agscene` + optional scripts/assets).
- `tools/gallery.py` — list / validate / catalog / launch / package.
- `tests/test_gallery.py` — structural and identity negative controls.
- `licenses/<sha256>.LICENSE` — per-asset license and provenance records.
- `previews/<slug>/` — acceptance summaries and small preview images.

## Quick start

```powershell
python tools/gallery.py list
python tools/gallery.py validate --all
python tools/gallery.py launch g01/main --engine <path\to\autographics-authoring.exe>
python tools/gallery.py package g01 --output out/g01.zip
```

The launcher refuses engines whose SHA-256 does not match `engine-lock.json`;
examples are verified against that pinned build only. A normal launch opens the
real editor/play window (close it to exit); `--frames N --report P` bounds an
automated run and writes the public report. Probe flags are never emitted by
this tool.

## Scope and honesty

- Verified platform: windows-native-x64 only. Every other platform is untested.
- The static catalog output is a local browsing index, not a WebGPU online run.
- g04 entries are editor tutorials (capability class E): they demonstrate
  editing tools and are not public Auto script APIs.
- Not included by design: G07..G12, new engine APIs, real games, browser/online
  engine, remote publishing, asset store/download/package manager.
