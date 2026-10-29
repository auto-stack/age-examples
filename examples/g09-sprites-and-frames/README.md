# G09 · Sprites and frame animation

This gallery item contains two Windows-native Auto/scene projects, both using
the `sprites2d` public behavior API. From the repository root, first validate
the examples, then launch either entry with the runner pinned in
`engine-locks/auto-ui-004.json`:

```powershell
python tools/gallery.py validate --all
python tools/gallery.py launch g09/atlas --engine <path-to-autographics-authoring.exe>
python tools/gallery.py launch g09/character --engine <path-to-autographics-authoring.exe>
```

These commands open the editable scene and run its `main.at` Auto program.
To compare the alternate frame cadence, invoke the runner's public CLI with
the same scene and `main-alt.at` as its behavior script, paired with
`--behavior-api sprites2d`, for example:

```powershell
<path-to-autographics-authoring.exe> --open examples/g09-sprites-and-frames/atlas/scene.agscene --behavior examples/g09-sprites-and-frames/atlas/main-alt.at --behavior-api sprites2d
```

- **Atlas sampling** demonstrates a three-cell red/blue sprite atlas, fixed-tick frame selection, horizontal flip and transparent pixels.
- **Character motion** uses a five-pose sheet for idle, two run beats, jump and fall. The Auto program selects each pose from action input and the real grounded result of character motion.

Both projects are independent scene/5 files with their own PNG bytes and
root-level CC0 notices. Their small source recipes are in `source/`; they use
only Python's standard library and generate RGBA8 PNGs deterministically.
`asset-manifest.json` sits beside each scene and records the image identity and
frame rectangles. The manifests stay outside the engine-managed `assets/`
folder, which the editor writes when saving a project.

The atlas uses three 32×32 cells with asymmetric red and blue halves, distinct
markers, transparent margins, and a half-alpha highlight. Fixed Auto ticks
select the cell; the left/right input flips its UVs. The character has five
poses: idle, two run beats, jump, and fall. Auto selects them from action input,
vertical motion, and the real grounded result. The alternate script changes
only run cadence for the character and frame cadence for the atlas.

The original PNGs are CC0-1.0; the full notices and deterministic recipes ship
with the examples. This is a compact animation and movement demonstration,
not a complete platform game. Verified platform: Windows x64.
