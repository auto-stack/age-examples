# PLAN-090: AGE Wave 2D-11A Demo — Unified CharacterBody2D, Area2D & GPU RichText Showcase

> **Owner**: `age-examples` (`examples/2d/character_area_richtext_2d`, `examples/2d/verify_w2d_11a.py`)  
> **Depends On**: `auto-ui` `PLAN-234` (`W2D-11`)  
> **Worktree**: `D:\autostack\age-examples-w2d11a` (`branch: plan-090-w2d11a`)  
> **Status**: `DONE` (verified & archived)

---

## 1. Objectives

Create standalone 2D showcase `examples/2d/character_area_richtext_2d/` and verification script `examples/2d/verify_w2d_11a.py` exercising all W2D-11 capabilities end-to-end via `age-2d-window --headless`:
1. Unified `CharacterBody2d` climbing a `ConcavePolygon` ramp, sliding against a vertical wall, and riding near a `GrooveJoint2D`-constrained block (`frame_slope_wall.png`).
2. `PhysicsArea2d` (`CaveReverb`) overriding gravity & damping upon entry with deterministic `area_enter_events` (`frame_water_area_override.png`).
3. Real GPU `DynamicTextRenderer` rendering bilingual (`zh_CN` / `en`) wrapped BBCode `RichText` with dark outline, drop shadow, `[wave]` animation, and clickable `[url=quest:elder]` hit box verification (`frame_richtext_cjk_url.png`).

---

## 2. Acceptance Checklist

- [x] `verify_w2d_11a.py` passes all assertions (`floor=True, bus=CaveReverb, enters=4, glyphs=434, lines=2, url=quest:elder`).
- [x] All 3 captured PNGs (`frame_slope_wall.png`, `frame_water_area_override.png`, `frame_richtext_cjk_url.png`) visually inspected via `read_file`: crisp GPU Chinese+English glyphs, clear outline/shadow/underline, no missing characters or broken layout.
- [x] Plan archived to `docs/plans/archive/`, merged `--no-ff` to `master`, worktree removed.
