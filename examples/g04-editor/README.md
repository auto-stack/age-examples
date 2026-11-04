# G04 — editor navigation, grid, picking, save/reopen (tutorial)

- Purpose: teach the editing workflow: navigate, grid toggle, select, translate,
  save and reopen — in both 2D and 3D viewports.
- Capability: C04 (editor navigation/picking — capability class E: an editing
  tool tutorial, NOT a public Auto pointer/gameplay API).
- Subentries: `g04/2d`, `g04/3d`. The live author source of each project is an
  ordinary Auto Node pure declaration (`<project>/src/main.at`, behavior:null —
  no user VM, no fake character); the shipped scene is the generated
  `<project>/generated/editor-projects/scene.agscene` (editor-projects entry,
  lock `engine-locks/auto-ui-040.json`). Both projects intentionally keep the
  calibrated default layout (object 1 red circle at (-55,0); 3D player/mob row)
  plus tutorial helper objects, and both carry both dimensions regardless of
  the entry name; the original schema/4 JSON scenes stay byte-preserved as
  history, with the frozen per-object ID mapping in each project's
  README-node-editor.md.
- Operate: launch opens the editor; follow the tutorial steps in this README:
  1. Pan with middle-mouse drag; zoom with the wheel; Home resets.
  2. Toggle the grid from the panel; note grid pixels appear.
  3. Click an object in the list or viewport to select (yellow bounds).
  4. Drag the selected 2D object (3D: X/Y/Z world handles).
  5. SaveAs your own copy, edit, save, close, reopen — your edits persist;
     the committed author source and generated baseline stay untouched.
- Acceptance oracle: the 34-phase 3D viewport probe set (grid-composite,
  grid-occlusion, auto-drag, save-reopen, focus-cancel, play-restore,
  cross-button-capture) and the 20-phase 2D probe set are the historical
  engine-stage denominators (an earlier README said "17-phase 3D" — the
  shipped probe count is 34; the old receipts are kept byte-preserved).
  Real-OS posted-input probe phases stay under the paused-input policy as
  named pending (plan D-02); the non-OS tiers (editor messages, actual Auto
  interaction, offscreen GPU compositing) close on the delivered
  editor-projects chain: the driver project oracle battery runs the full
  20/34 stage tier table on these exact product bytes, the gallery runner
  normal-launch smokes and partial-frame rejections run on the generated
  projects, and per-project persistence (save/close/reopen, SaveAs copy,
  fault protection) is proven per subentry receipt. Partial frame runs must
  fail.
- Supports: navigation, grid, selection, translation with the documented
  picking model (union-of-mesh OBB, not triangle-accurate), save/reopen,
  SaveAs independent copies. Rejects/does not claim: rotation/scale gizmos,
  multi-select, precise pixel picking, game pointer scripting, reverse
  source write-back.
- Modify & restore: acceptance never saves to the project scene or the
  author source (probe/battery saves go to their own temp paths or explicit
  copy roots); restore by deleting acceptance outputs.
