# g11/3d components-3d-bindings authoring (PLAN-013)

The `g11/3d` subentry is migrated to the delivered auto-ui/PLAN-030
components-3d-bindings source-build chain (delivery `804d7303`;
independent-context final review evidence supplemented 2026-11-02,
auto-ui `c29e84cf`). The living author source is `src/`: the shared
modules `props.at` (six parked pure templates), `player.at`, `coin.at`,
`extra.at` (Hazard/Goal/VoidTrap), `probes.at`, `oldgen.at`, and the
roots `main.at` / `main-alt.at` plus the specialist roots
`main-triple.at` / `main-geometry.at` / `main-oldgen.at`. Generated
scene/6 products live under `generated/<variant>/`. The permanent
negative fixture `src-negative/stale/` is a source-only set (never a
Ready choice); its stale-handle rejection is named oracle 25.

- Eight stateful nodes exactly (root + Player + three same-def Coins +
  Hazard + Goal + VoidTrap); pure Ground/templates carry no state slots.
  Each Coin binds its own Slot/Template/Pair/Actor symbols plus its
  original birth coordinates as plain parameters and keeps its instance
  handle / one-shot collect state as local model fields. Author code
  contains zero numeric slot/pair/scene IDs.
- The root `Life.Tick` is the explicit author schedule, preserving the
  original `app_update` order: Player `.Move(dt)` first (reports
  `.Moved` back), the frozen 1-or-3 event ladder dispatching named
  pairs (moving ticks read one event, idle ticks up to three), the
  no-event Saw patrol commit (`hz.Commit()` on `n==0` only, while
  `hz.Advance()` advances hy/hdir every tick with the original ±0.05
  flip at base±0.2), then the accepted-restart gate on the root result.
- Pair pool declaration order preserves the original runtime pair ids
  0..5 (`shard_a, shard_b, shard_c, hazard, goal, voidp`); template
  declaration order preserves the original template identity
  (`ShardA, ShardB, ShardC, Saw, Beacon, VoidZone`).
- Fidelity against the historical files (kept byte-preserved as
  history): Character cylinder (3,1,-3) scale (0.4,0.5,0.4) with the
  config-time start placing the body leaf at y=0.5; Ground (15,-1.1,-3)
  scale (40,1,2) solid; three Shard Mob templates scale 0.5/0.6/0.7;
  Saw/Beacon/VoidZone cylinders parked hidden at x=-30; collect
  x=8/10/12, Saw x=9 (sphere 0.5), Beacon x=16 (win requires bag==3),
  VoidZone z=-8; camera orbit distance 8, pitch 45, perspective;
  materials are the cylinder/mob default (0.9, 0.3, 0.2, 1.0) — the
  generated scene rows match the original `scene.agscene` values.
- Configurations: main = speed 2.0, Saw base 2.4 rate 0.05; main-alt =
  speed 2.6, Saw base 0.9 rate 0.08 (flip still ±0.05) — the real
  trajectory fails at the Saw around x=9 instead of winning
  (original V-02/V-03 outcome split).
- Specialist sources: `main-triple` colocates the three Coins at
  (3,1,-3) so one step fires the same-tick three-engine block; 
  `main-geometry` carries the corner aabb/sphere and tangent sphere
  probes; `main-oldgen` drives the same-slot respawn/explicit-rebind
  generation lifecycle. All verify from real generated sources through
  the acceptance adapter; `stale` is the permanent negative fixture.
- Frozen consumption: engine-locks/auto-ui-030.json (generator
  node2d-lower `--profile components-3d-bindings`, SDK pin 7b987ca8 /
  681 files, auto-lang 835816fa3, rustc 1.98.0). Regeneration must be
  byte-identical from the committed src modules only; identity.json
  regenerates byte-identical modulo the provenance.product label.
