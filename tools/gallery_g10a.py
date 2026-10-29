"""G10a bounded model-closure validation, separate from legacy/sprite rules."""
import hashlib
import json
import struct

LOCK='engine-locks/auto-ui-005.json'
COMMIT='351919c76b4ef1d940fc7b8120254e321c41cba2'
IDENTITY='1e0aa531dd3ee2c966c4155059d4edd7858f495cc549bc3703879dc6c8f5efbb'
RUNNER='844181264efe57684ede24e0eefc9b78cf5401922720be9179e0725c19e6dd4c'
ORACLES={'originals_gpu_and_image_sensitive','uv_sampling_material_cpu_gpu','uv_texture_negative_controls','double_sided_and_depth','auto_main_alt_and_frozen_control','pause_step_stop_fresh_run','same_root_other_closure','failure_last_good_recovery','save_close_reopen_run'}
SLUG='g10-textured-models'
def sha(b):return hashlib.sha256(b).hexdigest()
def sources(g,item):
    return {p.relative_to(item).as_posix():g.sha256_file(p) for p in g.iter_files(item)}
def validate(g,root,item,ex,lock):
    def require(ok,msg):
        if not ok:raise g.GalleryError('g10: '+msg)
    current=ex['engine']['lock']=='engine-locks/auto-ui-006.json'
    if current:
        import gallery_g10b as pin
    else:
        import gallery_g10a as pin
    require(ex['engine']['lock']==pin.LOCK and ex['slug']==SLUG and ex['capabilities']==['C10'] and ex['category']=='public-auto','declaration drift')
    expected=g.load_json(root/pin.LOCK,'G10 lock')
    require(lock==expected,'selected lock mismatch')
    require(lock['engine']['commit']==pin.COMMIT and lock['engine'].get('delivery_commit')==pin.COMMIT and lock['runner']['sha256']==pin.RUNNER and lock['identity']==dict(manifest='research/plan006-identity.json' if current else 'research/plan005-identity.json',sha256=pin.IDENTITY,files=1477 if current else 1456),'G10 fixed delivery lock pin mismatch')
    engine=lock['engine']
    require(engine.get('sdk_pin')=='7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467' and engine.get('sdk_files')==681 and engine.get('sdk_local_packages')==17 and engine.get('dependency_closure_packages')==479 and engine.get('dependency_path_edges')==29 and engine.get('workspace_locks')=={'autographics-auto-driver/Cargo.lock':'47176cc00bbfd7ea53bab4cf09fc1310bf687ff0','autographics-prototype/Cargo.lock':'bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6'},'SDK or dependency lock mismatch')
    require([s['id'] for s in ex['subentries']]==(['g10/textures','g10/animation'] if current else ['g10/textures']),'exact G10 entry set required')
    sub=ex['subentries'][0]
    require(sub['id']=='g10/textures' and sub['project']=='textures' and sub['scene']=='textures/scene.agscene' and sub.get('behavior')==dict(script='textures/main.at',api='v1') and sub['status'] in g.VALID_STATUS,'entry or public v1 binding drift')
    if not current:require('G10b' in sub.get('notes','') and 'pending' in sub['notes'] and 'pending' in ex['title'],'partial G10 status missing')
    project=item/'textures'
    def read(rel,digest=None,length=None):
        p=g.check_relative(item,rel,'g10 resource')
        require(g.is_regular_beneath(p,item),'missing or nonregular resource: '+rel)
        data=p.read_bytes()
        if digest is not None:require(sha(data)==digest,'resource hash mismatch: '+rel)
        if length is not None:require(len(data)==length,'resource length mismatch: '+rel)
        return data
    doc=json.loads(read(sub['scene']))
    require(doc.get('schema')=='autographics.scene/6' and doc.get('behavior') is None,'scene6 / external Auto required')
    read('textures/main.at');read('textures/main-alt.at');read('sources/generate.py')
    assets=doc.get('assets',[]);require(len(assets)==4,'four model roots required')
    manifest=json.loads(read('textures/asset-manifest.json'));require(manifest.get('assets')==assets,'manifest closure mapping drift')
    raw={};licenses=set();keys=set()
    for a in assets:
        require(set(a)=={'format','sha256','byte_length','name','closure'} and a['format']=='glb','model asset fields')
        b=read('textures/assets/'+a['sha256']+'.glb',a['sha256'],a['byte_length']);raw[a['sha256']]=b
        require(len(b)<=8*1024*1024 and b[:4]==b'glTF' and struct.unpack_from('<I',b,4)[0]==2 and struct.unpack_from('<I',b,8)[0]==len(b),'GLB header/limit')
        n=struct.unpack_from('<I',b,12)[0];require(n<=1024*1024 and b[16:20]==b'JSON','GLB JSON bound')
        try:j=json.loads(b[20:20+n])
        except (ValueError,UnicodeError) as e:raise g.GalleryError('g10: invalid GLB JSON')from e
        c=a['closure'];require(set(c)=={'id','images'} and len(c['images'])==1,'closure shape')
        e=c['images'][0];require(set(e)=={'source','sha256','byte_length','width','height'},'dependency edge fields')
        require([v.get('uri')for v in j.get('images',[])]==[e['source'][4:]] and e['source'].startswith('uri:'),'closure edge differs from original GLB URI')
        g.check_relative(project,e['source'][4:],'g10 image URI')
        image=read('textures/assets/'+e['sha256']+'.png',e['sha256'],e['byte_length']);raw[e['sha256']]=image
        png=g.inspect_png(image,'g10 model dependency')
        require((png['width'],png['height'])==(e['width'],e['height']),'dependency dimensions mismatch')
        ordered={k:e[k]for k in ['source','sha256','byte_length','width','height']}
        want=sha(json.dumps(['autographics.textured/1',a['sha256'],len(b),[ordered]],separators=(',',':')).encode())
        require(c['id']==want,'closure id mismatch');keys.add('closure:'+want)
        licenses.update([a['sha256'],e['sha256']])
    require({o.get('resource')for o in doc['objects']}==keys and len(doc['objects'])==4,'object closure binding')
    alt=manifest['alt_png'];data=read('textures/'+alt['path'],alt['sha256'],alt['byte_length']);g.inspect_png(data,'g10 alternate PNG');raw[alt['sha256']]=data;licenses.add(alt['sha256'])
    require(len(raw)==manifest['raw_identities']==7 and sum(map(len,raw.values()))==manifest['raw_bytes'] and sum(map(len,raw.values()))<=1024*1024,'runtime union size/identity manifest')
    actual={p.stem for p in (project/'assets').iterdir()if p.is_file()}
    require(actual==set(raw)-{alt['sha256']},'unlisted runtime resource')
    fixed={'platform':'78c5ed4da30c5a97f0747a54248bc9de05ba1b3fb6b94be527dd48599f5ef44c','coin':'a3fb8f779a6af1cd75e5a02da77a87546ca8a59f6fe52f79f25179c4a68fd0e5','flag':'0ba84ff43f0fea0a9f0b080cfa1be54ebda36c8c35174d1ac2553ae6da9f65ae'}
    require({a['name']:a['sha256']for a in assets if a['name'] in {n+'.glb'for n in fixed}}=={n+'.glb':v for n,v in fixed.items()},'fixed original identity drift')
    for name,digest in fixed.items():read('sources/kenney/models/'+name+'.glb',digest)
    read('sources/kenney/models/Textures/colormap.png','106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3')
    # Full upstream notices are source-bound by the exact acceptance source set.
    for name in ['README.md','LICENSE.md']:read('sources/kenney/'+name)
    expected_licenses={'licenses/'+digest+'.LICENSE'for digest in licenses}
    if current:expected_licenses.add('licenses/'+pin.MODEL+'.LICENSE')
    require(set(ex['license_sources'])==expected_licenses,'license_sources must exactly cover runtime union')
    for rel,want in ex['license_sources'].items():
        p=g.check_root_relative(root,rel,'g10 license source');require(g.is_regular_beneath(p,root)and g.sha256_file(p)==want,'license source hash mismatch: '+rel)
    if any(entry['status']=='ready' for entry in ex['subentries']):
        acc=g.load_json(root/'previews'/SLUG/'acceptance.json','G10 acceptance')
        require(acc.get('schema')=='ag-examples.acceptance/1'and acc.get('engine_runner_sha256')==pin.RUNNER and acc.get('license_sources')==ex['license_sources'],'acceptance identity drift')
        require(set(acc.get('subentries',{}))==({'g10/textures','g10/animation'} if current else {'g10/textures'}),'acceptance entry set')
    if sub['status']=='ready':
        r=acc['subentries']['g10/textures'];rows=r.get('oracles',[]);names=[v.get('name')for v in rows]
        require(r.get('passed')is True and len(names)==len(set(names))and set(names)==ORACLES and all(v.get('passed')is True for v in rows),'exact oracle coverage missing/duplicate/failed')
        require(r.get('sources')==sources(g,item),'acceptance source drift or incomplete source set')
