# PLAN-002 T-07 finding repair evidence

- Date: 2026-10-29
- Finding: F-PLAN-002-R1-01
- Plan revision: r1
- Worktree: `D:/autostack/.wt/ag-002/ag-examples`
- Branch: `codex/plan-002-dev`
- Base: `df4e4f014a21bd7a7fe4a847b183bc551b328e1d`
- Repair commit: `0216a6cedea12e6c927e5d471ba979483ca56848`

## Closed invariant

The character acceptance oracle must inspect pixels from a fresh GPU capture produced by the current Auto pose at the same tick. Host frame/position metadata cannot stand in for the rendered character. The check now covers idle, both run frames, left-run and left-idle mirroring, jump, fall, and landing. Five pose-specific GPU samples per state are compared with pixel expectations decoded independently from the current PNG and composited over the measured background.

The durable counterexamples are `character_reused_capture_negative_control`, which reuses the previous idle GPU samples as run-a and observes `matches=false`, and `character_wrong_air_run_negative_control`, which forces a run frame during jump and observes `matches-jump=false`. The accepted sibling path checks all listed states against actual captures; left-run/left-idle exercise flip in both run and idle poses.

## Targeted verification

- `python tools/verify_g09.py ... --no-write`: exit 0; executes the current source and negative controls without rewriting acceptance.
- `python tools/verify_g09.py ... --check-only`: exit 0; 18/18 required oracles (atlas 9, character 9), 16 source hashes and two full license hashes. Receipt: `D:/autostack/plan-artifacts/ag-examples/plan-002/repair1-final-check/receipt.json`, SHA-256 `da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7`.
- Fresh pose observations: all five GPU samples equal their independently decoded expectations for idle, run-a, run-b, left-run, left-idle, jump, fall, and landing. Reused-idle-as-run-a and run-pose-on-jump each differ at the selected pose-specific pixel.
- `python -m unittest test_gallery.SpriteProfileRoutingTest`: 7 passed.
- `python tools/gallery.py validate --all`: 10 IDs, 18 entries, four locks passed.
- Rebuilt ZIP: 31 files, 75,978 bytes, SHA-256 `a6a0cc2b2a718bc5b16bb38e197579ef3f576c2190af7cfc9ab33a34057a2d12`.
- Offline A→B package validation: 18/18 oracles in A and B, manifests and identities accepted after relocation; PNG, license, and selected-lock tampering refused, exact-byte restoration accepted. A receipt SHA-256 `4a796016bec946342f31dc75df57dbc8e48192114265738096764624e60d04c4`; B receipt SHA-256 `bd51db9f45ed193799acc077657451256eaa517e031de62d94b5afcded300be4`.

## Scope and remaining gates

This closes the AC-04/V-03 coverage finding and the T-06 package evidence reopened by review. No engine, SDK, language, production UI, acceptance semantics, or dependency revision changed. T-08's frozen merge gates and the Plan-level full Gallery/AG milestone remain pending their stated owners.
