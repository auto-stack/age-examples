# Prism Coast Rally

Drive the Coral Arrow GT across 3 banked coastal & skyway circuits against 9 named AI rival drivers on staggered randomized grids (`Prism Coast` 6 cars, `Azure Canyon` 6 cars, `Skyway Coaster` 4 cars). Follow the lit boost stripes, cliff checkpoint, and harbor checkpoint across 3 laps before crossing the checkered start/finish gantry.

Double-click `arcade-rally-3d.exe` in this folder (or launch via `age-3d-window`). The host reads [game.json](game.json) and runs the multi-stage World Tour offline with Rapier vehicle physics and kinematic AI traffic.

- **Controls**: `W/A/S/D` or Arrow keys to drive, `Space` to handbrake/drift into corners, `Shift` to fire nitro boost, `T` to cycle steering sensitivity (`Low`/`Medium`/`High`), `1/2/3` to switch stages, `R` to restart with fresh randomized grid, drag/scroll to orbit/zoom the chase camera.
- **CLI options**: `--stage 1|2|3`, `--difficulty easy|normal|hard`, `--seed N`, `--grid-slot N`, `--steer-sens low|medium|high`.

The original procedural GT supercars, wheel hubs, banked circuit meshes, textures, sprites, and phase-aligned audio loops carry CC0-1.0 provenance in [showcase.json](showcase.json).
