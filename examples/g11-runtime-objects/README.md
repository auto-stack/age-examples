# G11 — Runtime object identity, finite triggers and audited rounds (2d: PLAN-007 node2d chain; 3d: PLAN-001 consumer)

- Purpose: consume the delivered auto-ui public trigger capabilities as-is:
  real instance create/destroy with generation identity, at most 8 explicit
  trigger pairs (closed AABB or circle/sphere radius), bounded one-shot event
  reads, and a user-owned restart that opens a fresh Run. Since PLAN-007 the
  `g11/2d` subentry runs the delivered auto-ui/PLAN-017 node2d authoring chain
  (see `2d/README-node2d.md`); `g11/3d` keeps consuming the auto-ui/PLAN-002
  delivery unchanged.
- Capability: C11 (object identity / events). Two dimensions, one mechanism;
  no textures, animations, sounds or HUD.
- Subentries: `g11/2d` (circle/quad 2D playground — declared node2d
  `main`/`main-alt` variants) and `g11/3d` (3D mob shards, camera-relative
  walk; `scene.agscene` + `main.at` + parameter-edited `main-alt.at`).
- Engine: `g11/3d` pins `engine-locks/auto-ui-002.json` (auto-ui PLAN-002
  delivery `0ee5ad0`, runner sha256 in that lock); `g11/2d` pins
  `engine-locks/auto-ui-017.json` (auto-ui PLAN-017 delivery `9a8a5be`, which
  also pins the fixed `node2d-lower` generator). `gallery.py launch` refuses
  any other engine binary for these subentries. The engine is never rebuilt or
  patched here.
- Operate: `python tools/gallery.py launch g11/2d --engine <runner>` (or
  `g11/3d`), then press **Run**.
  - 2D: **D / right arrow** walks right, **A / left arrow** walks left. Collect
    the three items on the line (gold circle, cyan quad, magenta circle — each
    one counts exactly once and disappears). The green goal only wins after all
    three; the red hazard patrols above the line and fails only if you can reach
    it (in `main-alt.at` it sits on the line), and the dark left void zone is
    out of bounds. After Won/Failed press **Enter** once to start a fresh round
    (position, item count, camera and all three items return).
  - 3D: **D / right arrow** walks along the orbit camera's right axis, so the
    walk direction rotates with the camera (drag with LMB to orbit, wheel to
    zoom). Collect the three shards, then touch the green Beacon. Orbiting 90°
    and walking right now moves along the screen-forward direction into the
    off-path dark void zone at z=-8 — that is the out-of-bounds failure.
    Press **Enter** after Won/Failed for a fresh round.
- What is really exercised: three distinct item instances (template ids 3/4/5)
  each counted once and destroyed; a hidden-but-alive instance still triggers
  (visibility is presentation only, only destruction revokes eligibility); a
  same-slot respawn is a new generation that is never auto-reattached (an
  explicit `ag_trigger_bind` is required, and operating the old handle faults);
  four/one event limits and one read per moving callback keep the frozen
  32-credit budget.
- Frozen pricing and its consequence: one character sweep costs ~26 credits, so
  a moving callback reads a single event while a non-moving callback reads up to
  three. The same-tick triple collection is therefore demonstrated by the
  acceptance adapter with a stationary variant plus the published three-enter
  block; the walk collects one item per tick by design (items are 2 units apart).
- Parameter contrast: `main-alt.at` moves the hazard onto the walk line and
  raises the speed/patrol rate; the real trajectory then fails at the hazard
  (x≈9) instead of winning at the goal (x≈16). Swap `main.at` <-> `main-alt.at`
  and Run again — no engine rebuild. Restore by restoring the original files
  (byte equality against the lock-bound hashes is the acceptance gate;
  `gallery.py validate --all` fails on drift).
- Pause/Stop: while paused a dispatched input moves nothing; Stop restores the
  opened scene unchanged; a fresh Run starts at the original position. A held
  Enter does not chain rounds (only a fresh edge opens one).
- Acceptance: windowless consumer adapter (`checks/g11/`, run via
  `python tools/verify_g11.py --engine-root <consumer-package> --runner-sha
  <lock runner>`) drives the actual files through the public loader → real Auto
  → Host publish → offscreen GPU capture, checks the trigger geometry with an
  independent closest-point oracle (AABB vs circle/sphere corner and tangent),
  the same-tick triple, stay/exit, visibility, generations and restart, and
  writes `previews/g11-runtime-objects/acceptance.json` with per-source hashes.
- Platforms: verified on windows-native-x64 only; every other platform is
  untested. Engine acquisition: the fixed consumer package for this lock, or
  rebuild with `cargo build --locked --offline --bin autographics-authoring`.
