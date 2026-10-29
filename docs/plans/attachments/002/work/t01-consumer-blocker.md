# PLAN-002 T-01 consumer gate failure

Date: 2026-10-29 (Asia/Shanghai)

Command, from `D:/autostack/auto-ui/experimental/autographics-auto-driver`:

```text
python tools/verify_source.py
exit: 1
AssertionError: missing/outside source: autographics-auto-driver/research/authoring-native-7624.agscene
```

The failing verifier is `tools/verify_plan004.py`; it validates all 1432 entries in `research/plan004-identity.json`, not only its shorter `REQUIRED` list. The absent entry is bound to SHA-256 `18ef9a0ee6ea4fa38a37840e4a5d3d4d58579a5268d17b0dde18caa44287cd54`.

Read-only corroboration:

- `git ls-tree -r --name-only e0fce13810f9e1af28182950d62cfce8722aa30a -- experimental/autographics-auto-driver/research` lists `plan004-identity.json` and `source-lock.json`, but not the missing fixture.
- `rg --files --hidden D:\autostack | rg '(^|[\\/])authoring-native-7624\.agscene$'` returned no paths.
- The delivered subtree at e0fce138 is byte-identical to current auto-ui master in `experimental/**`, and that subtree has no local modifications.

Impact: a fresh PLAN-004 source/consumer verification cannot pass from the delivered tree. T-01 is incomplete; PLAN-002 T-02 depends on the verified consumer, so no runner was built and no implementation checks were run. Unblock by restoring the byte-exact fixture into a corrected public delivery or revising/regenerating PLAN-004's source identity and consumer evidence under its owner, then rerun `python tools/verify_source.py` successfully. No upstream files were modified by PLAN-002.
