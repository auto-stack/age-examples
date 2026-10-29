# G09 Character motion

Open `scene.agscene` and run `main.at` with the `sprites2d` behavior API. The
repository launcher runs it with
`python tools/gallery.py launch g09/character --engine <pinned-runner>`. Action
0/1 moves left/right and action 2 jumps. The scene includes a broad floor, a
low platform, and a right wall. Auto calls the real character move and grounded
APIs on each tick: idle selects cell 0, the run cycle alternates cells 1 and 2,
upward motion selects jump cell 3, and downward motion selects fall cell 4.
Horizontal direction flips the sprite while leaving its collision box alone.

To compare cadence, pass the same scene and `main-alt.at` to the runner's
public `--open`, `--behavior`, and `--behavior-api sprites2d` options. The
alternate slows only the two-frame grounded run cadence; it retains the same
action, jump, gravity, and ground rules. The original five-pose 160×32 RGBA8
sheet uses one character palette with distinct limb silhouettes for idle, both
run beats, jump, and fall. Its frame table and source recipe are beside the
hashed image.
