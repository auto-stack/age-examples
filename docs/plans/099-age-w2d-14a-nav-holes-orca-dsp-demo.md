# PLAN-099: AGE Wave 2D-14A — Holed Multi-Region NavMesh, 20-Agent ORCA & Audio DSP Demo

> **Owner**: `age-examples` (`examples/2d/nav_holes_orca_dsp_2d`)  
> **Phase / Design**: Phase 3 Wave 4 (`W2D-14A`), paired with engine `auto-ui` `PLAN-238`  
> **Worktree**: `D:\autostack\age-examples-w2d14a` (`branch: plan-099-w2d14a`)  
> **Status**: `IN_PROGRESS`

---

## 1. Objectives

1. Showcase **W2D-14** features in `examples/2d/nav_holes_orca_dsp_2d`:
   - 2 navigation regions: left cobblestone plaza with **2 interior pillar holes** + right river island, joined via a cross-channel `NavigationLink2D` bridge and a toggleable dynamic `NavigationObstacle2D`.
   - 20-agent ORCA antipodal crossing crowd around the plaza & obstacle without overlap or deadlock.
   - `cave_reverb` `AudioBusGraph` DSP chain + continuous `SpatialStreamHandle` waterfall emitter tracked as the listener moves.
2. Provide `examples/2d/verify_w2d_14a.py` capturing 3 distinct GPU frames (`frame_holed_nav_path.png`, `frame_orca_20_crossing.png`, `frame_nav_link_and_dsp.png`) and asserting telemetry invariants + visual PNG review.

## 2. Acceptance Checklist

- [ ] `examples/2d/nav_holes_orca_dsp_2d` created (`project.json`, `actions.json`, `atlas.png`, `tileset.json`, `map.json`, `README.md`).
- [ ] `examples/2d/verify_w2d_14a.py` passes with 3 distinct non-blank PNGs visually verified via `read_file`.
- [ ] Archived & merged `--no-ff` to `master`, worktree cleaned up.
