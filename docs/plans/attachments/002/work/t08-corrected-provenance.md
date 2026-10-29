# PLAN-002 corrected R4/T-08 provenance (local working receipt)

Independent R4 outcome: PASS with no remaining findings. The implementation, tests, corrected archive provenance, Spec delta, ledger receipt and supporting evidence are bound to d1b4f9b. Code and documentation fast-forward landing, cleanup, and the due auto-lang batch regression remain pending.

## Superseded evidence

Earlier review r2, independent audit r3, and first T-08 gate refer to commit 0216a6c and engine lock delivery 0ee5ad0. A cross-check found that 0ee5ad0 is auto-ui PLAN-002, not PLAN-004. Those records remain in the archived Plan as historical evidence and are superseded for final delivery.

Actual auto-ui PLAN-004 delivery: e0fce13810f9e1af28182950d62cfce8722aa30a.
Identity-fix auto-ui master: 0261ae9dacf786beb6dceb630be6af267f242625.
Corrected ag-examples candidate: d1b4f9baf6f83575af4c669efa9b17f507d9003d.
The corrected lock, gallery validator, and wrong-delivery negative test bind those revisions.

## Fresh verification on d1b4f9b

- python -m unittest discover -s tests -p test_gallery.py: exit 0, 60 run, 59 passed, 1 existing skip. Full output: D:/autostack/plan-artifacts/ag-examples/plan-002/merge-r1/unittest-d1b4-rerun.log; SHA-256 8cbadfe5e3ab4538734093ab7ed773c72ff79bfc9969e08e7bd85caf392b030c.
- python tools/gallery.py validate --all: pass, 10 logical IDs / 18 entries / 4 locks.
- verify_g09.py --no-write and --check-only: pass, 18/18; receipt SHA-256 da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7; acceptance SHA-256 fd1bd9e9d38c2b4f3a9d9d27f5ac6bbb1fbfb74369e62175091dbe168c7e5315.
- Package A/B: both pass 18/18; PNG/license/selected-lock tampering refused, exact restoration accepted. A receipt SHA-256 971f7088387097ee9ee5c65d209b1adc74d24bc1f9d85eefda2189763841100e; B receipt SHA-256 b9b042be9568b5d4e4adb77b20baaae20ed43fe0c48e7b753890c38e522421c5.
- Final G09 ZIP: 31 files / 75,997 bytes, SHA-256 66858a09c6fa85978f51feddcbf15c571aa664a47db9ac5a5e507a329bdd86de. Independent R4 audit additionally matched all 18 embedded product/license hashes and acceptance maps/counts.
- Consumer identity: 1,431 items, SHA-256 f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb; SDK 681 files; closure 479 packages / 29 local path edges / zero forbidden dependencies. Runner SHA-256 c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4.

## Derived ledger

Guarded offline projection, no store writer reachable. Exact v137 backup SHA-256 3445bd068672f4fb101824c99b0db44ebbc7ccfd6903f030f6b932d63ca21212; v138 final ledger SHA-256 after the R4 verdict projection 2893511f5816bba1e3c06b19c83cbe16c41e9ac31e7c490c7c85daf113f5f359. Scope guard removes only the four PLAN-002 items and restores v137, matching the backup.

Independent R4 verdict: PASS; findings: none. Review was read-only and checked the fresh evidence; GPU/package gates were not rerun by the reviewer.