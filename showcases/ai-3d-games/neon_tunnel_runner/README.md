# Neon Tunnel Runner (AGE Wave 1 Track B Flagship Game Showcase)

Pure Auto/AGE synthwave 3D endless tunnel runner replicating the community AI-generated Three.js 3D tunnel runner archetype without external `.glb` models or hand-authored art packs.

## Wave 1 Capabilities Demonstrated

- **W1-1 (`age3d.procedural-instancing.v1`)**:
  - `std.age_math3d` (`Mat4`, `Vec3`, `Quat`) per-instance animated geometry in `src/tunnel_math.at`.
  - 24 instanced neon torus tunnel rings, 16 instanced track rails, 12 instanced obstacle gates, and procedural craft (`cone` hull + `box` wings + `sphere` shield).
- **W1-2 (`age3d.lighting-env.v1`)**:
  - Banking lane-following `camera3d`, dual cyan/magenta neon `pointLight`s, reactive `hit_flare` point light, `hemisphereLight`, `directionalLight`, and linear synthwave `fog3d`.
- **W1-3 (`age3d.materials-postfx.v1`)**:
  - CC0 offline procedural PBR textures (`hull_albedo.png`, `hull_normal.png`, `hull_emissive.png`, `hull_roughness.png`), additive transparent energy shield, and ACES HDR Bloom (`postfx3d`).
- **Playable State Machine & AV / AC / A2R Parity (`PLAN-170`)**:
  - Scalar reactive messages: `Left`, `Right`, `Shield`, `Hit`, `Restart`.
  - Identical output across AV, AC (`--ac-modules` / `--ac-load`), and A2R (`--a2r-modules` / `--a2r-load`).

## Running Manually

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
