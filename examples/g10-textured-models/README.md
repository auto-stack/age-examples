# Textured models, node animation and visual facing — G10

G10 has two projects: textures/UV and original node animation/facing. Both consume
one fixed PLAN-006 engine. G12 and the complete Gallery remain pending.

Run: `python tools/gallery.py launch g10/textures --engine <PLAN-006 autographics-authoring.exe>`.
The separately supplied Windows x64 engine must match engine-locks/auto-ui-006.json. Normal runs use only public --open/--behavior/--behavior-api v1. Select Run in the editor. Edit textures/main.at amplitude from 0.8 to 1.6 (also supplied as main-alt.at) to compare alternating translation and flag visibility; material UV is defined in the GLB. Pause/Step/Stop and save/reopen use the ordinary editor.

Run `python tools/gallery.py launch g10/animation --engine <same engine>` for the
original Kenney character. The initial pose uses the original static clip;
Run updates use idle at rest, walk with four-way movement and jump in the air.
Use the editor's normal movement/jump actions and camera orbit controls.
Auto computes camera-relative movement, visual facing and seconds of animation
at fixed ticks. Facing persists when stopped; animation does not change the
collision shape. Pause holds phase, Step advances one tick, and Stop/new Run
restores the initial static pose. Compare animation/main-alt.at (twice the phase
speed) through an explicit public source override with `--behavior-api node-animation3d`.
The bound main script travels with SaveAs and cold reopen.

The exact 87624-byte character.glb and common colormap retain upstream commit
3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0 and all four ordinal clips
(static, idle, walk, jump), 44 LINEAR channels and no skin. Full upstream notices
and source hashes accompany the archive. No clip conversion, skin animation,
blending, root motion or complete platformer is supplied.

Platform/coin/flag are unchanged Kenney3fa8a04 originals with the common colormap. The six-panel CC0 fixture demonstrates baseline; offset [1.1,0.1], 90-degree rotation and scale [0.7,0.6]; clamp versus repeat; nearest versus linear; a double-sided back face; and a foreground sixth panel at local translation [4.0,1.7,0.35] overlapping the repeat and backface panels. Its uncovered edge and distinct baseline colors make near/far occlusion visible in the normal scene; orbit the editor to inspect the depth. Source recipe sources/generate.py uses Python standard library only, packing float32/u16 glTF2 and noninterlaced opaque8×8 PNG (zlib9). Rebuild with `python sources/generate.py <fresh-output> sources/kenney/models` from this item directory. Original complete README/LICENSE and models retained in sources/kenney; image/model CC0 differs from the repository code MIT. licenses/<SHA>.LICENSE binds each resource.

Images belong to model closures, not sprite frame tables. Retained original TANGENT is checked but enables no normal map. Opaque single/double sided, baseColorFactor×sRGB, UV0/KHR transform and LOD0 nearest/linear only; no full PBR, mipmaps, transparent3D, animation or runtime UV writer.

Offline: package g10 with gallery.py, bring the separately fixed engine consumer and matching executable, then extract the entire ZIP anywhere and use the same launch command. The archive includes filtered catalog, sources, PNG/GLB closure bytes, SHA licenses, lock and normal tool. Runtime resources stay below1MiB and seven distinct raw identities including alternate PNG; duplicates in the source folder are the same identities. The test harness is separate from normal launch.
