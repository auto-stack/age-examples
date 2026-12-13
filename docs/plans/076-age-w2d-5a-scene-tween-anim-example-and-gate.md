---
id: 076
title: "AGE W2D-5A: scene_tween_anim Example & Verification Gate"
status: in_progress
---

# PLAN-076 — AGE W2D-5A Example & Verification Gate

## Scope
1. Create `examples/2d/scene_tween_anim/` using `"schema": "age.game2d/2"` to exercise `agp::scene2d`:
   - Parent-child `Transform2D` hierarchy (`stage/spinner` -> `orbit_orb`) + `Prefab2D` (`orb.prefab2d.json`) runtime instantiation.
   - `Timer2D` timeout + `Area2D` overlap detection signals on `SignalBus2D`.
   - `TweenNode` (`Back::Out` elastic scale bounce + glide) and `PlayTrackAnim` (`AnimationPlayer2D` multi-track animation + method callback signal).
2. Create `examples/2d/verify_w2d_5a.py` verifying headless run, 3 distinct non-blank captures, signals, and optional `verify_w2d_3b.py` chain.
