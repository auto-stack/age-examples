# PLAN-005 G12a gallery execution contract (T-02)

**Status: frozen 2026-10-30 on the single tree `D:/autostack/.wt/ag-005/ag-examples`,
branch `codex/plan-005-dev`, base `745f1ac`.** Engine input is the delivered
auto-ui PLAN-012 consumer only, read-only: master ancestor `78632af39de28881618f9219d07e20a9b7a5b56f`,
source identity `research/plan012-identity.json` (1536 files, SHA256
`640126305f058592ea02423c8888cefd6a8c26f68e99a09d3f4d90f02834dd6f`,
`verify_plan012.py --controls` exit 0), SDK pin `7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467`
(681 files / 17 local packages / 479 metadata packages / 29 path edges),
workspace locks at the delivery commit:
`autographics-auto-driver/Cargo.lock` git blob `d7738d27a938b2f050fe98265bded84032e8f38e`
(SHA-256 of the file bytes `4a0b3040fffa2523f3932f2ab2b427e3c13285abce751813147cfe28000d9b06`,
verified equal to the delivery-commit file), `autographics-prototype/Cargo.lock`
git blob `bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6` (file bytes unchanged).
Runner `autographics-authoring` built from that source with
`cargo build --locked --offline --bin autographics-authoring`:
SHA256 `b089d10edf4610b2fd9415313477fdd1a718014f35e81e16100295b8350a54a3`
(90387456 bytes), recorded in `engine-locks/auto-ui-012.json`; 146 existing
SDK warnings retained, none new. Dependency ag-examples PLAN-004 is
delivered/archived on this base.

## Frozen single entry

- Exactly one new logical item `g12` (slug `g12-services`, capability C12,
  category public-auto) with exactly one subentry `g12/audio`
  (project `audio`, scene `audio/scene.agscene`, behavior
  `audio/main.at`, API `autographics.audio2d/1`, scene schema
  `autographics.scene/7`). Catalog grows 11 items/20 entries → 12 items/21
  entries. G12b HUD stays a separate pending plan (ag-examples PLAN-006):
  no HUD subentry, no scene-less placeholder, catalog title and subentry
  notes must say audio ready / HUD pending.
- `audio/main-alt.at` differs from `audio/main.at` in exactly one semantic
  value: the coin cue gain 1.0 → 0.5 (plus its comment). Both entries share
  the scene; the mixed PCM must differ (V-02 source sensitivity).

## Input / action mapping (Auto-owned)

`ag_actions_snapshot()` (1 credit, consume-once pressed bits): held = low 6
bits, pressed = packed/64; 2D action bits Left=0, Right=1, Jump=2, Restart=3.
The Auto script integrates vertical velocity itself (character2d has no
built-in gravity): grounded Jump edge ⇒ vy = 4.5; per tick vy -= 12·dt;
`ag_char_move(right·2.5·dt, vy·dt, 0.002)`; grounded ⇒ vy = 0.

Cue rules (all decided by the Auto, Host never replays from motion state):

| event | cue | span | fire condition | repeat guard |
|---|---|---|---|---|
| grounded jump edge | 0 `jump` | [0, 7403) | pressed bit 2 while grounded (g0), armed | pressed consumed once; grounded+armed required |
| first collectible overlap | 1 `coin` | [7403, 20046) | trigger enter pair 0/1 | true `ag_object_despawn` + per-coin `k0`/`k1` latch |
| leaving the air | 2 `land` | [20046, 22504) | grounded transition with air > 0 | air counter resets on grounded |

Ordinals: one Auto counter, strictly increasing per Run (1, 2, 3, …), reset
only by a new Run. Held/standing/stay never emits; a callback may carry up to
three emits (jump+coin+land are mutually exclusive by construction, coin
events are read via at most two `ag_event_next()` reads).

## Frozen credit ledger (32 per callback, audio2d profile)

| call | charge | worst case/callback |
|---|---|---|
| `ag_actions_snapshot` | 1 | 1 |
| `ag_char_move` | 26 total (1 entry + 24 `ag_move_and_slide` sweep + 1 grounded scan, measured from the API source — the g11 "sweep is 26") | 26 |
| `ag_char_grounded` | 1 | 1 |
| `ag_event_next` | 1 per read | 1 (this Auto reads at most ONE event per callback) |
| `ag_event_pair`/`ag_event_phase` | 0 | 0 |
| `ag_object_spawn`/`ag_trigger_bind`/`ag_char_bind`/`ag_char_solid`/`ag_camera_follow_2d` | app_start only | 0 in app_update |
| `ag_object_despawn` | 1 | 2 |
| `ag_audio_emit` | 1 | 2 (jump/land and coin may share a tick; two coins queue across callbacks) |
| **total** | | **32 = budget (event tick with jump/land + coin); a plain moving tick is 28** |

Boundary oracle: a controlled variant makes exactly 32 charged calls in one
callback (accepted) and 33 (named `QueryBudget` fault, candidate rejected);
see V-05.

Trigger shape: coin pickups bind shape 1 (circle radius 0.4). Measured on the
probe: `ag_move_and_slide` rests exactly `clearance` (0.002) short of an
obstacle AABB touch, so a shape-0 box overlap is unreachable by walking; the
shape-1 closest-point test fires through that gap (the same option the g11
hazard uses). Engine unchanged.

## Frozen audio material (012 actual delivery, no re-derivation)

- Bank: `audio/assets/b0b740dc49e51abefff9bb1af830080fe00f817b468614992040d438d6171c3d.wav`,
  PCM16 RIFF stereo, 44100 Hz, 22504 frames, 90060 bytes; SHA256
  `b0b740dc49e51abefff9bb1af830080fe00f817b468614992040d438d6171c3d` — the
  exact bytes of the frozen PLAN-012 derivation (receipt bank-audit.json).
  Recipe/provenance: Kenney `Starter-Kit-3D-Platformer` @
  `3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0`, channel-duplicate to stereo,
  PCM16 quantize, no resampling, no amplitude edit; per-source audit
  (hashes/frames/peaks/max quantization error ≤ 1.53e-5 = 1/65536 ≤ the 1/32768
  plan bound) ships as `audio/bank-audit.json`; original Ogg sources retained
  under `audio/sources/` (jump 5805 B `f090c166…`, coin 6620 B `df55e931…`,
  land 5885 B `145a1c17…`, total 18310 B); CC0 provenance texts retained
  (`SOURCE-README.md`, `SOURCE-LICENSE.md`), root-relative
  `license_sources` binds `licenses/b0b740dc….LICENSE` byte-exact.
- Scene cues: three non-overlapping spans of that bank, gains 1.0 (alt: coin
  0.5); ≤ 8 cue names, 128-byte names, half-open valid ranges (engine
  `scene/7` validation already enforces; the gallery validator re-checks
  against the declared asset frames).
- Raw sizes: 90060 B bank total; no PNG; default resource target ≤ 1 MiB met
  (bank < 0.09 MiB). Engine caps unchanged (8/32 MiB raw pool, 64 MiB CPU,
  native manager reserve ≈ 33.5 KiB, warm decode delta 0 per 012 receipts).

## PCM / native observation (oracle shape)

- Independent oracle: read the shipped WAV bytes as PCM16 RIFF (no production
  codec), slice the requested cue spans, scale by requested gains, sum →
  expected stereo f32. Actual: `public_audio::resolve_cues` on the accepted
  Host + local `Mixer::begin/accept/render` at 44100 Hz. Threshold: max
  abs sample diff ≤ 2e-5 (012 measured 1.79e-7 for codec identity; quantized
  bank path measured ≤ 1.53e-5); voices() back to 0 after the span; nonzero
  PCM required.
- Native: `Host::audio_snapshot()` during a real Run must report
  `manager=true`, `run` = current Run, `nonzero > 0` frames on the default
  output stream; after `stop_play()` the next observation reports `run=0`.
  No microphone/system capture; no play-call counters as substitutes. If no
  usable default output device exists this is a named blocker, never a skip.
- Frames: `Frame.audio` carries the accepted `Packet{run, bundle, requests}`
  with `audio_disposition` Played/SuppressedByStep/Replay; lifecycle oracles
  use Pause (no new callbacks), neutral Step (ordinals consumed,
  SuppressedByStep, no new voice), Stop (`run=0`, voices cleared) and a new
  Run (fresh ordinal series, old Run replay fails).

## Bad input and recovery

Named rejections (sticky, whole candidate, last-good preserved): repeated /
non-increasing or out-of-range ordinal, unknown cue id (≥ 3), gain outside
[0,1], emit mixed with a bundle, > 4 emits/callback, > 8 voices, 33rd charged
call. Corrupt inputs are refused before Ready: bank byte flip / wrong
metadata (rate/channels/frames) / Ogg-masquerading-as-WAV / cue span drift /
license drift / source-byte drift / runner identity drift all fail gallery
validate or the engine; exact byte restoration heals without a rebuild
(zero-engine repair path). Postaccept output-device error: engine faults
audio, retains accepted visual, clears the Run (012 policy, re-observed in
T-05 negative controls only as owned by the engine — the gallery adds no
engine change).

## Verification matrix binding

| V/S | oracle set (checks/g12a/gallery_runtime.rs) |
|---|---|
| V-01/S-01 | scene/7 + lock identity + audio metadata/cue/license strict validation (tools/verify_g12a.py structure gate + gallery validate); old 11 items/20 entries byte-identical |
| V-02/S-02 | real main.at run: jump/land/coin ×1, held/stay ×0, ordinals 1..4, PCM oracle per cue, native nonzero; main vs alt gain → different PCM; two commands in one callback |
| V-03/S-03 | Pause / neutral Step (SuppressedByStep) / Stop (run=0) / new Run fresh ordinals; repeated ordinal, unknown cue, gain 1.01 named rejections |
| V-04/S-04 | verify_packages `--only g12`: single ZIP A→B, manifest hashes, validate, --inspect identity, real runtime in A and B, save/reopen, bank/license/source/lock tamper + zero-engine repair |
| V-05/S-05 | 32 accepted / 33 named fault; warm re-run decode delta 0; resource snapshot under 64 MiB CPU; old-item targeted checks unchanged |

AC-01 (012 inputs + device conditions) is closed by the header evidence above
plus the probe below. T-03..T-06 may start only after the probe records PASS.

## T-02 whole-chain probe (gate to open T-03+)

Local-only probe: `D:/autostack/plan-artifacts/ag-examples/plan-005/probe`
(standalone cargo workspace, engine root = the delivered consumer, no engine
modification). It runs the ACTUAL drafted project bytes: real main.at run
(silence on settle, two coin cues ×1 on first pickup, jump ×1 on grounded
edge, no held repeats, land ×1, ordinals 1..4, mixer-PCM vs independent
oracle ≤ 2e-5, native manager + nonzero frames, stop → run 0); alt gain
sensitivity; two audio commands in one callback; 32/33 charged-call
boundary.

**Result: PASS (2026-10-30, exit 0).** Observed sequence on the real files:
jump cue (ordinal 1) at tick 36, land cue (ordinal 2) at tick 79, coin cue
(ordinal 3) at tick 89, coin cue (ordinal 4) at tick 161, character ends at
x=8.75 having collected both pickups; held Right+Jump over the collected
spots stays silent; native snapshot reports manager=true, run unchanged and
nonzero>0 during the live window, run=0 after stop; alt coin render differs
from main; two audio commands share one callback; 32 charged calls accepted,
33rd faults `QueryBudget`. Probe fixes folded into the frozen files:
templates parked off the play line (a static template node at the spawn site
blocks the sweep even after the instance despawns — the g11 pattern),
coin triggers shape 1 radius 0.4 (shape-0 overlap is unreachable across the
sweep clearance), one event read per callback (move sweep costs 26, so the
worst accepted callback is exactly 32), variant scripts bind char+camera
(unbound camera2d faults error 27).

## Remaining stage owners

- T-03: project files (this contract's frozen material) + example.json + licenses.
- T-04: `engine-locks/auto-ui-012.json` + gallery validate g12 branch +
  catalog/`verify_packages.py --only g12` routing + `tests/test_gallery.py`
  audio negatives.
- T-05: `checks/g12a/gallery_runtime.rs` + `tools/verify_g12a.py`
  (acceptance receipt `previews/g12-services/acceptance.json`).
- T-06: single ZIP A→B, budgets, old-item targeted pass, fmt/compile, commit,
  SD delta notes (HUD pending wording), review handoff.
- Review/merge gates: independent final review then merge-owned full gates
  (pending by workflow; not claimed here).
