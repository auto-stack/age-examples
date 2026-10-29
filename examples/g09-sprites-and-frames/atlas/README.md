# G09 Atlas sampling

Open `scene.agscene` and run `main.at` with the `sprites2d` behavior API. The
repository launcher runs the default program with
`python tools/gallery.py launch g09/atlas --engine <pinned-runner>`. To compare
the alternate cadence directly, pass this scene and `main-alt.at` to the
runner's public `--open`, `--behavior`, and `--behavior-api sprites2d` options.
Left/right action flips the bound sprite; fixed ticks select the three frames.
The alternate cadence reaches a different atlas cell at the same tick.

The source sheet is a small original 96×32 RGBA8 image with three 32×32 cells. Red and blue halves are intentionally asymmetric; each cell has a distinct beacon marker, a transparent margin and a half-alpha highlight band. `asset-manifest.json` records the image identity and the cell rectangles. It stays beside the scene so the editor can save the engine-managed `assets/` folder. The image and repository-level CC0 notice travel together.
