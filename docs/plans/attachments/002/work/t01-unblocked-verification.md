# PLAN-002 T-01 resumed consumer verification

Date: 2026-10-29 (Asia/Shanghai)

## Upstream identity repair

- auto-ui master is `0261ae9dacf786beb6dceb630be6af267f242625`; the repair commit is an ancestor of master.
- Original delivered consumer: `D:/autostack/auto-ui/experimental/autographics-auto-driver`.
- `python tools/verify_plan004.py --controls`: exit 0. The 1431-entry identity passed; edits, deletion, arbitrary unlisted files, and wrong pins were rejected; PID-named probe output was ignored.
- `python tools/verify_source.py`: exit 0. Output: PLAN-004 source/asset identity 1431 hashes; pinned SDK 681 files / 17 local packages; metadata closure 479 packages / 29 local path edges / forbidden 0.
- Source manifest file SHA-256: `e95648b3081d89ec3fe2cddbcdbf290ba2834160e5bde6f96569cc7a8c3c61a2`.

## Frozen PLAN-002 consumer

- Fresh consumer: `D:/autostack/plan-artifacts/ag-examples/plan-002/consumer-plan008-r2/experimental/autographics-auto-driver`.
- `python tools/verify_source.py`: exit 0, with the same 1431 / 681 / 479 / 29 / forbidden=0 results.
- Consumer identity file SHA-256: `f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb`.
- Parsed `files` maps in the original source and consumer identity manifests compare equal. Their raw JSON file hashes differ (`e956…` vs `f595…`), so this receipt binds the consumer's own verified identity and records that serialization difference rather than claiming byte equality.
- This T-01 freeze validates source identity only. T-02 still must build and bind the actual runner SHA in its own isolated target, then prove the required public Auto/GPU path and budget.

No auto-ui source files were modified by the resumed T-01 verification. The independent review limitation for PLAN-008 remains as stated in its receipt.
