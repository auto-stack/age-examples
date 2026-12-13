---
id: 086
title: "AGE W2D-9A: Skeleton/IK + Polygon NavMesh/RVO + RichText/I18n Showcase"
status: in_progress
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-086 — AGE W2D-9A Skeleton/IK + Polygon NavMesh/RVO + RichText/I18n Demo

## Scope
1. `examples/2d/skeleton_navmesh_richtext_2d/`:
   - `tools/gen_w2d9_assets.py` generating `tiles.png`, `tileset.json`, `map.json`.
   - `project.json` configuring a 3-bone articulated crane + 2-bone IK arm, concave L-shaped `nav_region`, multi-agent `rvo_crowd`, and bilingual (`en` / `zh_CN`) BBCode `i18n` table.
   - `actions.json` solving 2-bone & FABRIK IK (`frame_ik_pose.png`), stepping RVO crowd along NavMesh funnel corridor (`frame_nav_crowd.png`), and switching locale to `zh_CN` with BBCode typewriter reveal (`frame_richtext_i18n.png`).
2. `examples/2d/verify_w2d_9a.py`:
   - Verifies `ik_end_effector_err < 1e-2`, `nav_path_len >= 2`, `rvo_min_clearance >= -0.02`, `active_locale == "zh_CN"`, non-empty rendered bilingual string, and 3 distinct non-blank PNGs (visually inspected).
   - Chains `verify_w2d_8b.py` unless `--skip-8b` is passed.
