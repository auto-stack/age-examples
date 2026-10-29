# Original node animation and facing

Open scene.agscene and select Run, or use the Gallery g10/animation launcher
with the fixed PLAN-006 executable. Normal movement and jump actions drive
idle/walk/jump; the initial original static clip is the comparison pose.
Orbit the camera to observe camera-relative movement and retained facing at rest.

main.at is the bound public Auto source. main-alt.at doubles phase speed while
keeping movement and clip selection identical. Explicit override:
`autographics-authoring --open scene.agscene --behavior main-alt.at --behavior-api node-animation3d`.
Pause, Step, Stop and new Run use the ordinary editor controls. SaveAs retains
the original model/image closure and bound main source for offline cold reopen.

Original GLB and PNG are content-addressed in assets/. The model's URI remains
Textures/colormap.png; the scene's validated closure resolves that original URI
to the packaged image. Do not rename the GLB's URI or remove animation tracks.
Kenney assets are CC0; complete provenance and upstream notices are in the
archive's licenses/ and the adjacent sources/kenney/. This example is a finite
animation capability demonstration; G12 and the full Gallery remain pending.
