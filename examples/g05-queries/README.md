# G05 — segment and sweep query lab

- Purpose: demonstrate the two public query families — nearest-hit segment
  casts (behavior v3) and swept AABB movement (behavior v4) — against a fixed
  target set, in 2D and 3D.
- Capability: C05 (bounded queries/motion).
- Subentries: `g05/2d`, `g05/3d`. Each project follows the shared sample
  layout convention (actor + AABB target + marker/door/point-marker display
  objects) so the engine's independent numeric probes can audit the scripts;
  scripts `segment.at` (v3) and `sweep.at` (v4) are in each project.
- Operate: launch binds the segment script by default; the sweep script runs
  via the subentry's behavior variant (see example.json). The actor moves with
  arrow keys (A/D), markers display hit node/t/point/normal, the door object
  shows hit/no-hit.
- Acceptance oracle: the engine's segment/sweep probes recompute nearest hits
  independently (slab/swept math over all objects) and compare them with the
  script's actual query calls (segment-trace records, user source hash bound);
  a changed script (different query parameters) must produce genuinely
  different results; narrow-phase and partial-frame negatives must fail.
- Supports: finite AABB segment/sweep, nearest hit, start overlap, no-hit,
  contact with clearance. Rejects/does not claim: infinite rays, triangle-
  exact mesh picking, full physics, dynamic solids.
- Modify & restore: scripts are data — edit parameters (reach/speed/clearance)
  and relaunch; `variants/` keeps the reviewed baselines.
