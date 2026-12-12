# PLAN-074: Blender 5.3.1 High-Detail Chinese Xianxia 3D Asset Rebuild

- **Status**: Complete (Verified)
- **Worktree**: `D:\autostack\age-examples\.worktree\plan-074` (`plan-074`)

## Scope
1. Author `tools/blender_xianxia_assets.py` targeting Blender 5.3.1 (`E:\soft\Blender 5.3\blender.exe`) to sculpt and export all 8 Xianxia `.glb` assets with smooth curved geometry, lathe profiles, swept 3D curves, and authentic Chinese Xianxia styling (eliminating boxy/robotic silhouettes):
   - `sword-immortal.glb` (青莲剑修)
   - `flying-sword.glb` (青霜仙剑)
   - `spirit-wisp.glb` (魔教幽魅 — Fox/Demon Mask, horned tattered Taoist mantle, orbiting talisman blades)
   - `realm-boss.glb` (血煞魔尊 — Towering Demon Overlord with curved bull/dragon horns, armored war-robe, and Flame Dharma Halo)
   - `spirit-deer.glb` (九色仙鹿 — Smooth organic body, S-curved neck, multi-branched golden antlers)
   - `jade-pagoda.glb` (飞檐云阁 — 3-tier octagonal pavilion with curved flying eaves & golden lotus spire)
   - `practice-target.glb` (演武圆靶 — Round concentric martial-arts target on curved easel)
   - `sky-target.glb` (悬浮八卦灵环 — Beveled celestial Bagua sky ring & golden spirit crystal)
2. Sanitize exported GLBs (`sanitize_glb_for_age`) to strictly satisfy `autographics-auto-driver/src/authoring/assets.rs` (single embedded buffer, JSON+BIN chunks, zero extensions/textures/emissive/doubleSided, opaque PBR metallic-roughness factors, identity node transform, `POSITION`+`NORMAL` only, `<= 16` primitives).
3. Wire Blender 5.3 invocation into `tools/xianxia_realm_builder.py`, regenerate `assets/` and `stages/`, and verify with `tools/verify_f3_xianxia_playable.py` + close-up screenshot inspections at >= 60 FPS.
