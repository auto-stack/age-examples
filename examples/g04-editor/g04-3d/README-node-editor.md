# g04/3d — Node author source (editor-projects)

The live author source for this project is `src/main.at`: an ordinary Auto
Node/use pure declaration (no `model` state, no `on` handlers — the
editor-projects entry accepts pure declarative projects only, so
`behavior` stays `null` and there is no user VM, no fake character, no empty
Tick). The shipped product is `generated/editor-projects/` (scene.agscene
schema `autographics.scene/6`, identity.json, closure/main.at), lowered by
the pinned `node2d-lower` build recorded in `engine-locks/auto-ui-040.json`:

```
node2d-lower --profile editor-projects --entry g04-3d/src/main.at \
             --out g04-3d/generated/editor-projects
```

Regeneration is byte-deterministic; the committed product is byte-identical
to the PLAN-040 frozen fixture product (identity.json differs only in the
out-dir-derived provenance strings). Never hand-edit `generated/` — a source
change invalidates Ready until regeneration reproduces the chain.

## Frozen identity mapping (original schema/4 objects -> generated rows)

The original JSON scene `scene.agscene` (kept byte-preserved as history) held
five objects; the generated row order is 3D rows first (player/mob/cylinder
in declaration order), then the root `view-2d` markers. Mapping (original id
-> generated row id / author symbol):

| original | object | generated row | symbol |
|---|---|---|---|
| 1 | circle (-55,0) 50x50 red | 4 | `obj1_circle` |
| 2 | quad (55,0) 50x50 red | 5 | `obj2_quad` |
| 3 | player (-1.5,0,0) | 1 | `obj3_player` |
| 4 | mob (1.5,0,0) | 2 | `obj4_mob` |
| 5 | helper cylinder (30,0,0) scale (1,2,1) | 3 | `helper_cylinder` |

Every original field value (kind/translation/scale/yaw/pitch/rgba/visible)
is byte-preserved; `parent`/`resource` stay null. The project intentionally
keeps both dimensions (two screen-space 2D objects plus the 3D row) — the
dual dimension is the tutorial content, never pruned by entry name. The
player/mob are ordinary visual objects: no character service, no runtime
camera is implied.

## Baseline vs editable copy

The committed `generated/editor-projects/` product is the read-only
regeneration baseline. The editor opens it as the tutorial starting point;
your edits become an accepted state only through an explicit SaveAs to your
own project copy first. Saving a user copy never writes back to the author
source or the generated baseline; regenerating the baseline is a separate,
explicit action and never silently overwrites a user copy.

## Tutorial steps this project carries (3D)

1. Launch (gallery public entry) opens the editor with this project.
2. Pan/zoom; toggle the grid; note the aux grid lines.
3. Select an object (list or viewport; union-of-mesh OBB picking); drag with
   the X/Y/Z world handles; snap per the 3px threshold.
4. SaveAs your own copy; edit; save; close; reopen — your edits persist at
   their edited positions.
5. Play (explicit Run) then Stop restores the editing camera and accepted
   content; undo/redo and cancel stay consistent; a faulted save protects
   the last-good content and the same copy reopens green after a fix.

The 34-phase viewport probe stage set (grid-composite, grid-occlusion,
auto-drag, save-reopen, focus-cancel, play-restore, cross-button-capture),
the project editing oracles and their evidence tiers are recorded in
`checks/node_editor_tutorials/README.md` and
`previews/g04-editor/acceptance-node-editor-tutorials-3d.json`.
