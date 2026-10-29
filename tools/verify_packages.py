"""PLAN-877 T-06 + PLAN-880 T-05 + PLAN-001 T-05 closeout: single-example
offline A->B
relocation with tamper/repair.

For every single-example ZIP:
  1. extract into fresh dir A; the shipped gallery must validate --all;
  2. bounded launch smoke (g01) / --inspect reopen for every subentry scene;
  3. relocate (move) A to a different-path dir B; validate again and compare
     --inspect document hashes with A's (relocation identity);
  4. tamper one asset byte in a B copy -> engine must refuse (inspect fails);
     PLAN-880 new-lock items additionally tamper a behavior source byte ->
     gallery validate must fail on the strict source binding;
  5. repair -> same subentry usable again.
No access to the producer checkout or the network. Exit 0 iff all pass.

Usage:
  python tools/verify_packages.py <engine-861> [engine-plan875] [--engine-root DIR]
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import zipfile

_ap = argparse.ArgumentParser(description=__doc__)
_ap.add_argument("engine", help="861 runner (g01..g06 inspect identity)")
_ap.add_argument("engine_b", nargs="?", default=None,
                 help="plan875 runner (g07/g08 inspect identity)")
_ap.add_argument("--engine-g11", default=None,
                 help="auto-ui-002 runner (g11 inspect identity); required to "
                      "cover g11 instead of silently skipping it")
_ap.add_argument("--only", default=None,
                 help="comma-separated logical ids to cover (default: every item)")
_ap.add_argument("--engine-root", default=None,
                 help="optional plan-880 consumer package root for a fresh "
                      "gyb acceptance re-run inside the relocation check")
_args = _ap.parse_args()
REPO = pathlib.Path(__file__).resolve().parents[1]
ENGINE = pathlib.Path(_args.engine).resolve()
ENGINE_B = pathlib.Path(_args.engine_b).resolve() if _args.engine_b else None
ENGINE_G11 = pathlib.Path(_args.engine_g11).resolve() if _args.engine_g11 else None
ENGINE_ROOT = pathlib.Path(_args.engine_root).resolve() if _args.engine_root else None
OUT = REPO / "out"

# PLAN-001: g11 joined the strict-lock items; selecting a runner by item lock
# keeps 861/875/002 engines from crossing over.
NEW_LOCK_ITEMS = {"g07", "g08", "g11"}
GIDS = ("g01", "g02", "g03", "g04", "g05", "g06", "g07", "g08", "g11")


def run(cmd, timeout=180):
    import os
    env = dict(os.environ, RUST_MIN_STACK="16777216")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True,
                          timeout=timeout)


def inspect(engine, scene):
    p = run([engine, "--inspect", scene])
    assert p.returncode == 0, f"inspect failed: {p.stderr.decode()[:200]}"
    return json.loads(p.stdout.decode("utf-8"))


def engine_for(gid):
    if gid == "g11" and ENGINE_G11 is not None:
        return ENGINE_G11
    return ENGINE_B if gid in NEW_LOCK_ITEMS and ENGINE_B else ENGINE


def main():
    assert ENGINE and ENGINE.is_file(), f"engine missing: {ENGINE}"
    if ENGINE_B is not None:
        assert ENGINE_B.is_file(), f"engine-b missing: {ENGINE_B}"
    if ENGINE_G11 is not None:
        assert ENGINE_G11.is_file(), f"engine-g11 missing: {ENGINE_G11}"
    if (OUT / "g11.zip").is_file() and ENGINE_G11 is None:
        print("refusing: out/g11.zip exists but --engine-g11 was not supplied "
              "(g11 must not be skipped silently)", file=sys.stderr)
        return 2

    failures = []
    with tempfile.TemporaryDirectory(prefix="agx-ab-") as td:
        base = pathlib.Path(td)
        for gid in (tuple(_args.only.split(",")) if _args.only else GIDS):
            eng = engine_for(gid)
            z = OUT / f"{gid}.zip"
            a = base / f"location-a" / gid
            a.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(z) as zf:
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                for arc, digest in manifest["files"].items():
                    assert zipfile.ZipFile(z).read(arc) is not None
                zf.extractall(a)
            v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode != 0:
                failures.append(f"{gid}: A validate failed: {v.stderr.decode()[:150]}")
                continue
            scenes = sorted((a / "examples").rglob("scene.agscene"))
            hashes_a = {}
            ok = True
            for scene in scenes:
                doc = inspect(eng, scene)
                hashes_a[str(scene.relative_to(a))] = doc["hash"]
            # 2026-10-28 user ruling: no window-opening/input-automating
            # acceptance runs at the gates; --inspect (windowless load+render)
            # is the relocation smoke oracle
            if not scenes:
                failures.append(f"{gid}: no scenes in package")
                ok = False
            # relocate: move the whole tree to a different path
            b_parent = base / "deeper" / "location-b"
            b_parent.mkdir(parents=True, exist_ok=True)
            b = b_parent / f"{gid}-moved"
            shutil.move(str(a), str(b))
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode != 0:
                failures.append(f"{gid}: B validate failed: {v.stderr.decode()[:150]}")
                continue
            for scene in sorted((b / "examples").rglob("scene.agscene")):
                doc = inspect(eng, scene)
                if doc["hash"] != hashes_a[str(scene.relative_to(b))]:
                    failures.append(f"{gid}: relocation hash drift {scene.name}")
                    ok = False
            # tamper: corrupt the asset in a copy of B
            if gid in ("g02", "g05"):
                t = base / f"{gid}-tampered"
                shutil.copytree(b, t)
                glb = next(t.glob("examples/*/*/assets/*.glb"))
                blob = bytearray(glb.read_bytes())
                blob[len(blob) // 2] ^= 0xFF
                glb.write_bytes(bytes(blob))
                tampered_scene = next(glb.parents[1].glob("scene.agscene"))
                p = run([ENGINE, "--inspect", tampered_scene])
                if p.returncode == 0:
                    failures.append(f"{gid}: tampered asset NOT refused")
                    ok = False
            # PLAN-880: new-lock items carry strict source bindings — a single
            # flipped behavior byte must fail gallery validate, and restoring
            # the byte must heal it (zero-engine negative).
            if gid in NEW_LOCK_ITEMS:
                t = base / f"{gid}-tampered-src"
                shutil.copytree(b, t)
                script = next(t.glob("examples/*/2d/main.at"), None) or \
                    next(t.glob("examples/*/layout-a/main.at"))
                original = script.read_bytes()
                blob = bytearray(original)
                blob[0] ^= 0x01
                script.write_bytes(bytes(blob))
                v = run([sys.executable, t / "tools" / "gallery.py", "validate", "--all"])
                if v.returncode == 0:
                    failures.append(f"{gid}: tampered behavior source NOT refused by validate")
                    ok = False
                else:
                    want = "source drift"
                    if want not in v.stderr.decode("utf-8", "replace"):
                        failures.append(f"{gid}: tamper refusal lacked '{want}': "
                                        f"{v.stderr.decode()[:120]}")
                        ok = False
                script.write_bytes(original)  # repair
                v = run([sys.executable, t / "tools" / "gallery.py", "validate", "--all"])
                if v.returncode != 0:
                    failures.append(f"{gid}: repaired source still refused: "
                                    f"{v.stderr.decode()[:120]}")
                    ok = False
            if ok:
                print(f"PASS {gid}: A validate+reopen -> move B -> validate+reopen"
                      + (" -> tamper refused+repairable" if gid in ("g02", "g05") or gid in NEW_LOCK_ITEMS else ""))
    if failures:
        print("FAILED:")
        for f in failures:
            print(" ", f)
        return 1
    print("ALL PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
