# G04 — editor navigation, grid, picking, save/reopen (tutorial)

- Purpose: teach the editing workflow: navigate, grid toggle, select, translate,
  save and reopen — in both 2D and 3D viewports.
- Capability: C04 (editor navigation/picking — capability class E: an editing
  tool tutorial, NOT a public Auto pointer/gameplay API).
- Subentries: `g04/2d`, `g04/3d`. Scenes intentionally follow the calibrated
  default layout (object 1 red circle at (-55,0); 3D player/mob row) plus
  tutorial helper objects, so the engine's real-OS viewport probes can drive
  the tutorial scenes directly; see gallery-contract for the rationale.
- Operate: launch opens the editor; follow the tutorial steps in this README:
  1. Pan with middle-mouse drag; zoom with the wheel; Home resets.
  2. Toggle the grid from the panel; note grid pixels appear.
  3. Click an object in the list or viewport to select (yellow bounds).
  4. Drag the selected 2D object (3D: X/Y/Z world handles).
  5. Save (panel button), close, reopen — content identical.
- Acceptance oracle: engine viewport probes (real posted OS input: 20-phase 2D,
  17-phase 3D) run against these project files with runner-bound reports;
  hierarchy probe's save phase plus `--inspect` reopen equality proves
  persistence; partial frame runs must fail.
- Supports: navigation, grid, selection, translation with the documented
  picking model (union-of-mesh OBB, not triangle-accurate), save/reopen.
  Rejects/does not claim: rotation/scale gizmos, multi-select, precise pixel
  picking, game pointer scripting.
- Modify & restore: acceptance never saves to the project scene (probe saves
  go to their own temp paths); restore by deleting acceptance outputs.
