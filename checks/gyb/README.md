# checks/gyb — PLAN-880 windowless gallery acceptance adapter

Acceptance-side oracle for the G07/G08 gallery examples. It is a PUBLIC
consumer of the fixed plan-880 engine package: a standalone cargo workspace is
materialized by `tools/verify_gyb.py` (this directory is NOT itself a cargo
workspace, and nothing here modifies the engine).

- Reads the ACTUAL `examples/g07-character3d/**` and `examples/g08-runtime-cameras/**`
  files from `--examples-root` (repo checkout or extracted single-example package).
- Drives the public loader → real Auto → Host publish → offscreen GPU capture
  (`Host::with_project` + `SurfaceRuntime::capture`); no windows, no OS input
  events, no private engine modules.
- Binds every consumed source by sha256 into the receipt; `tools/verify_gyb.py`
  turns a green receipt into the strict `previews/<slug>/acceptance.json`
  (gallery validate fails on later source drift).

Run (from the repo or a package root):

```
python tools/verify_gyb.py \
  --engine-root <dir with autographics-auto-driver/ and autographics-prototype/> \
  --runner-sha <engine-locks/plan875.json runner sha256> \
  [--manifest-sha <plan880-consumer-identity.json sha256>] [--check-only]
```

`--check-only` re-runs the oracles and only compares against the shipped
acceptance (package relocation checks). The third-party cargo registry cache
is an explicit prerequisite (`--offline --locked`).
