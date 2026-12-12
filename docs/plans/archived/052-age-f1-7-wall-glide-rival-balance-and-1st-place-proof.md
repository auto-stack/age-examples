# PLAN-052: AGE F1.7 Low-Friction Wall-Glide, Fair Rival Pacing & 3-Stage 1st-Place Self-Play Proof

**Date**: 2026-12-12  
**Status**: Completed & Verified  
**Upstream Plan**: `auto-ui/PLAN-194`

## Checklist
- [x] Split `build_physics_trimesh` (140 rings) into high-grip `roadway_mesh` (`friction: 0.85`) and strictly vertical curb-aligned `guardrail_mesh` (`floor_w = half_width + 0.70`, `friction: 0.0`, `restitution: 0.08`) for smooth arcade wall-glide, lowered `coachwork` friction (`0.04`) and overhang (`0.84, 0.22, 1.85`), and cleared banked viaduct pier crossbeams.
- [x] Emitted 96-point `game.json` spline waypoints and calibrated rival speeds in real `km/h` scaled by stage lap length (`84/78/72 km/h` S1, `98/92/86 km/h` S2, `106/100/94 km/h` S3).
- [x] Updated `tools/verify_f1_rally_playable.py` to run full 3-lap `--smoke-rally-autopilot` races across all 3 stages and assert `rally_finished == True`, `rally_place == 1`, `rally_respawns == 0`, plus visually verified all 3 `FINISH — 1ST PLACE!` podium screenshots.
- [x] Passed `verify_f1_rally_playable.py` (`S1=162.3fps/48.62s(1ST)`, `S2=160.1fps/69.00s(1ST)`, `S3=169.3fps/113.44s(1ST)`, `AC=371.2fps`, `0` respawns) and `verify_wave2_gate.py --controls` (`PASS Wave 2 gate: 15 paired states, max channel diff 0`).
