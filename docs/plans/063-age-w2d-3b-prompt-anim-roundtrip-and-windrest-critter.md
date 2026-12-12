---
id: 063
title: "AGE 2D W2D-3B: Prompt-to-Anim Roundtrip & WindRest Haven Duckling Critter"
status: drafting
sibling_plan: ../../../auto-ui/docs/plans/205-age-w2d-3b-sprite-anim-editor-and-prompt-to-anim.md
---

# PLAN-063 — AGE 2D W2D-3B: Prompt-to-Anim Roundtrip & WindRest Haven Critter Gate

## Goal
Validate `age-2d-studio` prompt-to-animation generation, deterministic post-processing, notify/socket authoring, onion-skin preview capture, and `age.sprite/1` consumption inside `games/windrest-haven`.

## Tasks
- **T1 (`examples/2d/sprite_anim_prompt_roundtrip/prompt_anim_script.json`)**: Author deterministic studio script exercising `generate_prompt_anim` (`offline_procedural`, 4 directions x 4 frames), `edit_sprite_notify`, `set_sprite_socket`, `capture_onion_skin`, and `save`.
- **T2 (`games/windrest-haven/assets/village_duckling.{png,sprite.json}`)**: Generate authentic `age.sprite/1` duckling sprite sheet and PNG via `age-2d-studio.exe`.
- **T3 (`games/windrest-haven/runner/src/world.rs`)**: Add `loads_studio_generated_duckling_sprite_sheet_and_notifies` test verifying `village_duckling.sprite.json` schema, 4-way clips, foot alignment jitter bounds, notifies, sockets, and backing PNG dimensions.
- **T4 (`examples/2d/verify_w2d_3b.py`)**: Create full regression gate verifying `sprite_anim_prompt_roundtrip`, `windrest-haven-runner` (21/21 + `--release` zero warnings), and chaining `verify_w2d_3a.py` -> `2b` -> `2a` -> `1b` -> `1a`.
- **T5 (Gate Run)**: Pass `python examples/2d/verify_w2d_3b.py` cleanly.
- **T6 (Archive & Merge)**: Archive `PLAN-063`, merge `--no-ff` into `age-examples` `master`, remove `.worktree/plan-063`, rebuild `WindrestHaven.exe`, and re-verify on `master`.
