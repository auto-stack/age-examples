---
id: 076
title: "AGE W2D-5A: scene_tween_anim Example & Verification Gate"
status: done
---

# PLAN-076 — AGE W2D-5A Example & Verification Gate

## Scope
1. Create `examples/2d/scene_tween_anim/` using `"schema": "age.game2d/2"` to exercise `agp::scene2d`:
   - Parent-child `Transform2D` hierarchy (`stage/spinner` -> `orbit_orb`) + `Prefab2D` (`orb.prefab2d.json`) runtime instantiation.
   - `Timer2D` timeout + `Area2D` overlap detection signals on `SignalBus2D`.
   - `TweenNode` (`Back::Out` elastic scale bounce + glide) and `PlayTrackAnim` (`AnimationPlayer2D` multi-track animation + method callback signal).
2. Create `examples/2d/verify_w2d_5a.py` verifying headless run, 3 distinct non-blank captures, signals, and optional `verify_w2d_3b.py` chain.

## Verification Results
- `python examples/2d/verify_w2d_5a.py --auto-ui d:\autostack\auto-ui --skip-3b`: `[PASS] scene_tween_anim (nodes=10, signals=17, clip=ceremony)` / `W2D-5A GATE PASSED`.
- Visually inspected `t0_initial.png`, `t1_mid.png`, and `t2_final.png` via `read_file`: verified parent-child orbit rotation, prefab instantiation, Back::Out tween scaling/gliding, Area2D signal overlap, and AnimationPlayer2D modulate transition.
