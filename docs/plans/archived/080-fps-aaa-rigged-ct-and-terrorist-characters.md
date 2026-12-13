# PLAN-080: AAA Rigged & Animated CT Police & Terrorist Tactical Operators (`arena_fps_bot`)

**Status**: Completed  
**Worktree**: `D:\autostack\age-examples-plan-080` (`branch: plan-080`)  
**Parent Architecture**: `../auto-ui/docs/design/autographics/age-aaa-threejs-rendering-parity.md`  
**Pipeline**: `tools/asset_pipeline/` (`PLAN-078`)

---

## Objective

Replace the boxy cylinder/sphere characters (`ct-police.glb`, `terrorist.glb`, `terrorist-heavy.glb`) with COD / `saltline-fable-5.2` sculpted anatomical tactical operators bound to a 19-bone humanoid rig with 5 named NLA animation clips (`"Idle"`, `"Patrol"`, `"Crouch"`, `"Fire"`, `"Death"`):
1. **`ct-police.glb`**: Counter-Terrorist SWAT operator facing Blender `+Y` (glTF `-Z`, ~1.74m, feet at `Z=0`) with dark navy ripstop BDU, Kevlar MOLLE plate carrier + mag pouches, assault backpack + whip radio antenna, FAST ballistic helmet, Peltor headset, cyan tactical goggles, knee pads, drop-leg holster, and lugged combat boots. Mounted with `deform: true, clip: "Idle"` for 3P OTS view.
2. **`terrorist.glb`**: Desert tactical insurgent facing Blender `-Y` (glTF `+Z`, ~1.76m, feet at `Z=0`) with desert-camo combat jacket, khaki cargo trousers, crimson shemagh/headband, balaclava + eye-pro, charcoal chest rig, and slung AK carbine across the chest.
3. **`terrorist-heavy.glb`**: Heavy Juggernaut Commander boss facing Blender `-Y` (glTF `+Z`, ~2.08m, feet at `Z=0`) with EOD blast collar, beveled shoulder pauldrons, armored forearm bracers, reinforced plate carrier, heavy ammo backpack, armored shin/thigh greaves, and blast helmet with glowing amber-crimson visor slit.

---

## Checklist

- [x] **Step 1**: Create sibling worktree `D:\autostack\age-examples-plan-080` and `PLAN-080` doc.
- [x] **Step 2**: Generate & inspect Nano Banana 4-view character concept sheets (`ct_swat_4view.jpg`, `terrorist_heavy_4view.jpg`).
- [x] **Step 3**: Implement `tools/build_fps_characters.py` and export `ct-police.glb`, `terrorist.glb`, and `terrorist-heavy.glb`.
- [x] **Step 4**: Run `age_asset_doctor --strict-pbr` (`CHARS_ZERO_ERRS=True 3`), verify pool headroom (`TOTAL_DEFORM_TEX=41.95 MiB < 64 MiB`), and inspect 2x2 turnaround renders.
- [x] **Step 5**: Mount `ct-police.glb` with `deform: true, clip: "Idle"` across all 4 CS stages.
- [x] **Step 6**: Run `tools/verify_f2_fps_playable.py` (`>= 60 FPS`) and inspect 3P CT + Combat Terrorist + Stage 4 captures.
- [x] **Step 7**: Review gate, archive into `docs/plans/archived/`, bump `.next-id` -> `081`, merge `--no-ff`, remove worktree & branch.

---

## Verification Results

- **`age_asset_doctor.py --strict-pbr` (`CHARS_ZERO_ERRS=True, 3/3`)**:
  - `ct-police.glb`: `3350 verts, 3528 tris, 5 parts, 19 joints, clips=['Idle', 'Patrol', 'Crouch', 'Fire', 'Death'], ch=18/128, 1752.4 KiB raw, 6.42 MiB tex`
  - `terrorist.glb`: `3228 verts, 3404 tris, 5 parts, 19 joints, clips=['Idle', 'Patrol', 'Crouch', 'Fire', 'Death'], ch=18/128, 2223.4 KiB raw, 6.56 MiB tex`
  - `terrorist-heavy.glb`: `4128 verts, 4420 tris, 5 parts, 19 joints, clips=['Idle', 'Patrol', 'Crouch', 'Fire', 'Death'], ch=18/128, 1450.6 KiB raw, 6.42 MiB tex`
  - Total deformable textures (`CHAR_TEX=19.41 MiB + VM_TEX=22.55 MiB = 41.95 MiB < 64 MiB`).
- **`python tools/verify_f2_fps_playable.py --out D:\autostack\age-examples\artifacts\f2_verify_080`** (`exit 0`, all stages >= 60 FPS):
  - Stage 1 Dust2 Long A AV: `waves=3/3 kills=9 hs=7 acc=100.0% (8.50ms)` | AC: `(1.30ms)`
  - Stage 2 Shooting Range AV: `static=6 moving=6 streak=12 drop=1 pick=1 reload=1 (5.78ms)` | AC: `(1.36ms)`
  - Stage 3 Dust2 B Tunnels AV: `waves=4/4 kills=12 hs=9 acc=100.0% (6.67ms)`
  - Stage 4 Dust2 Mid Citadel AV: `waves=5/5 kills=15 hs=14 acc=79.2% (6.46ms)`
