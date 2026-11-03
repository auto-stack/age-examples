# g10/textures — node3d-presentation author sources

The original G10 textures entry re-authored on the auto-ui PLAN-034
`components-3d-presentation` profile (delivery 93eaa907; engine lock
`engine-locks/auto-ui-034.json`).

- `src/main.at` / `src/main-alt.at` — the two public author variants; the only
  difference is the toggle amplitude (main `0.8 - .cx`, alt `1.6 - .cx`),
  reproducing the original `x = amplitude*(tick%2)` and the tick2-hide /
  tick3-restore flag visibility.
- `src/resources.at` — four named `textured3d.glb` declarations. The author
  tree re-materializes the frozen original raw bytes at the URI-relative layout
  the public import admits (`assets/*.glb` + `assets/Textures/colormap.png` for
  the Kenney set, `uv/uv-material-probe.glb` + `uv/asymmetric-checker.png` +
  `uv/checker-alt.png` for the self-made probe). The original
  `textures/assets/` directory stays byte-untouched; copies are read-only and
  pinned: platform 78c5ed4d…, coin a3fb8f77…, flag 0ba84ff4…, colormap
  106cf02e…, probe f9a8f156…, asymmetric checker 6cc32916…, checker-alt
  c2d29668… (Kenney CC0, upstream 3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0;
  probe CC0 per `sources/generate.py`).
- `generated/main/`, `generated/main-alt/` — frozen products of the exact
  three-step CLI (lower → resource-meta → lower --resources). Never
  hand-edited; any src change invalidates Ready and must regenerate
  byte-identically.
- Historical legacy files (`scene.agscene`, `main.at`, `main-alt.at`,
  `asset-manifest.json`, `checker-alt.png`, `assets/`) stay byte-preserved as
  the PLAN-005/006 history.
