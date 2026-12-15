# PLAN-108: Phase 5 P1 (`W2D-21`) — Batching, Stretch Scaling, Chunk Streaming & Layered BGM Gate

> **Owner**: `age-examples` (`examples/2d/verify_w2d_21.py`)  
> **Phase / Design**: Phase 5 P1 (`W2D-21`), governed by `auto-ui/docs/design/autographics/age-2d-phase5-p1-batching-studio4-design.md` & `PLAN-246`  
> **Worktree**: `D:\autostack\age-examples-w2d21` (`branch: plan-108-w2d21`)  
> **Status**: `COMPLETED`

---

## 1. Objectives

1. **End-to-End Isolated `.pck` Gate (`examples/2d/verify_w2d_21.py`)**:
   - Pack a `120x120`-world scene with `chunk_stream`, `layered_bgm`, `stretch_mode: "canvas_items"`, `stretch_aspect: "keep"`, and `ui_tree` HUD overlay into `w2d21_perf.pck` via `age-2d-studio.exe`.
   - Run `age-2d-window.exe --pck` in an isolated empty directory verifying:
     * `run_batch_benchmark` (`10,000` sprites across `3` atlases) -> `batch_draw_calls <= 6` & `batch_savings_ratio >= 0.99`,
     * `set_bgm_layers` (`explore=0, combat=1`, `fade_sec=1.0`) + `step_bgm` -> `combat >= 0.95`, `explore <= 0.05`,
     * Captures at `1280x720`, `1600x720` (`Keep` pillarbox `[160, 0, 1280, 720]`), and `800x480` (`Expand` + chunk streaming across world coords),
     * Chains `verify_w2d_20.py --skip-chains` unless `--skip-chains`.
   - Visually inspect all 3 PNGs via `read_file`.

## 2. Acceptance Checklist

- [x] `verify_w2d_21.py` passes (`batch=10000->3 draws, savings=0.9997, chunks=9, combat_bgm=1.00`, `[PASS] chained verify_w2d_20`, `ALL W2D-21 GATES PASSED`).
- [x] All 3 captured PNGs (`1280x720`, `1600x720`, `800x480`) pass visual inspection.
- [x] Archived & merged `--no-ff` onto `master`, worktree cleaned up.
