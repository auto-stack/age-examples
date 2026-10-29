"""Fresh G10b real Auto/GPU gate, fixed PLAN-006 consumer; no window/input automation."""
import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import gallery as g
import gallery_g10b as t

def run(cmd,**kw):return subprocess.run([str(x)for x in cmd],capture_output=True,**kw)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--engine-root',required=True);p.add_argument('--runner',required=True);p.add_argument('--runner-sha',required=True)
 p.add_argument('--examples-root',default=str(Path(__file__).resolve().parents[1]));p.add_argument('--out',required=True);p.add_argument('--harness-root',default=str(Path(__file__).resolve().parents[1]));p.add_argument('--cargo-target');p.add_argument('--controls',action='store_true')
 m=p.add_mutually_exclusive_group();m.add_argument('--no-write',action='store_true');m.add_argument('--check-only',action='store_true')
 a=p.parse_args();root=Path(a.examples_root).resolve();engine=Path(a.engine_root).resolve();driver=engine/'autographics-auto-driver';out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
 try:
  ex=g.load_json(root/'examples'/t.SLUG/'example.json','G10 item');pin=t;lock=g.load_engine_lock_at(root,pin.LOCK,'G10');item=root/'examples'/t.SLUG;structural=json.loads(json.dumps(ex));[sub.update(status='research') for sub in structural['subentries']];t.validate(g,root,item,structural,lock)
  if a.runner_sha!=pin.RUNNER or g.sha256_file(Path(a.runner))!=pin.RUNNER:raise ValueError('G10 runner identity mismatch')
  if g.sha256_file(driver/lock['identity']['manifest'])!=pin.IDENTITY:raise ValueError('G10 source identity mismatch')
  if a.check_only:pin.validate(g,root,item,ex,lock)
  check=run([sys.executable,driver/'tools/verify_source.py'],cwd=driver,timeout=180)
  (out/'source.log').write_bytes(check.stdout+check.stderr)
  if check.returncode:raise ValueError('G10 consumer source/SDK verification failed: '+check.stderr.decode(errors='replace')[-1000:])
  if a.controls:
   check=run([sys.executable,driver/'tools/verify_plan006.py','--controls'],cwd=driver,timeout=180)
   with (out/'source.log').open('ab')as log:log.write(check.stdout+check.stderr)
   if check.returncode:raise ValueError('G10 consumer source controls failed')
  before=t.sources(g,item);ws=out/'ws';(ws/'tests').mkdir(parents=True,exist_ok=True)
  (ws/'Cargo.toml').write_text(f'''[package]
name="g10b-acceptance"
version="0.1.0"
edition="2021"
autotests=false
[[test]]
name="gallery_runtime"
path="tests/gallery_runtime.rs"
[dependencies]
autographics-auto-driver={{path="{driver.as_posix()}"}}
agp={{path="{(engine/'autographics-prototype').as_posix()}"}}
serde_json="1"
glam="0.34"
png="0.17"
[profile.dev]
debug=0
''',encoding='utf-8')
  harness=Path(a.harness_root)/'checks/g10b/gallery_runtime.rs';shutil.copyfile(harness,ws/'tests/gallery_runtime.rs');shutil.copyfile(harness.parent/'pixels.rs',ws/'tests/pixels.rs')
  target=Path(a.cargo_target).resolve()if a.cargo_target else out/'target';receipt=out/'runtime.json'
  if receipt.exists():receipt.unlink()
  env=dict(os.environ,CARGO_TARGET_DIR=str(target),G10B_EXAMPLES_ROOT=str(root),G10B_ARTIFACTS=str(out/'artifacts'),G10B_RECEIPT=str(receipt),RUST_MIN_STACK='16777216')
  lockgen=run(['cargo','generate-lockfile','--offline','--manifest-path',ws/'Cargo.toml'],cwd=driver,env=env,timeout=120)
  if lockgen.returncode:raise ValueError('Cargo lock generation failed: '+lockgen.stderr.decode(errors='replace')[-1000:])
  result=run(['cargo','test','--locked','--offline','--manifest-path',ws/'Cargo.toml','--config',driver/'.cargo/config.toml','--','--test-threads=1','--nocapture'],cwd=driver,env=env,timeout=1800)
  (out/'runtime.log').write_bytes(result.stdout+result.stderr)
  if result.returncode:raise ValueError('G10 actual runtime failed: '+result.stdout.decode(errors='replace')[-3000:]+'\n'+result.stderr.decode(errors='replace')[-1500:])
  if b'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out'not in result.stdout:raise ValueError('G10 runtime zero/partial selection')
  rows=json.loads(receipt.read_text())['oracles'];names=[r['name']for r in rows]
  if set(names)!=t.ORACLES or len(names)!=len(t.ORACLES) or not all(r.get('passed')is True and r.get('subentry')=='g10/animation'for r in rows):raise ValueError('G10 exact oracle coverage mismatch')
  if before!=t.sources(g,item):raise ValueError('G10 sources changed during acceptance')
  sources=before
  acc=dict(schema='ag-examples.acceptance/1',engine_runner_sha256=pin.RUNNER,license_sources=ex['license_sources'],subentries={'g10/animation':dict(passed=True,oracles=[{k:r[k]for k in ['name','passed','detail']}for r in rows],sources=sources)})
  proof=dict(acceptance=acc,harness_sha256=g.sha256_file(harness),reference_sha256=g.sha256_file(harness.parent/'pixels.rs'),runtime_log_sha256=g.sha256_file(out/'runtime.log'),source_log_sha256=g.sha256_file(out/'source.log'),consumer_identity=pin.IDENTITY)
  (out/'receipt.json').write_text(json.dumps(proof,indent=1)+'\n',encoding='utf-8')
  shipped=root/'previews'/t.SLUG/'acceptance.json'
  if a.check_only:
   old=g.load_json(shipped,'G10 shipped acceptance')
   for key in ['engine_runner_sha256','license_sources']:
    if old.get(key)!=acc[key]:raise ValueError('G10 shipped '+key+' drift')
   if old['subentries']['g10/animation']['sources']!=sources:raise ValueError('G10 shipped source binding drift')
  elif not a.no_write:
   acc['subentries'].update({k:v for k,v in (g.load_json(shipped,'G10 previous acceptance').get('subentries',{}) if shipped.exists() else {}).items() if k=='g10/textures'})
   shipped.parent.mkdir(parents=True,exist_ok=True);shipped.write_text(json.dumps(acc,indent=1)+'\n',encoding='utf-8',newline='\n')
  pin.validate(g,root,item,ex,lock) if not a.no_write and any(sub['status']=='ready' for sub in ex['subentries']) else None
  print(f'PASS G10b: {len(rows)}/{len(t.ORACLES)} actual oracles; {len(sources)} source hashes; {len(ex["license_sources"])} license hashes; receipt {out/"receipt.json"}')
  return 0
 except (OSError,ValueError,KeyError,g.GalleryError,subprocess.TimeoutExpired)as e:
  print('FAIL G10b: '+str(e),file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
