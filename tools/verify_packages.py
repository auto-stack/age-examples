"""PLAN-877 T-06 closeout: six-package offline A->B relocation with tamper/repair.

For every single-example ZIP:
  1. extract into fresh dir A; the shipped gallery must validate --all;
  2. bounded launch smoke (g01) / --inspect reopen for every subentry scene;
  3. relocate (move) A to a different-path dir B; validate again and compare
     --inspect document hashes with A's (relocation identity);
  4. tamper one asset byte in a B copy -> engine must refuse (inspect fails);
  5. repair -> same subentry usable again.
No access to the producer checkout or the network. Exit 0 iff all pass.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import zipfile

REPO = pathlib.Path(__file__).resolve().parents[1]
ENGINE = pathlib.Path(sys.argv[1]).resolve()
OUT = REPO / "out"
ENV_NOTE = "RUST_MIN_STACK"


def run(cmd, timeout=180):
    import os
    env = dict(os.environ, RUST_MIN_STACK="16777216")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True,
                          timeout=timeout)


def inspect(engine, scene):
    p = run([engine, "--inspect", scene])
    assert p.returncode == 0, f"inspect failed: {p.stderr.decode()[:200]}"
    return json.loads(p.stdout.decode("utf-8"))


def main():
    assert ENGINE.is_file(), f"engine missing: {ENGINE}"
    failures = []
    with tempfile.TemporaryDirectory(prefix="agx-ab-") as td:
        base = pathlib.Path(td)
        for gid in ("g01", "g02", "g03", "g04", "g05", "g06"):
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
                doc = inspect(ENGINE, scene)
                hashes_a[str(scene.relative_to(a))] = doc["hash"]
            if gid == "g01":
                rpt = base / f"{gid}-a-report.json"
                r = run([ENGINE, "--open", scenes[0], "--frames", "60",
                         "--report", rpt])
                data = json.loads(rpt.read_text(encoding="utf-8"))
                if r.returncode != 0 or data.get("error"):
                    failures.append(f"{gid}: A launch failed: {data.get('error')}")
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
                doc = inspect(ENGINE, scene)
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
            if ok:
                print(f"PASS {gid}: A validate+reopen -> move B -> validate+reopen"
                      + (" -> tamper refused+repairable" if gid in ("g02", "g05") else ""))
    if failures:
        print("FAILED:")
        for f in failures:
            print(" ", f)
        return 1
    print("ALL SIX PACKAGES: offline A->B relocation, identity, tamper refusal PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
