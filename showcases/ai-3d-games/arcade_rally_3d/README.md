# Prism Coast Rally — World Tour

Race 9 procedural supercars across 7 banked world biome circuits against up to 9 personality-driven AI rivals on randomized staggered grids (`Prism Coast` 6 cars, `Azure Canyon` 6 cars, `Skyway Coaster` 4 cars, `Dune Sea` Desert 8 cars, `Neon Metropolis` Neon City 10 cars, `Verdant Plains` Plains 7 cars, `Sky Isles` Aerial 5 cars).

Double-click `arcade-rally-3d.exe` in this folder (or launch via `age-3d-window`) to enter the **3D Spotlight Garage Showroom** and browse 9 tribute supercars (`Coral Arrow GT`, `LaFerrari Tribute`, `Aventador SVJ Tribute`, `Veyron Tribute`, `U9 Xtreme Tribute`, `SU7 Ultra Tribute`, `918 Tribute`, `P1 Tribute`, `Jesko Tribute`) with per-car handling/audio specs and track records before choosing a circuit and AI difficulty.

- **Showroom & Track Select**:
  - `A / D` or `Left / Right`: Browse supercars on the rotating turntable (drag mouse to orbit).
  - `Enter`: Open Track & Difficulty Select (`W / S` choose circuit & view personal `BEST` record, `A / D` difficulty `Easy / Normal / Hard`, `T` steering sensitivity, `Enter` launch race, `Esc` back/quit).
- **World Tour Racing Features & Controls**:
  - `W / S` or `Up / Down`: Throttle / Brake / Reverse (hold throttle near the final start lights for **Perfect Launch** boost).
  - `A / D` or `Left / Right`: Progressive speed-attenuated steering.
  - `Space`: Handbrake / Drift charge (**Mini-Turbo** & **Super-Turbo** boost releases + Skill Chain points).
  - `E`: Fire Nitro boost (recharged by drift combos, boost pads, and **Slipstream Drafting** closely behind rivals).
  - `C`: Cycle 4 camera views (**Chase**, **Far Chase**, **Hood**, **Cinematic** TV trackside angles).
  - `T`: Cycle steering sensitivity (`Low` / `Medium` / `High`).
  - `1..7`: Jump directly between the 7 world circuits; `R` restart race; `P` pause; `Esc` return to Garage.
  - **Live Race Systems**: F1 5-pod start lights gantry, 4Hz live standings & gap tower (`P# CODE +gap`), `WRONG WAY` warning, slipstream drafting (`+NITRO`), Skill Chain combo system (`DRIFT`, `SLIPSTREAM`, `NEAR MISS`, `OVERTAKE`, `AIRTIME`), collision spark bursts, and local personal-best persistence in `.save/records.json`.
- **CLI options**: `--garage`, `--stage 1..7|<id>`, `--car <id>`, `--difficulty easy|normal|hard`, `--camera chase|far|hood|cinematic`, `--seed N`, `--grid-slot N`, `--steer-sens low|medium|high`.

All procedural car/wheel bodies, banked circuits, biome scenery, textures, sprites, and phase-aligned audio loops carry CC0-1.0 provenance in [showcase.json](showcase.json) and [assets/LICENSE.md](assets/LICENSE.md).
