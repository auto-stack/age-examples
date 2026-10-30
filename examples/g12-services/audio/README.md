# G12a — actions and one-shot audio (audio ready; G12b HUD pending)

One public subentry, `g12/audio` (auto-ui PLAN-012 consumer, profile
`autographics.audio2d/1`, scene `autographics.scene/7`). A real Auto script
owns a 2D character, one platform and two visible collectibles:

- grounded jump edge → one `jump` cue (frames `[0, 7403)`),
- leaving the air → one `land` cue (frames `[20046, 22504)`),
- first overlap of each collectible → one `coin` cue (frames `[7403, 20046)`)
  plus a true `ag_object_despawn`, so a stay can never repeat the cue.

Held keys cannot re-fire a cue (pressed bits are consumed once per read) and
the Auto owns the whole ordinal series; the Host never replays cues from
motion state. All three cues are non-overlapping spans of one derived PCM16
bank (`assets/b0b740dc….wav`, 22504 frames, 44100 Hz, stereo) documented in
`bank-audit.json`; the original Kenney Ogg sources are retained unchanged
under `sources/` with their CC0 provenance (`SOURCE-README.md`; upstream code
license separately in `SOURCE-LICENSE.md`).

`main-alt.at` is byte-identical to `main.at` except the coin gain 1.0 → 0.5,
so the actually mixed PCM differs between the two entries (source
sensitivity). Per-callback pricing stays inside the frozen 32-credit budget:
the character sweep costs 26 (entry + slide + grounded scan), so the Auto
reads at most one trigger event per callback and the worst accepted callback
is exactly 32 (a pickup tick that also carries the jump or land cue); the
acceptance oracle drives 32/33 boundary variants separately.

Launch with the gallery (the engine binary is passed explicitly and its
SHA-256 must match `engine-locks/auto-ui-012.json`):

    python tools/gallery.py launch g12/audio --engine <autographics-authoring>

Normal launches open a window and enable the default native audio output
automatically; a missing or failing output device is a named failure, never a
silent fallback. G12b (HUD) is a separate pending delivery (ag-examples
PLAN-006) and is intentionally not declared here.
