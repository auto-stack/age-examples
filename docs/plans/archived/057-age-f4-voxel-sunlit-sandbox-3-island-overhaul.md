# PLAN-057: AGE F4 Voxel Sunlit Sandbox 3-Island Overhaul & Playable Proof

**Date**: 2026-12-12  
**Status**: Completed  
**Upstream Plan**: `auto-ui/PLAN-199`

## Checklist
- [x] Created `tools/voxel_sandbox_builder.py` generating offline CC0 `.wav` SFX (`mine-stone.wav`, `place-block.wav`, `lantern-chime.wav`, `switch-slot.wav`, `victory-chime.wav`) and `assets/LICENSE.md`.
- [x] Emitted 3 playable Wave 3 voxel islands (`stages/sunlit_isle` Hills, `stages/archway_canyon` Arch, `stages/lantern_citadel` Flat Night) + `game.json` (`profile: "wave3"`, `hud: "voxel"`) preserving `src/main.at` and `showcase.json` Wave 3 parity.
- [x] Created `tools/verify_f4_voxel_playable.py` asserting FPS >= 60 (`AV` + `AC`), 3-island `--smoke-voxel-autopilot` `VICTORY!` (`voxel_mined >= target`, `voxel_placed >= target`, greedy mesh `voxel_quads > 0`), and visually inspected build & victory screenshots.
- [x] Passed `verify_f4_voxel_playable.py` (`Stage 1 AV 0.64ms / AC 0.57ms`, `Stage 2 AV 0.83ms`, `Stage 3 AV 0.57ms` with Twilight night mode active) and Wave 3 `AV`/`AC`/`A2R` parity + controls (`80.710s`, 0 channel diff; note `verify_wave3_gate.py`'s `verify_metadata` pre-check hits an unrelated pre-existing `examples/2d: example.json missing` failure from upstream `PLAN-054`). Bundled `voxel-sunlit-sandbox.exe`.
