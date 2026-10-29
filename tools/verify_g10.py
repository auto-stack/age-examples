"""Freeze one current G10 acceptance only after both real runtime gates pass."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import gallery as g
import gallery_g10b as pin


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['engine-root', 'runner', 'out']:
        p.add_argument('--' + name, required=True)
    p.add_argument('--cargo-target')
    p.add_argument('--controls', action='store_true')
    a = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    proofs = []
    for entry, verifier in [('textures', 'verify_g10a.py'), ('animation', 'verify_g10b.py')]:
        cmd = [sys.executable, root / 'tools' / verifier, '--engine-root', a.engine_root,
               '--runner', a.runner, '--runner-sha', pin.RUNNER, '--out', out / entry, '--no-write']
        if a.cargo_target:
            cmd += ['--cargo-target', a.cargo_target]
        if a.controls and entry == 'animation':
            cmd += ['--controls']
        result = subprocess.run([str(x) for x in cmd], capture_output=True)
        (out / (entry + '.log')).write_bytes(result.stdout + result.stderr)
        if result.returncode:
            print(result.stderr.decode(errors='replace')[-2000:], file=sys.stderr)
            return 1
        proof = g.load_json(out / entry / 'receipt.json', 'current runtime proof')
        proofs.append(proof['acceptance'])
    combined = proofs[0]
    for proof in proofs[1:]:
        for key in ['schema', 'engine_runner_sha256', 'license_sources']:
            if proof[key] != combined[key]:
                raise g.GalleryError('G10 runtime proof identity mismatch')
        combined['subentries'].update(proof['subentries'])
    current = pin.sources(g, root / 'examples' / pin.SLUG)
    if any(row['sources'] != current for row in combined['subentries'].values()):
        raise g.GalleryError('G10 changed while freezing acceptance')
    path = root / 'previews' / pin.SLUG / 'acceptance.json'
    previous = path.read_bytes() if path.exists() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(combined, indent=1) + '\n', encoding='utf-8', newline='\n')
    try:
        g.load_examples(root, g.load_catalog(root))
    except Exception:
        if previous is None:
            path.unlink()
        else:
            path.write_bytes(previous)
        raise
    print('PASS current G10: 9 textures + 8 animation actual Auto/GPU oracles; exact combined acceptance')
    return 0


if __name__ == '__main__':
    sys.exit(main())
