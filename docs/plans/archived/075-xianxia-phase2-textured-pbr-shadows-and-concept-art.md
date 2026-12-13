# PLAN-075: Xianxia Phase 2 — Textured PBR GLBs, Shadow Gate & Genshin Concept Art

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples\.worktree\plan-075` (`plan-075`)
- **Paired Plan**: `auto-ui` `PLAN-219`

## Verification Summary
- Blender 5.3.1 PBR exporter (`tools/blender_xianxia_assets.py`) generated all 8 multi-map textured `.glb` assets (`sword-immortal.glb`, `flying-sword.glb`, `spirit-wisp.glb`, `realm-boss.glb`, `spirit-deer.glb`, `jade-pagoda.glb`, `practice-target.glb`, `sky-target.glb`) with embedded PNG maps (11–19 images per asset) and `TEXCOORD_0`.
- Generated and visually verified 3 Genshin-style Xianxia concept sheets in `showcases/ai-3d-games/xianxia_cloud_realm/concept_art/` (`spirit-deer-concept.png`, `sword-immortal-concept.png`, `demon-lord-concept.png`).
- `tools/verify_f3_xianxia_playable.py` passed Default Sanctuary AV/AC (`shadow_enabled=True`, 2.47ms/2.42ms) and all 3 combat stages (`VICTORY`, 0.90–1.77ms, > 300 FPS) with grounded shadows & textured PBR rendering visually verified.

## Scope
1. Upgrade `tools/blender_xianxia_assets.py` to generate UV0 + multi-map PBR PNG textures (`baseColorTexture`, `normalTexture`, `metallicRoughnessTexture`, `emissiveTexture`, `doubleSided`) imported directly by Phase 2 `SceneAsset` without texture stripping.
2. Generate 3 Genshin-style Chinese Xianxia anime concept sheets (`spirit-deer-concept.png`, `sword-immortal-concept.png`, `demon-lord-concept.png`) for Image-to-3D (Hunyuan3D / Tripo3D).
3. Update `tools/verify_f3_xianxia_playable.py` to assert `shadow_enabled == True` across Default Sanctuary AV/AC + all 3 Combat Stages at >= 60 FPS, and visually inspect rendered screenshots.
