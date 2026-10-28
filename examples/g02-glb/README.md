# G02 — local static GLB model

- Purpose: one small flat-color GLB model, fully visible, static framing.
- Capability: C03 (3D static geometry/assets).
- Subentry `g02/main`: scene `g02-main/scene.agscene` referencing
  `assets/42c9da67….glb` (two-parts: red and green triangle, MIT, PLAN-838
  self-authored; see `licenses/42c9da67….LICENSE`).
- Operate: `python tools/gallery.py launch g02/main --engine <exe>`.
- Acceptance oracle: rendered capture shows both visible parts (red AND green
  pixel regions); a single-byte corrupted asset copy is rejected by validation
  and launch refusal (asset closure check); after relocation the project
  reopens with identical document hash.
- Supports: static flat-color GLB, fixed editor framing, relocation.
  Rejects/does not claim: orbit camera, textures, animation, network loading.
- Modify & restore: point the scene at a modified asset copy to see rejection;
  restore by restoring the original bytes (hash equality is the gate).
