# PLAN-002 T-01 baseline evidence

Date: 2026-10-29 (Asia/Shanghai)

## Repositories and delivery inputs

- ag-examples master: `df4e4f014a21bd7a7fe4a847b183bc551b328e1d`; clean at preflight.
- PLAN-001 delivery `cb4e23cfb3840f2fa9e822b19cf474b7d8a309be` is an ancestor of ag-examples master; its archived receipt records ledger, archive, and cleanup completion.
- auto-ui master: `a226962eae3caf319ebe3e1a2b91ed380eab40cb`.
- auto-ui PLAN-004 delivery: `e0fce13810f9e1af28182950d62cfce8722aa30a`, an ancestor of master. Final review passed at `0e6e361`; the archived merge record reports delivery/ledger/archive pass and the cleaned worktree. `git diff --quiet e0fce13810f9e1af28182950d62cfce8722aa30a HEAD -- experimental` exited 0; the delivered subtree has no local changes.
- The PLAN-004 final review records a 1432-file identity, frozen SDK closure of 681 files/17 local packages, both Cargo locks, and a fresh consumer with 17 tests plus the identity gate passing. The old consumer export and runner were removed during the recorded cleanup; T-02 must create a fresh isolated consumer and bind its actual runner SHA.
- auto-lang master observed at `dc2820437` (PLAN-004 Spec/ledger delivery).
- One PLAN-002 implementation tree exists: `D:/autostack/.wt/ag-002/ag-examples`, branch `codex/plan-002-dev`, base `df4e4f014a21bd7a7fe4a847b183bc551b328e1d`, clean.

## Existing locks and content baseline

| File | SHA-256 |
|---|---|
| `engine-lock.json` | `73e8d724be33047207585e8b09de0fb9526c68466d4d86024d0886416bf28754` |
| `engine-locks/auto-ui-002.json` | `99d92326a01594270d79b91da927df966bd67afa006a63cfc22dddf05c7591c6` |
| `engine-locks/plan875.json` | `3b667d525f9c723a82cb607c42916a4808c17d06cb3e5a223b3dc7887dd4e55f` |
| `catalog/index.json` | `52113e30d407c6540a654937faae4c609b5c9a82dd0ab107062bbef32aa9ccd6` |
| `previews/g11-runtime-objects/acceptance.json` | `2e692f3faaaf2491a97827a0bbe19d5d5f02eb805a698db3aa0259192817c272` |
| `examples/g11-runtime-objects/example.json` | `62d18b3c331db28ffb6e68caccacc00e7d42b5f3d76fdc605a0f715467d99d10` |
| `examples/g11-runtime-objects/README.md` | `4e02ac1695321ac84f24230495e166a43691f677575c106cc4b5abc7a5ccf733` |
| `examples/g11-runtime-objects/2d/main-alt.at` | `947b1e0dd7ff1df3985c526d52ca4082a5c7fa15fdfc66acb4a1f207c02d115a` |
| `examples/g11-runtime-objects/2d/main.at` | `a1b4c80ecb2043a8fbc71a4b7ddb715be90cd0bc168601f46f9f944b25f4ca11` |
| `examples/g11-runtime-objects/2d/scene.agscene` | `4968e39846f5869bc277e6e1c0f5069b1132733a265a1b1ada3cb0ff7edc5daf` |
| `examples/g11-runtime-objects/3d/main-alt.at` | `e5ea5c4cec89554028bfca677b71b06ed246ccfc561c8c3a1adfacfed1f3abc3` |
| `examples/g11-runtime-objects/3d/main.at` | `83a210e0802255db93fed64e4b966c690153297a4bdffd5b65520b73df52f75d` |
| `examples/g11-runtime-objects/3d/scene.agscene` | `a397079839ffc5d621be30d0a8d7c2a685d82e94fa2943340ad87242b02776fa` |

Catalog counts are 9 logical IDs and 16 subentries. No source, lock, catalog, or acceptance files were changed during T-01.
