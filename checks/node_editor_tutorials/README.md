# node_editor_tutorials — oracle binding (PLAN-018)

The g04/2d and g04/3d editor-tutorial acceptance oracles are NOT re-implemented
in this directory. The delivered auto-ui/PLAN-040 editor-projects chain owns
the project-scoped editing oracles, and PLAN-018's T-02 wiring proof bound the
migrated products to that chain byte-for-byte; duplicating a Rust adapter here
would double-own the same oracles without adding evidence. This file records
the binding so every oracle name in the per-subentry receipts resolves to one
owning, independently reviewed artifact.

| receipt oracle (g04/2d) | owning evidence |
|---|---|
| E01-2d-project-editor-auto-gpu | driver `tests/node_editor_projects.rs::g04_2d_project_nav_grid_pick_drag_undo_redo_cancel_gpu` (actual Auto interaction + real GPU composite reads on these product bytes) |
| E02-2d-20-stage-map-nonos-tier | driver `original_stage_table_is_fully_mapped` (all 20 probe stages bound auto/os; non-OS tier green; OS tier = plan D-02 named pending) |
| E03-2d-stage-records-nonos-tier | driver stage/message record coverage in the same battery (probe records analog; the raw 20-phase OS probe run stays D-02 pending) |
| E04-2d-partial-evidence-rejected | executed negatives in `tools/verify_node_editor_tutorials.py`: truncated product rejected at load, fidelity mutations refuse, wrong-source binding refuses; the 1-frame partial-PROBE refusal needs real posted OS input — D-02 named pending, not claimed |
| E05-2d-normal-launch-smoke | `tools/verify_node_editor_tutorials.py`: runner `--frames 60` public CLI launch, gallery route |
| E10-2d-save-reopen-saveas-baseline | driver `saveas_copy_edits_survive_reopen_and_baseline_stays_immutable` + `save_faults_stale_revisions_and_recovery` + `twenty_round_open_edit_close_owners_stay_settled` (covers the persistence the original 2d probe lacked) |
| E11-2d-baseline-byte-frozen | `tools/verify_node_editor_tutorials.py` regeneration control: src -> products byte-identity vs the committed baseline and the 040 frozen fixture products |

| receipt oracle (g04/3d) | owning evidence |
|---|---|
| E06-3d-project-editor-save-evidence | driver `g04_3d_project_grid_occlusion_axes_snap_save_reopen_play_restore` (the new project's own editing/saving evidence; the default-document 34-phase OS probe stays as the historical control, D-02 pending) |
| E07-3d-34-stage-map-nonos-tier | driver `original_stage_table_is_fully_mapped` (all 34 stages: grid-composite/grid-occlusion/auto-drag/save-reopen/focus-cancel/play-restore/cross-button-capture; OS tier = D-02 named pending) |
| E08-3d-partial-evidence-rejected | executed negatives in `tools/verify_node_editor_tutorials.py` (same tier split as E04; D-02 pending not claimed) |
| E09-3d-normal-launch-smoke | `tools/verify_node_editor_tutorials.py`: runner `--frames 60` on the generated 3d project |
| E10-3d-save-reopen-saveas-baseline | driver saveas/faults/20-round tests (same as 2d row) |
| E11-3d-baseline-byte-frozen | regeneration control (same as 2d row) |

Named negatives (`neg_*` receipt rows, produced by
`tools/verify_node_editor_tutorials.py`): wrong-scene rejection (a default
document/foreign scene does not satisfy the project-bound oracles), product
tamper rejection at load, exact restore green, and the CLI support-domain
rejections inherited from the 040 gates (stateful/Life, child dual-view,
unknown marker prop, dynamic marker expression, duplicate row name).

Real-OS posted-input probe phases (focus acquisition, physical key/wheel/
button streams, text-focus isolation, cross-button capture) stay under the
paused-input policy as named pending (plan D-02, inherited from the 040
delivery's 15-row OS tier): they are never counted as passed, never deleted,
and can only be closed by the documented manual per-stage evidence route.
