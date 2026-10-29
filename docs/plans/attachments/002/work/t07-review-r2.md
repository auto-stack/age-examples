# PLAN-002 T-07 final review r2 (superseded)

Historical r2 pass on `0216a6c`, superseded after the G09 lock was found to pin auto-ui PLAN-002 as PLAN-004 delivery. The corrected independent R4 review is in `t08-corrected-provenance.md` and the archived Plan.

- Date: 2026-10-29
- Plan revision: 1
- Review scope: final
- Reviewer limitation: same goal thread/session as implementation; no separate reviewer session was opened. Reconstructed from the main Plan, frozen commit, source diffs, pinned dependency records, fresh runtime reruns, and package receipts rather than relying on the work summary.
- Worktree: `D:/autostack/.wt/ag-002/ag-examples`
- Branch: `codex/plan-002-dev`
- Reviewed commit: `0216a6cedea12e6c927e5d471ba979483ca56848`
- Base: `df4e4f014a21bd7a7fe4a847b183bc551b328e1d`

## Revision and scope

The implementation tree is clean at the reviewed commit. The repair diff from `5b3f4b9a0f7008a7beecf2a9dcf0993563ce5aae` changes only `checks/g09/gallery_runtime.rs`, the generated G09 acceptance, `tools/gallery.py` required-oracle names, and the G09 package-oracle count logic. It adds no engine, SDK, language, UI, or product-asset changes. The frozen runner remains `c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4`; PLAN-004 content `0ee5ad0747ec3bb67e1288401fcc31daf3901c6e`, identity repair `0261ae9dacf786beb6dceb630be6af267f242625`, fresh consumer identity `f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb`, PLAN-001 delivery `cb4e23cfb3840f2fa9e822b19cf474b7d8a309be`, and auto-lang Spec baseline `dc28204370eded3aad203ef4f53a8c3dc89c4126` are unchanged.

The five existing auto-lang Spec inputs listed in review r1 remain byte-identical to that baseline. The proposed SD-01 remains a new Gallery-consumer document at `docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md`; the target is absent, `GOAL-008` exists, and the Plan/frozen delta correctly leaves `supersedes_spec_components` empty. The repair changes test evidence, not the proposed product or Spec semantics. Canonical publication and Gallery index/overview updates remain merge-owned.

## Acceptance map

| ID | Result | Evidence |
|---|---|---|
| AC-01 | pass | Reuse verified PLAN-004 consumer identity, SDK closure, exact runner, T-02 public-selector/scene/price probes; dependency hashes are unchanged. |
| AC-02 | pass | `gallery validate --all` passes from fresh G09 runs: 10 IDs, 18 subentries, four locks; strict acceptance binds the two entries, source hashes, runner, and both complete licenses. Old examples and the three existing locks have no diff. |
| AC-03 | pass | Fresh actual Auto/GPU atlas path is 9/9 in no-write, check-only, and both package locations; the previously reviewed frame/flip/alpha/layer/alt controls remain present. |
| AC-04 | pass | Fresh character path covers idle, run-a/run-b, left-run, left-idle, jump, fall, and landing with five GPU pixels per pose compared to independently decoded PNG expectations; state/position/camera checks remain coupled to the same accepted ticks. |
| AC-05 | pass | Re-ran the targeted offline package gate on the repaired ZIP. A and B each pass 18/18; source and license maps match shipped acceptance; PNG, license, and selected-lock tampering are refused and exact-byte restoration is accepted. |
| AC-06 | pass | Reconstructed full AC/V/S map, reviewed the frozen SD-01 proposal and source bindings, and found no remaining in-contract finding. Limitation: same implementation thread/session, explicitly disclosed above. |

V-01/02/04/05 retain the unaffected evidence from review r1 and were also exercised where the repair replay overlapped them. V-03 is now closed by fresh image observations and the counterexamples below. Full Gallery/AG regression remains the Plan's later milestone, not this G09 review gate.

## Replayed checks and counterexamples

- Fresh accepted control: `python tools/verify_g09.py --no-write` exit 0; 18/18 (atlas 9, character 9), 16 source hashes and two license hashes. Receipt SHA-256 `da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7`.
- Shipped-product check: `python tools/verify_g09.py --check-only` exit 0; the fresh receipt exactly matches acceptance. Receipt SHA-256 is the same `da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7`; acceptance SHA-256 `fd1bd9e9d38c2b4f3a9d9d27f5ac6bbb1fbfb74369e62175091dbe168c7e5315`.
- Stale capture: the previous idle GPU sample reused at the run-a marker reports `matches=false`; the wrong-run-pose-on-jump mutation reports `matches-jump=false` in the accepted harness receipt.
- Left/right reversed control: in isolated copy `D:/autostack/plan-artifacts/ag-examples/plan-002/review-t07-reverse-control-r2`, the Auto facing assignments were reversed and the mutated source hash was pinned into that disposable copy's acceptance. `gallery validate --all` accepted the internally consistent copy; `verify_g09.py --no-write` then exited 1 at `character_idle_run_left_right` with right movement reporting `flip=true` and left movement `flip=false`. Failure receipt SHA-256 `3194c6cad33dcd2c74674260f50028401d705881dc091dd69c4137295e18b8a3`. The accepted control above passed.
- Package gate: `python tools/verify_packages.py --only g09 ...` exit 0; A and B each have 18/18 named oracles with source/license hashes matching acceptance. A receipt SHA-256 `7ede11dc4828aa449280ba9dc803cb90f1ca9fa4713497b8ee5c20c999d69ed6`; B receipt SHA-256 `883e90acb3b3a83dc0d4cbc18de3a5da82d89e16ae28c0453072d41988e5d1fb`. Summary: `ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS`.
- Current ZIP: 31 files, 75,978 bytes, SHA-256 `a6a0cc2b2a718bc5b16bb38e197579ef3f576c2190af7cfc9ab33a34057a2d12`.
- `rustfmt --check --edition 2021` reports formatting diffs for this harness and the existing G11 harness; the repository has no rustfmt configuration or formatter gate, and the G09 file already had the same compact style before this repair. Captured compiler warnings are from the pinned upstream `auto-lang-core` dependency (146 warnings); no dependency files changed, and the acceptance harness itself compiled without a reported warning. These existing diagnostics are recorded, not treated as repair regressions.

## Verdict and remaining gates

Finding F-PLAN-002-R1-01 is closed. No new findings. T-07 final review passes for commit `0216a6cedea12e6c927e5d471ba979483ca56848`. T-08 merge-owned frozen gates/landing, T-09 canonical Spec plus derived ledger/index updates, and T-10 clean guard/worktree cleanup remain pending. Preserve unrelated dirty documentation in the auto-lang main checkout; relevant Spec inputs were verified unchanged.
