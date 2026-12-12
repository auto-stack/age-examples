# PLAN-058: AGE F5 Splat Museum Hybrid 3-Gallery Interactive Overhaul & Proof

**Date**: 2026-12-12  
**Status**: Completed  
**Upstream Plan**: `auto-ui/PLAN-200`

## Checklist
- [x] Created `tools/splat_museum_builder.py` synthesizing offline CC0 `.wav` SFX (`exhibit-stamp.wav`, `param-tick.wav`, `tour-complete.wav`) and `assets/LICENSE.md`.
- [x] Emitted 3 playable Wave 3 3DGS hybrid galleries (`stages/star_rotunda`, `stages/bonsai_atrium`, `stages/celestial_ring_vault`) + `game.json` (`profile: "wave3"`, `hud: "museum"`) preserving `src/main.at` and `showcase.json` Wave 3 parity.
- [x] Created `tools/verify_f5_museum_playable.py` asserting FPS >= 60 (`AV` + `AC`), 3-gallery `--smoke-museum-autopilot` `CURATOR TOUR COMPLETE!` (`museum_inspected == 3`, `museum_tuned == True`, `museum_splat_count == 32768`, Twilight Vault lighting on Stage 3), and visually inspected tour & victory screenshots.
- [x] Passed `verify_f5_museum_playable.py` (`Stage 1 AV 1.21ms / AC 1.34ms`, `Stage 2 AV 0.94ms`, `Stage 3 AV 1.35ms`) and Wave 3 `AV`/`AC`/`A2R` parity + controls (`0` channel diff; `verify_metadata` pre-check skipped due to pre-existing upstream `examples/2d: example.json missing`). Bundled `splat-museum-hybrid.exe` and merged to `master`.
