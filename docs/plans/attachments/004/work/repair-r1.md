# AG-004 RF-01 closure, repair cycle 1

Baseline79505098a295b1178b9da6bda690983a602d3730; same authoritative tree and
branch. Independent R1 /root/ag004_final_review found a real strict Ready
gap, not a source/engine/animation defect. Plan r1/scope/AC/budget unchanged.

| Finding | Invariant and affected paths | Fix and permanent regression | Current result / gap |
|---|---|---|---|
| RF-01 P1, AC02/05 T04/06 | Any Ready entry requires common schema/runner/license/exact entry set; each Ready entry requires its own exact oracle/source set. Both/mixed/research states, ordinary validator and two standalone check-only consumers share the invariant. | gallery_g10a checks common proof whenever any entry Ready; retains separate textures row checks, while gallery_g10b retains animation row checks. Both verifiers preflight shipped proof before Cargo and use selected fixed005/006 validator for any Ready entry at exit. Coordinator rollback unchanged. Permanent test_each_ready_state_requires_common_identity_and_own_exact_proof covers four states, common identity siblings, missing/extra entries, own oracle/source mutations and legitimate non-ready rows. | Pre-fix new permanent case fails5 subcases; post-fix full affected class13/13 passes. Reviewer original24-state replay all expected; both standalone verifiers reject each bad mixed Ready proof (4 calls, nonzero before Cargo), restored respective mixed Ready sources run actual9/8 oracles successfully with the non-ready entry legitimately empty. Fixed ZIP embedded ordinary validator24 expected outcomes and exact restoration. No remaining implementation gap. Independent R2 and merge gates pending. |

Evidence base D:/autostack/plan-artifacts/ag-examples/plan-004.
Raw R1 inputs/status_audit.py and check-only-gap remain unchanged under review-r1.
repair-r1/replay.py reconstructs those status cases and actual check-only calls;
package-controls.py invokes the embedded fixed archive's ordinary CLI, not a
patched import. repair-r1/g10.zip has55 members/54manifest members, SHA256
e7428355adaf6411d53d27bf6cffefab0c048200fcecdab192ac53975835a99b.
Every member hash and current checkout equality is verified. Compared with
pre-repair delivery, exactly gallery_g10a.py, verify_g10a.py, verify_g10b.py and
tests/test_gallery.py changed. All project/resource/engine/SDK/harness/source
bindings and coordinator bytes unchanged; existing A/B/repaired actual runtime
and GPU/physics/owner proofs remain applicable. The embedded fixed ZIP's new
refusal paths are independently exercised by24 direct CLI controls; no repeat
of full AG/006/owner/CPU matrices is justified by these admission-only changes.

SHA256 anchors:

- repair-r1-red.log:78b256e5380206f77e1797f4a0b69850b33f1883bb1681599b5de155c39be9ed
- repair-r1-structural.log:3c5fec9eedcdaba3a6a23eb8bc3093b91cf1f0b8b5d1e82b0718387e8980a486
- repair-r1/status-replay.json:62d4eb95b580801e60f4de96492b0e3a1f98efb907b5ed9d130b70555cc6e8ff
- repair-r1/cli-replay.json:19d7103f6d4461740458f21815be7947d9c55b7df517650ee9a76066f55d9afe
- repair-r1/package-controls.json:707cfcf794089966ec70085f45b1be057e7bbe21d2ff180e814176dbb28e9017
- repair-r1/archive-audit.json:f36bb26eb7854875527244266397015a4895116a3e0aa8ca3f62f46b2c7865e7

py_compile/diff check pass. No new Cargo/harness/engine source or warnings.
Work-owned AC01..05 complete; open findings/coverage gaps/contract decisions
empty after RF01 closure. Unchanged SD01 hash5b306a2d... remains proposed,
canonical/ledger untouched. T07 independent affected R2 and T08 frozen
targeted gate/reuse audit remain pending before any merge.
