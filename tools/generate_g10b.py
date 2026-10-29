"""Generate the Gallery project from fixed, local original assets (no network)."""
import argparse
import hashlib
import json
from pathlib import Path

MODEL = '7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1'
IMAGE = '106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3'


def generate(consumer, root):
    fixture = consumer / 'autographics-auto-driver/samples/node_animation'
    item = root / 'examples/g10-textured-models'
    dest = item / 'animation'
    dest.mkdir(exist_ok=True)
    raw = (fixture / 'assets' / (MODEL + '.glb')).read_bytes()
    image = (fixture / 'assets' / (IMAGE + '.png')).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == MODEL and len(raw) == 87624
    assert hashlib.sha256(image).hexdigest() == IMAGE and len(image) == 10108
    doc = json.loads((fixture / 'scene.agscene').read_text())
    doc['document_id'] = 'gallery-g10-node-animation'
    code = (fixture / 'main.at').read_text().replace(
        '// PLAN-006 engine fixture: original Kenney node clips, no skin or Rust gameplay.',
        '// Gallery G10: original Kenney four clips, Auto input, phase and visual facing.')
    # Original static clip is the initial visible comparison; normal updates
    # select natural idle/walk/jump from actual action input.
    code = code.replace('ok=ag_visual_pose(0,1,1,0.0,1,0.0)',
                        'ok=ag_visual_pose(0,1,0,0.0,1,0.0)')
    alt = code.replace('phase=phase+dt', 'phase=phase+dt*2.0')
    assert alt != code
    digest = hashlib.sha256(code.encode()).hexdigest()
    doc['behavior']['source'] = dict(format='auto-source', sha256=digest, byte_length=len(code.encode()))
    files = {'main.at': code.encode(), 'main-alt.at': alt.encode(),
             'scene.agscene': (json.dumps(doc, indent=2) + '\n').encode(),
             'assets/' + MODEL + '.glb': raw, 'assets/' + IMAGE + '.png': image,
             'scripts/' + digest + '.at': code.encode()}
    for rel, data in files.items():
        path = dest / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    # Match the existing license format, retaining the complete notices.
    notice = (root / ('licenses/' + IMAGE + '.LICENSE')).read_text()
    prefix = notice.index('Complete upstream attribution')
    license_text = ('Kenney (www.kenney.nl), CC0 1.0 Universal\n'
        'Source: https://github.com/kenneyNL/Starter-Kit-3D-Platformer\n'
        'Commit: 3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0\n'
        'Blob path: models/character.glb\nOriginal SHA256: ' + MODEL + '\n'
        'Original bytes: 87624\nModel dependencies: Textures/colormap.png\n'
        'Original four node-animation clips are preserved without conversion.\n'
        'The model/image license is CC0; the repository code LICENSE.md is MIT.\n' + notice[prefix:])
    (root / ('licenses/' + MODEL + '.LICENSE')).write_text(license_text, encoding='utf-8', newline='\n')
    print('Generated original four-clip Gallery project and full attribution')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--consumer', type=Path, required=True)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    a = p.parse_args()
    generate(a.consumer, a.root)
