# node_editor_tutorials — native real-OS stage recipe (PLAN-027)

Closes the DEBT-002 OS tier: the original 20 (2D) / 34 (3D) editor probe
stages executed with **real OS input** (OS input stack → real winit events →
Host → Auto → composite/state), one independent expected and one recorded
actual per stage. The posted-tier probe (`PostMessageW`, see auto-ui
`authoring_probe/viewport{2d,3d}.rs`) is the *expected source only* — it never
substitutes for a native run and its runs stay D-02 named pending.

## 0. Scope and binding rules

- Projects: the delivered g04/2d and g04/3d editor products opened from a
  byte-preserved session copy (SaveAs target is a further session-owned copy;
  the committed product baseline hash never changes).
- Session identity: every run binds `run_id`, candidate C (engine commit,
  runner sha256, auto-lang, SDK snapshot, platform), project identity
  (open path + sha256), window instance (real scale factor + logical/physical
  size) — taken from UI071's `--evidence-record` state-record
  (`autographics.m1-native-evidence/1`) plus the session manifest.
- Input channel: real OS input only (authorized automation window or human
  operator). Posted/synthetic window messages, `--probe`/`--viewport*-check`
  runs, default-document samples and event counting never produce a native
  stage PASS. `auto_pass` is always false in recorded evidence; a stage PASS
  is the checker's verdict on recorded actual-vs-expected, never a field.
- Per stage the bundle must contain, correlated by `run_id` + `stage`:
  1. the real input trace entries (what was sent, screen coords/keys,
     timestamps, channel `native-os`);
  2. a full-window screenshot before and after the stage (real composite);
  3. the recorded actual values (panel readouts / measured pixel geometry /
     artifact hashes) with observer + notes;
  4. the independent expected from the frozen matrix below.
- Failure criteria: any missing stage, missing/ambiguous actual, expected
  mismatch beyond tolerance, posted-channel substitution, screenshot missing
  or not matching the recorded state, save artifact hash mismatch, swallowed
  error/timeout ⇒ the stage fails and the checker refuses the bundle.

## 1. Candidate C and environment (frozen at session registration)

| item | value |
|---|---|
| engine / driver tree | auto-ui commit frozen in the session manifest (includes UI071 `m1_evidence`) |
| runner | `autographics-authoring` built from that tree; sha256 recorded in manifest + evidence-record |
| platform | Windows x64, real local desktop session, single real DPI scale (recorded, no second tier claimed) |
| window | 1200×800 logical at the recorded scale factor; viewport 2D = logical [0..800]×[0..400], 3D = [0..800]×[400..800], right panel x≥810 |
| authorization | targeted automation window per PLAN-027 §4 user grant (2026-11-08): scoped to the G04 editor session windows only, no global focus stealing outside the run |

## 2. g04/2d — original 20 stages (p0..p19) + save family extensions

Product initial state: `scene.agscene` (schema/6) sha256 `145619962d43c9f4…`;
rows: 1 player (-1.5,0,0) · 2 mob (1.5,0,0) · 3 circle (-55,0,0) ·
4 quad (55,0,0) · 5 helper_quad (400,-300) · 6 helper_circle (-400,300).
View opens at center (0,0), zoom 1.000, grid off. Pick target for the
probe's object-1 semantics is **row 3 (circle at (-55,0))** — the generated
product remapped the original id 1 to row 3; every expected below keeps the
original probe's world-space numerics.

| st | real input operation | independent expected (source: original 2d probe) | actual recorded via |
|---|---|---|---|
| p0 | bring window to real foreground; click panel `Grid` button | window focused; grid toggled on | trace + screenshots; button label `Grid on` |
| p1 | — | grid on: composite shows lines (line pixel ≠ off pixel ≠ gap pixel, probe px [19,30]/[25,35] scaled); status `grid` spacing/lines | screenshot pixel probe + status line |
| p1b | move to 2D (300,190); RMB down | pan gesture starts | trace |
| p2 | drag to (340,210) with RMB held | view pans | screenshots |
| p3 | RMB up at (340,210) | gesture ends | trace |
| p4 | — | center = (-40,20): circle blob centroid moved (+40,+20) px from p0 baseline; document unchanged (content identical pixels) | measured blob delta + screenshot |
| p4b | move to (300,150); real wheel +120 (away) | zoom in one step | trace (wheel) |
| p5 | — | zoom = 1.100 (panel readout); wheel anchor world (-140,60) stays at screen (300,150) | panel text + anchor pixel check |
| p5b | LMB down at circle's current screen pos = (383.5,212) | pick begins | trace |
| p6 | — | circle selected (row 3): yellow bounds / properties show circle | screenshot |
| p6b | drag to start+(22,-11) with LMB held | world drag in progress | screenshots |
| p7 | LMB up | gesture ends | trace |
| p8 | — | circle translation = (-35,10) (world (-55,0) + drag (22,-11)px/zoom 1.1 = (+20,+10)); history 1; composite shows moved circle (red-dominant pixel at new screen pos) | blob measurement; then click panel `Undo` |
| p9 | — | document restored: circle back at (-55,0) (blob at baseline pos) | screenshot; then click panel `Reset 2D` |
| p10 | — | center (0,0), zoom 1.000, grid off (panel + blob back at (345,190)) | panel text + screenshot; then click 2D viewport at (345,190) |
| p11 | real key `F` (down/char/up) | focus shortcut fires | trace |
| p12 | — | center (-55,0), zoom 6.080 (panel readout; circle fills view center) | panel text + screenshot; then RMB down at (300,190) |
| p13 | drag to (340,210) | pan in progress | screenshots |
| p14 | real key `Esc` | pan cancel | trace |
| p15 | — | center restored to (-55,0) (canvas pixels = pre-pan baseline) | screenshot diff; then click scene-path text field |
| p16 | real keys `Home`, `F` while text field focused | shortcuts isolated by text focus | trace |
| p17 | — | center/zoom unchanged ((-55,0)/6.080); typed chars went to the field, viewport untouched | panel text + screenshot; then click viewport (400,190) |
| p18 | real key `Home` | reset shortcut fires | trace |
| p19 | — | center (0,0), zoom 1.000; document net-unchanged: exit `evidence-record.document_sha256` == product scene sha256 | panel + evidence-record binding |

Save family extensions (same session, real input, session-owned copies):

| st | operation | expected / actual |
|---|---|---|
| e1 | drag circle to (-35,10) again (p5b..p7 shortened); type session copy path into scene-path field; click `Save` | saved file exists; parsed translation of row 3 == (-35,10) (numeric actual from artifact) |
| e2 | `SaveAs` second path via field + Save | second file exists, same document content hash family; original product file bytes unchanged |
| e3 | close window (real close); relaunch `--open` copy1 | reopened: blob at (-35,10) screen pos; exit evidence-record document sha == copy1 sha |
| e4 | move/rename copy1 on disk (session copy only); open from new path | reopens identically (blob position); baseline product untouched (hash re-verified) |

## 3. g04/3d — original 34 stages (p0..p33) + snap-drag save extension

Product initial state: `scene.agscene` (schema/6) sha256
`7293568829fe7f26a3d5f1c23a88c71388c8e6c74abc8fb327563865f7e57585`; rows:
1 player (-1.5,0,0) · 2 mob (1.5,0,0) · 3 circle
(-55,0,0) · 4 quad (55,0,0) · 5 helper_cylinder (30,0,0). The probe's
object-3 semantics map to **row 1 (player)**. 3D viewport = logical
[0..800]×[400..800]. RMB = pan, MMB = orbit, wheel = dolly, LMB = pick/axis
drag.

| st | real input operation | independent expected (source: original 3d probe) | actual recorded via |
|---|---|---|---|
| p0 | real foreground; sample grid-baseline screenshots (grid off); click panel `3D grid` | grid toggles on | trace + screenshots + button label |
| p1 | — | grid-composite: sampled line positions change vs off baseline (≥6 visible samples, from projection contract); grid-occlusion: on a grid line crossing the player silhouette, inside-silhouette samples show model color, outside show grid color (real composite depth) | screenshot pixel samples (positions from projection of the product's own grid) |
| p1b | move to 3D (400,600); RMB down | pan starts | trace |
| p2 | drag to (440,620) | pans | screenshots |
| p3 | RMB up | ends | trace |
| p4 | — | target moved by (-right·40 + up·20)·(visible_height/400) ≡ world content shifted (+40,-20) px on screen; document unchanged | blob/grid pixel delta |
| p4b | real key `P` | projection toggles to Perspective (status line `Perspective`) | panel text |
| p5 | MMB down at (400,600) | orbit capture starts | trace |
| p6 | drag to (430,610) | orbits | screenshots |
| p7 | MMB up | ends | trace |
| p8 | — | yaw changed by -30/800·2π (content rotated accordingly); then real wheel +120 at (400,600) | pixel rotation check + trace |
| p9 | — | distance /= 1.1 (content scales up about viewport center); then LMB click on player's projected screen pos | screenshot scale check; click |
| p10 | — | player selected (row 1); ensure snap on via panel button if off; X axis handle visible; LMB down at handle start (a + x̂·40 px) | selection screenshot; trace |
| p11 | — | axis capture active (handle drag); move to start + x̂·(40+n) px, n∈[15..100) first with world delta >0.5 | screenshots |
| p12 | LMB up at end | gesture ends | trace |
| p13 | — | player translation x == snapped(original x + delta) (snap contract); history 1; model visibly moved then panel `Undo` clicked | blob delta vs snap contract |
| p14 | — | undo restored (player pixels back at baseline); type session save path into path field; click `Save` | screenshot + file exists |
| p15 | — | saved file parses; document hash == product baseline sha (post-undo state); click `Open` | file hash + parse |
| p16 | — | reopened document == baseline; 3D view reset (status `grid off`, default view); click player's projected pos | screenshot + panel |
| p17 | — | player selected again; real key `F` | selection + trace |
| p18 | — | focus moved target to selection (content jumps / rotation visible); RMB down (400,600) | screenshots |
| p19 | drag to (450,620) | pans | screenshots |
| p20 | — | target moved (content shifted vs p18 baseline); real key `Esc` | pixel delta + trace |
| p21 | — | camera restored (canvas pixels == p18 baseline); RMB up; click panel `Run` | screenshot diff; click |
| p22 | — | play started: play HUD/scene replaces editor view; project sample camera view shown; click panel `Stop` | screenshots + panel label |
| p23 | — | editor camera restored (canvas == pre-Run baseline); click 3D viewport (30,700); real key `Home` | screenshot diff + trace |
| p24 | — | view reset to default (grid off baseline pixels); MMB down (400,600) | screenshot + trace |
| p25 | drag to (440,600) | orbits (middle capture) | screenshots |
| p26 | — | snapshot; RMB down + RMB up at (440,600) **while middle held** (cross press/release #1) | trace |
| p27 | move to (480,600) | middle gesture continues | screenshots |
| p28 | — | yaw changed >0.1 rad vs p26 baseline (right press/release did not hijack middle capture); MMB up; move (400,600); RMB down | pixel rotation + trace |
| p29 | drag to (440,600) | pans (right capture) | screenshots |
| p30 | — | snapshot; MMB down + MMB up at (440,600) **while right held** (cross press/release #2) | trace |
| p31 | move to (480,600) | right gesture continues | screenshots |
| p32 | — | target moved >0.1 vs p30 baseline (middle press/release did not hijack right capture); RMB up; real key `Home` | pixel delta + trace |
| p33 | — | view reset to default (baseline pixels); exit evidence-record document sha == product baseline sha | screenshot + evidence-record |
| e1 | real X axis drag + type SaveAs path + `Save` | saved artifact records exact snapped translation (numeric actual for the snap-drag family) | file parse + hash |

## 4. Session close-out

Each session writes into the plan's evidence scope (never the repo):
`manifest.json` (candidate C, project identity, window, authorization note),
`trace.jsonl` (real input actions), `shots/<stage>-{before,after}.png`,
`observations.json` (per-stage actual + observer + notes), the UI071
`evidence-record.json` and runner `--report` written at window close, and the
save artifacts. `tools/verify_age_m1_editor_native.py --bundle <dir>` is the
only acceptance path; synthetic `--controls` samples never count as stage
PASS.

## 5. Channel findings and execution status (r2, 2026-11-08)

Findings from the first authorized real-input session (evidence: plan-027
session bundle, posted-probe-control 20/20 PASS on the same candidate):

| id | finding | evidence anchor | owner |
|---|---|---|---|
| F-01 | The original probe's PostMessageW constants are shifted by two: it sends 0x204/0x205 as "MMB" (actually WM_RBUTTONDOWN/UP) and 0x207/0x208 as "RMB" (actually WM_MBUTTONUP/DBLCLK). Posted "RMB pan of the 2D view" is really middle-button input routed to the 2D navigation path. Posted-tier button semantics carry this shift. | auto-ui `authoring_probe/mod.rs` `post()` usage vs win32 WM constants; posted control run 20/20 | auto-ui (assessment; archived deliveries not reopened) |
| F-02 | The iced panel scrollable does not respond to REAL wheel input on this candidate: 6-point, both-delta pixel-diff negatives over the panel while the posted wheel scrolls it (the posted probe reaches the below-fold grid button). Viewport wheel zoom works. Grid/snap/focus/reset buttons sit below the fold and are unreachable by real input until fixed. | session bundle diff shots; `posted-probe-control.json` | auto-ui (engine input routing) |
| F-03 | Real-input routing facts (code + live test): middle button = 2D navigation (`navigation_down`, surface==two), right button = 3D navigation/orbit (`navigation3d_down`, surface==three). The native matrix uses the real routing. | `authoring/host/navigation{,3d}.rs`; live MMB pan | recorded |
| F-04 | Environment: ToDesk's input hooks silently swallow third-party SendInput/mouse_event injection (SetCursorPos/PrintWindow unaffected). Real-input execution requires an interactive desktop without input-hook hosts. | plan-027 §10 D05 diagnosis chain | environment/user |

**Status**: the 20/34 real-input execution and the real-evidence negative
controls are the remaining DEBT-002 closure condition (r2 user ruling):
run `native-input/run_matrix_2d.py --bundle <dir>` (2D; 3D runner follows the
same pattern) in a local desktop session, then
`tools/verify_age_m1_editor_native.py --bundle <dir>`. Everything else in
this recipe is frozen and toolled.

**r3 (2026-11-10) execution findings — 2D matrix 18/18 green** (evidence:
plan-026 G04 native session r3, worktree 0bbde63):

| id | finding | anchor |
|---|---|---|
| F-05 | The session_broker's explorer console flash sends the editor `Focused(false)`, clearing the app's internal keyboard_target (`window_focus_lost`→`cancel_all`); SetForegroundWindow restores OS foreground only. Target-gated commands (Home/F, `keyboard_target==two`) therefore never fire through the broker. **Direct input_driver invocation in the interactive desktop session (no console) preserves the target** — Home/F then fire (F: 9834→366519 px focus; Home: pristine reset). Esc is ungated (`viewport.rs` key() cancels unconditionally) which is why the dragkey Esc always worked. | input_driver direct vs broker; authoring Focused(false) path; live A/B |
| F-06 | Scan-code key injection (with KEYEVENTF_SCANCODE/EXTENDEDKEY) does not reach winit on this candidate; wVk injection does (Home 0x24/F 0x46/Esc 0x1B proven). | key/hotkey/dragkey VK switch; live F/Home |
| F-07 | Window scale is not stable across launches (2.0 vs 2.25) and the window may drift mid-run; the runner must read GetClientRect/1200 scale and re-measure per stage. Blob crop coords == client physical coords; correct click = `CX+crop_x` (+209/+254 was a double-counted frame offset). | SCALE-adaptive matrix + per-stage refresh() |
| F-08 | The iced field ignores Ctrl+A/Home/End/Backspace on this candidate; a click's caret lands at the click position in the scrolled content (unpredictable). Deterministic field fill = click field left edge + iterative Delete-forward shrink (4×), then unicode type (which replaces nothing but inserts at the caret — so the field must be emptied first). "Save" writes storage.path (the opened file); session copies must use "Save as". | live e1/e2 iterations |

**r4 (2026-11-10) — acceptance assembly complete**: `run_matrix_2d.py` (18/18)
and `run_matrix_3d.py` (7/7) both green, and
`tools/verify_age_m1_editor_native.py --bundle <g04-native-session-v3>` **PASS
(350 checks)** with `--controls` PASS (23 rows). Assembly notes: the checker's
REQUIRED stages are flat p0..p19 / p0..p33 (p1b/p10b/p4b carry no
observation rows); every stage row needs expected/actual/observer/channel and
real screenshot entries; numeric actuals live at the top level of `actual`
(zoom2d / circle.dx,dy / circle_translation / row3.translation as a pair);
`trace.jsonl` lives under `bundle/<sub>/`; the session authors `manifest.json`
(run_id, candidate engine/runner/lang/sdk, window scale_factor, authorization,
project scene/exits hashes) and adapts the app's evidence-record window
`scale`→`scale_factor` (same real value). The 3D panel's viewport section
sits at the bottom of the long scrollable (21 notches vs 11 for 2D;
vision-calibrated 3D grid row at logical (839,660)).

