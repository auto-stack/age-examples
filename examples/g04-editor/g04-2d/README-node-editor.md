# g04/2d — Node author source (editor-projects)

The live author source for this project is `src/main.at`: an ordinary Auto
Node/use pure declaration (no `model` state, no `on` handlers — the
editor-projects entry accepts pure declarative projects only, so
`behavior` stays `null` and there is no user VM, no fake character, no empty
Tick). The shipped product is `generated/editor-projects/` (scene.agscene
schema `autographics.scene/6`, identity.json, closure/main.at), lowered by
the pinned `node2d-lower` build recorded in `engine-locks/auto-ui-040.json`:

```
node2d-lower --profile editor-projects --entry g04-2d/src/main.at \
             --out g04-2d/generated/editor-projects
```

Regeneration is byte-deterministic; the committed product is byte-identical
to the PLAN-040 frozen fixture product (identity.json differs only in the
out-dir-derived provenance strings). Never hand-edit `generated/` — a source
change invalidates Ready until regeneration reproduces the chain.

## Frozen identity mapping (original schema/4 objects -> generated rows)

The original JSON scene `scene.agscene` (kept byte-preserved as history) held
six objects; the generated row order is 3D rows first, then the root
`view-2d` markers in declaration order (= the original 2D-kind relative
order, so alpha draw order is preserved). Mapping (original id -> generated
row id / author symbol):

| original | object | generated row | symbol |
|---|---|---|---|
| 1 | circle (-55,0) 50x50 red | 3 | `obj1_circle` |
| 2 | quad (55,0) 50x50 red | 4 | `obj2_quad` |
| 3 | player (-1.5,0,0) | 1 | `obj3_player` |
| 4 | mob (1.5,0,0) | 2 | `obj4_mob` |
| 5 | helper quad (400,-300) 30x30 blue | 5 | `helper_quad` |
| 6 | helper circle (-400,300) 20x20 green | 6 | `helper_circle` |

Every original field value (kind/translation/scale/yaw/pitch/rgba/visible)
is byte-preserved; `parent`/`resource` stay null (the marker vocabulary has
no parent/yaw — the originals all carry yaw 0 / parent null).

## Baseline vs editable copy

The committed `generated/editor-projects/` product is the read-only
regeneration baseline. The editor opens it as the tutorial starting point;
your edits become an accepted state only through an explicit SaveAs to your
own project copy first (or the editor's explicit copy workflow). Saving a
user copy never writes back to the author source or the generated baseline;
regenerating the baseline is a separate, explicit action and never silently
overwrites a user copy.

## Tutorial steps this project carries (2D)

1. Launch (gallery public entry) opens the editor with this project.
2. Pan (middle-drag), zoom (wheel), Home resets; toggle the grid.
3. Select an object (list or viewport; yellow bounds); drag it.
4. SaveAs your own copy; edit; save; close; reopen — your edits persist.
5. Undo/redo and cancel behave consistently; a faulted save protects the
   last-good content; after a fix, reopen the same copy and verify.

The 20-phase viewport probe stage set, the project editing oracles and their
evidence tiers are recorded in `checks/node_editor_tutorials/README.md` and
`previews/g04-editor/acceptance-node-editor-tutorials-2d.json`.
