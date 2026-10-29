"""Exact PLAN-006 item pins and original animation closure checks."""
import json
import struct
import gallery_g10a as textures

LOCK = 'engine-locks/auto-ui-006.json'
COMMIT = 'c681663e6ff392d70471abbec560e9d9daf12622'
IDENTITY = 'e2994efa1b1ee6d55f79de7bd194bf59c1745c41f60b6c8bbaac7a67197e7243'
RUNNER = '93bc1bf5c89989d185b9d660f95386b0ad6fe85675a4d94608f29596608f1720'
MODEL = '7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1'
IMAGE = '106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3'
SLUG = textures.SLUG
ORACLES = {'original_four_clips_source_gpu', 'phase_main_alt_frozen_control',
           'camera_relative_input_facing', 'pose_shadow_physics_independent',
           'pause_step_stop_fresh_run', 'stale_identity_last_good',
           'resource_union_budget', 'save_close_reopen_run'}
sources = textures.sources


def validate(g, root, item, ex, lock):
    def require(ok, message):
        if not ok:
            raise g.GalleryError('g10: ' + message)
    textures.validate(g, root, item, ex, lock)
    sub = ex['subentries'][1]
    require(sub == dict(id='g10/animation', project='animation', scene='animation/scene.agscene',
                       status=sub.get('status'), behavior=dict(script='animation/main.at', api='node-animation3d'),
                       notes='Original four clips; Auto phase and camera-relative facing. G12 pending.'),
            'animation public binding drift')
    require(sub['status'] in g.VALID_STATUS, 'animation status')
    project = item / 'animation'
    doc = g.load_json(project / 'scene.agscene', 'G10 animation scene')
    require(doc['schema'] == 'autographics.scene/6' and len(doc['assets']) == 1,
            'animation schema/asset set')
    a = doc['assets'][0]
    require(a['sha256'] == MODEL and a['byte_length'] == 87624 and a['format'] == 'glb',
            'original character identity')
    closure = a['closure']
    require(closure.get('node_animation') is True and len(closure['images']) == 1,
            'animated closure required')
    raw = (project / 'assets' / (MODEL + '.glb')).read_bytes()
    require(textures.sha(raw) == MODEL and len(raw) == 87624, 'original four-clip bytes drift')
    n = struct.unpack_from('<I', raw, 12)[0]
    original = json.loads(raw[20:20+n])
    require([v['name'] for v in original['animations']] == ['static', 'idle', 'walk', 'jump'],
            'original clip ordinals')
    require(len(original['nodes']) == 8 and not original.get('skins') and
            sum(len(v['channels']) for v in original['animations']) == 44, 'original track set')
    edge = closure['images'][0]
    require(edge == dict(source='uri:Textures/colormap.png', sha256=IMAGE, byte_length=10108,
                         width=512, height=512), 'original image edge')
    image = (project / 'assets' / (IMAGE + '.png')).read_bytes()
    require(textures.sha(image) == IMAGE and len(image) == 10108, 'original image bytes')
    expected = textures.sha(json.dumps(['autographics.node_animation3d/1', MODEL, len(raw), [edge]],
                                      separators=(',', ':')).encode())
    require(closure['id'] == expected and doc['objects'][0]['resource'] == 'closure:' + expected,
            'animated closure digest')
    code = (project / 'main.at').read_bytes()
    digest = textures.sha(code)
    require(doc['behavior'] == dict(api='autographics.node_animation3d/1',
        source=dict(format='auto-source', sha256=digest, byte_length=len(code)),
        actors=dict(two_d=None, three_d=1)), 'bound Auto source drift')
    require((project / 'scripts' / (digest + '.at')).read_bytes() == code, 'bound source bytes')
    require((project / 'main-alt.at').read_bytes() != code, 'alternate source missing')
    require({p.name for p in (project / 'assets').iterdir()} == {MODEL + '.glb', IMAGE + '.png'},
            'unlisted animation resource')
    manifest = g.load_json(item / 'textures/asset-manifest.json', 'G10 texture manifest')
    runtime = list((item / 'textures/assets').iterdir()) + list((project / 'assets').iterdir())
    runtime.append(item / 'textures' / manifest['alt_png']['path'])
    raw_union = {textures.sha(p.read_bytes()): p.stat().st_size for p in runtime}
    require(len(raw_union) == 8 and sum(raw_union.values()) <= 32 * 1024 * 1024,
            'full textures/animation/alternate raw residency union exceeds original budget')
    if sub['status'] == 'ready':
        acc = g.load_json(root / 'previews' / SLUG / 'acceptance.json', 'G10 acceptance')
        r = acc['subentries']['g10/animation']
        rows = r.get('oracles', [])
        names = [v.get('name') for v in rows]
        require(r.get('passed') is True and len(names) == len(ORACLES) and set(names) == ORACLES
                and all(v.get('passed') is True for v in rows), 'animation exact oracle set')
        require(r.get('sources') == sources(g, item), 'animation acceptance source drift')
