# Textured models and UV — G10a

G10a textures: ready. G10b animation/facing pending. G12 pending; first twelve items incomplete.

Run: `python tools/gallery.py launch g10/textures --engine <PLAN-005 autographics-authoring.exe>`.
The separately supplied Windows x64 engine must match engine-locks/auto-ui-005.json. Normal runs use only public --open/--behavior/--behavior-api v1. Select Run in the editor. Edit textures/main.at amplitude from 0.8 to 1.6 (also supplied as main-alt.at) to compare alternating translation and flag visibility; material UV is defined in the GLB. Pause/Step/Stop and save/reopen use the ordinary editor.

Platform/coin/flag are unchanged Kenney3fa8a04 originals with the common colormap. The six-panel CC0 fixture demonstrates baseline; offset [1.1,0.1], 90-degree rotation and scale [0.7,0.6]; clamp versus repeat; nearest versus linear; a double-sided back face; and a foreground sixth panel at local translation [4.0,1.7,0.35] overlapping the repeat and backface panels. Its uncovered edge and distinct baseline colors make near/far occlusion visible in the normal scene; orbit the editor to inspect the depth. Source recipe sources/generate.py uses Python standard library only, packing float32/u16 glTF2 and noninterlaced opaque8×8 PNG (zlib9). Rebuild with `python sources/generate.py <fresh-output> sources/kenney/models` from this item directory. Original complete README/LICENSE and models retained in sources/kenney; image/model CC0 differs from the repository code MIT. licenses/<SHA>.LICENSE binds each resource.

Images belong to model closures, not sprite frame tables. Retained original TANGENT is checked but enables no normal map. Opaque single/double sided, baseColorFactor×sRGB, UV0/KHR transform and LOD0 nearest/linear only; no full PBR, mipmaps, transparent3D, animation or runtime UV writer.

Offline: package g10 with gallery.py, bring the separately fixed engine consumer and matching executable, then extract the entire ZIP anywhere and use the same launch command. The archive includes filtered catalog, sources, PNG/GLB closure bytes, SHA licenses, lock and normal tool. Runtime resources stay below1MiB and seven distinct raw identities including alternate PNG; duplicates in the source folder are the same identities. The test harness is separate from normal launch.
