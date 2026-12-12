# Plan 064: Xianxia Phase 1 OTS & 3D Aerial Combat Playability Verification

- **Status**: Completed (Archived)
- **Scope**: `tools/verify_f3_xianxia_playable.py`, `showcases/ai-3d-games/xianxia_cloud_realm/xianxia-cloud-realm.exe`
- **Companion Plan**: `auto-ui/docs/plans/archive/206-xianxia-phase1-ots-3d-flight-and-aerial-combat.md`

## Goals
1. Extend `tools/verify_f3_xianxia_playable.py` to assert OTS horizontal yaw rotation, vertical pitch aiming at airborne enemies, Sword Flight (`action_flight_frames`, `action_peak_altitude`), omnidirectional 3D spell casts, 3D lock-on, and aerial hits across all 3 realms at `>= 60 FPS`.
2. Rebuild and ship updated `xianxia-cloud-realm.exe` after visual inspection and archive/merge on `master`.

## Verification Outcomes
- `verify_f3_xianxia_playable.py`:
  - `combat_stage1`: `yaw=197.1°`, `pitch=107.8°`, `alt=12.1m`, `1.09ms`
  - `Stage 1 AV PASS`: `0.42ms` (`yaw=576.9°`, `pitch=107.8°`, `alt=12.1m`, `spells=5`, `air_hits=17`)
  - `Stage 1 AC PASS`: `0.34ms`
  - `Stage 2 AV PASS`: `0.26ms` (`yaw=439.9°`, `pitch=90.3°`, `alt=12.7m`, `spells=7`, `air_hits=33`)
  - `Stage 3 AV PASS`: `0.29ms` (`yaw=445.9°`, `pitch=85.7°`, `alt=12.6m`, `spells=8`, `air_hits=38`)
