---
id: 088
title: "AGE W2D-10: Studio 2.0 Workflow, PCK Packager & Phase-2 Grand Gate"
status: in_progress
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-088 — AGE W2D-10 Studio 2.0 Verification & Grand Gate

## Scope
1. `examples/2d/verify_w2d_10.py`:
   - Locates `age-2d-studio.exe`, stages a 2D project fixture, and drives a full `Studio2dSession` 2.0 script exercising `SceneAddNode`, `SceneSelectNode`, `SceneSetGizmo`, `SceneGizmoTransform`, `SceneUndo`, `SceneRedo`, `SceneInspectorSet`, `SceneAddSignal`, `SceneAddAnimKey`, `AddDebugShapes`, `CaptureDebugOverlay("studio_debug_overlay")`, `RecordProfileFrame`, and `ExportPck`.
   - Verifies report fields (`scene_nodes >= 3`, undo/redo restored position, `scene_signal_bindings >= 1`, `scene_anim_clips >= 1`, `profiler_summary.frame_count >= 2`, `pck_verified_entries >= 2`, `AGEPCK01` magic + `ExportManifest` schema + SHA-256 verification, and non-blank `studio_debug_overlay.png`).
   - Verifies `windrest-haven-runner` (`>= 53/53`, zero-warning `--release`) and chains `verify_w2d_9b.py`.
