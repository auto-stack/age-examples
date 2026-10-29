"""Single G10a archive: exact manifest, genuine A/B Auto/GPU, tamper/repair."""
import json,shutil,subprocess,sys,zipfile,hashlib
from pathlib import Path
import gallery as g
import gallery_g10a as t

def verify(repo,engine,consumer,evidence,target=None):
 if engine is None or consumer is None:raise g.GalleryError('--engine-g10a and --engine-g10a-root required; G10a cannot be skipped')
 engine=Path(engine).resolve();consumer=Path(consumer).resolve();evidence=Path(evidence).resolve()
 if not engine.is_file() or g.sha256_file(engine)!=t.RUNNER:raise g.GalleryError('G10a runner missing or identity mismatch')
 evidence.mkdir(parents=True,exist_ok=True);archive=repo/'out/g10.zip'
 if not archive.is_file():raise g.GalleryError('missing out/g10.zip; run gallery package g10 first')
 a=evidence/'location-a/g10';b=evidence/'deeper/location-b/g10-moved'
 if a.exists()or b.exists():raise g.GalleryError('G10a evidence A/B directories must be fresh')
 harness=evidence/'harness/checks/g10a';harness.mkdir(parents=True,exist_ok=True);shutil.copyfile(repo/'checks/g10a/gallery_runtime.rs',harness/'gallery_runtime.rs')
 with zipfile.ZipFile(archive)as z:
  names=z.namelist()
  if len(names)!=len(set(names)):raise g.GalleryError('duplicate ZIP member')
  manifest=json.loads(z.read('manifest.json'))
  if manifest.get('schema')!='ag-examples.package-manifest/1' or set(names)!=set(manifest['files'])|{'manifest.json'}:raise g.GalleryError('ZIP exact manifest mismatch')
  for rel,digest in manifest['files'].items():
   g.check_relative(a,rel,'G10a ZIP member')
   if hashlib.sha256(z.read(rel)).hexdigest()!=digest:raise g.GalleryError('ZIP byte hash mismatch: '+rel)
  z.extractall(a)
 def run(cmd,timeout=1800):
  r=subprocess.run([str(x)for x in cmd],capture_output=True,timeout=timeout)
  if r.returncode:raise g.GalleryError('G10a package subprocess failed: '+r.stdout.decode(errors='replace')[-1200:]+r.stderr.decode(errors='replace')[-1200:])
  return r
 def runtime(root,label):
  run([sys.executable,root/'tools/gallery.py','validate','--all'])
  result=run([engine,'--inspect',root/'examples'/t.SLUG/'textures/scene.agscene'])
  (evidence/(label+'-inspect.json')).write_bytes(result.stdout)
  result=run([sys.executable,root/'tools/verify_g10a.py','--examples-root',root,'--engine-root',consumer,'--runner',engine,'--runner-sha',t.RUNNER,'--out',evidence/label,'--cargo-target',Path(target).resolve() if target else evidence/'target','--harness-root',evidence/'harness','--check-only'])
  (evidence/(label+'.log')).write_bytes(result.stdout+result.stderr)
  proof=json.loads((evidence/label/'receipt.json').read_text())
  if len(proof['acceptance']['subentries']['g10/textures']['oracles'])!=len(t.ORACLES):raise g.GalleryError('G10a package runtime incomplete')
  print(f'PASS G10a {label}: real Auto/GPU {len(t.ORACLES)} oracles, saved/closed/reopened Run')
 runtime(a,'A');b.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(a),str(b));runtime(b,'B')
 item=b/'examples'/t.SLUG;scene=item/'textures/scene.agscene';doc=json.loads(scene.read_text());ex=json.loads((item/'example.json').read_text())
 controls=[]
 def tamper(path,data,label,missing=False):
  original=path.read_bytes()
  if not missing and data==original:raise g.GalleryError('unchanged negative control: '+label)
  try:
   if missing:path.unlink()
   else:path.write_bytes(data)
   bad=subprocess.run([sys.executable,b/'tools/gallery.py','validate','--all'],capture_output=True,timeout=30)
   if bad.returncode==0:raise g.GalleryError('G10a negative accepted: '+label)
   controls.append(dict(control=label,rejected=True,diagnostic=bad.stderr.decode(errors='replace')[-500:]))
  finally:path.write_bytes(original)
  run([sys.executable,b/'tools/gallery.py','validate','--all'],30)
 image=item/'textures/assets'/ (doc['assets'][0]['closure']['images'][0]['sha256']+'.png')
 tamper(image,b'bad PNG','bad PNG');tamper(image,b'', 'missing dependency',True)
 license=b/next(iter(ex['license_sources']));tamper(license,b'wrong license','license hash');tamper(license,b'','missing license',True)
 changed=json.loads(scene.read_text());changed['assets'][0]['closure']['images'][0]['source']='uri:Textures/wrong.png';tamper(scene,json.dumps(changed).encode(),'wrong closure edge')
 changed=json.loads(scene.read_text());changed['assets'][0]['closure']['images'][0]['source']='uri:../escape.png';tamper(scene,json.dumps(changed).encode(),'escaping closure edge')
 tamper(item/'textures/main.at',(item/'textures/main.at').read_bytes()+b'\n// changed source\n','source drift')
 lock=b/t.LOCK;changed=json.loads(lock.read_text());changed['runner']['sha256']='0'*64;tamper(lock,json.dumps(changed).encode(),'wrong selected lock')
 acceptance=b/'previews'/t.SLUG/'acceptance.json'
 for name,rows in [('zero',[]),('missing',None),('duplicate',None)]:
  changed=json.loads(acceptance.read_text());oracles=changed['subentries']['g10/textures']['oracles'];changed['subentries']['g10/textures']['oracles']=[]if name=='zero'else oracles[:-1]if name=='missing'else oracles+[oracles[0]];tamper(acceptance,json.dumps(changed).encode(),'oracle '+name)
 runtime(b,'B-repaired')
 receipt=dict(schema='ag-examples.g10a-package/1',zip_sha256=g.sha256_file(archive),files=len(manifest['files']),controls=controls,A=g.sha256_file(evidence/'A/receipt.json'),B=g.sha256_file(evidence/'B/receipt.json'),repaired=g.sha256_file(evidence/'B-repaired/receipt.json'))
 (evidence/'package-receipt.json').write_text(json.dumps(receipt,indent=1)+'\n')
 print('PASS G10a ZIP manifest byte hashes, A→B actual Run/save/close/reopen, 11 negative controls and repaired Run')
 return 0
