# g10/animation — node3d-presentation author sources

The original G10 animation entry re-authored on the auto-ui PLAN-034
`components-3d-presentation` profile (delivery 93eaa907; engine lock
`engine-locks/auto-ui-034.json`).

- `src/main.at` / `src/main-alt.at` — the two public author variants; the only
  difference is the phase rate (main `phase + dt`, alt `phase + dt * 2.0`).
  Movement, camera-relative facing, jump/grounded, clip selection
  (idle 1 / walk 2 / air 3 by named ClipRef), yaw radians and the r40 sphere
  trigger keep the original values; the generated input face is the
  one-credit `ag_actions_snapshot` (original 32-branch budget).
- `src/resources.at` — one named `animated3d.glb` declaration. The author tree
  re-materializes the frozen original character bytes at the URI-relative
  layout the public import admits (`assets/character.glb` +
  `assets/Textures/colormap.png`; the GLB declares `uri:Textures/colormap.png`
  and the frozen original `animation/assets/` dir holds exactly two
  hash-named files). Copies are read-only and pinned: character 7112f6a0…
  87624 B (8 nodes, static/idle/walk/jump clips, 44 LINEAR channels, no
  skins), colormap 106cf02e… 10108 B 512×512 (Kenney CC0, upstream
  3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0).
- `generated/main/`, `generated/main-alt/` — frozen products of the exact
  three-step CLI (lower → resource-meta → lower --resources). Never
  hand-edited; any src change invalidates Ready and must regenerate
  byte-identically.
- Historical legacy files (`scene.agscene`, `main.at`, `main-alt.at`,
  `scripts/`, `assets/`) stay byte-preserved as the PLAN-006 history.
