# Neon Tunnel Runner (AGE Wave 1 Track B Flagship Game Showcase)

Pure Auto/AGE deep-space 3D curved tunnel runner with calm starlight visuals, procedural rocky meteorite obstacles, and continuous hold-to-steer spacecraft physics (no external `.glb` models or hand-authored art packs).

## Wave 1 Capabilities Demonstrated

- **W1-1 (`age3d.procedural-instancing.v1`)**:
  - `std.age_math3d` (`Mat4`, `Vec3`, `Quat`) winding 3D S-curve tunnel math & multi-axis meteorite tumbling in `src/tunnel_math.at`.
  - 24 curving torus tunnel rings, 16 curving guide rails, 8 faceted rocky `sphere` boulders, 4 jagged 6-sided `cylinder` meteorite shards, and procedural craft (`cone` hull + `box` wings + `sphere` shield).
- **W1-2 (`age3d.lighting-env.v1`)**:
  - Smooth horizontal camera tracking, calm starlight blue & warm copper ambient `pointLight`s, reactive `hit_flare` point light, `hemisphereLight`, `directionalLight`, and linear deep-space `fog3d`.
- **W1-3 (`age3d.materials-postfx.v1`)**:
  - CC0 offline procedural PBR textures (`hull_*.png` + `asteroid_*.png`), additive transparent energy shield, and soft ACES HDR Bloom (`postfx3d`).
- **Playable State Machine & AV / AC / A2R Parity (`PLAN-170` / `PLAN-171` / `PLAN-173`)**:
  - Continuous steering & physics messages (`SteerLeft`, `SteerRight`, `SteerRelease`, `PhysicsStep`) alongside `Left`, `Right`, `Shield`, `Hit`, `Recover`, `Restart`.
  - Identical output across AV, AC (`--ac-modules` / `--ac-load`), and A2R (`--a2r-modules` / `--a2r-load`).

## Playing in Desktop Game Window

Launch the playable real-time GPU window **directly via `.exe`** (reads [game.json](game.json) automatically with zero CLI arguments):

```powershell
D:\autostack\age-examples\showcases\ai-3d-games\neon_tunnel_runner\neon-tunnel-runner.exe
```

Or via `play.ps1` (supports `-Backend av|ac|a2r -Size 1280x720`):

```powershell
powershell -ExecutionPolicy Bypass -File D:\autostack\age-examples\showcases\ai-3d-games\neon_tunnel_runner\play.ps1
```

**Keyboard Controls**:
- `Left` / `A`, `Right` / `D` (Hold): Smooth continuous linear steering with banking
- `Space` / `W` / `Shift`: Activate / toggle energy shield (deflects asteroid hits for `+150` score)
- `P`: Pause / Resume
- `R` / `Enter` (on Game Over): Restart run
- `Esc`: Quit

## Running Headless Parity Captures Manually

```powershell
$player = "D:\autostack\auto-ui\crates\autographics-auto-driver\target\release\age-scene-player.exe"
$src = "D:\autostack\age-examples\showcases\ai-3d-games\neon_tunnel_runner\src"

# AV
& $player $src out_av.png --postfx --send Left --send Shield --tick 0.45

# AC (prepare & load)
& $player $src out_ac.png --postfx --ac-modules out_ac_mod --send Left --send Shield --tick 0.45
& $player $src out_ac_reload.png --postfx --ac-load out_ac_mod --send Left --send Shield --tick 0.45

# A2R (prepare & load)
& $player $src out_a2r.png --postfx --a2r-modules out_a2r_mod --send Left --send Shield --tick 0.45
& $player $src out_a2r_reload.png --postfx --a2r-load out_a2r_mod --send Left --send Shield --tick 0.45
```
