"""CC0 G10a fixture recipe, Python standard library; deterministic glTF2/PNG."""
import struct,zlib,json,hashlib,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def sha(b):return hashlib.sha256(b).hexdigest()
def compact(v):return json.dumps(v,separators=(',',':')).encode()
def png(alt=False):
    raw=b''.join(b'\0'+bytes(v for x in range(8) for v in ((240-20*x,30+20*y,20+10*x+8*y,255) if alt else (20+24*x+3*y,15+7*x+24*y,240-15*x-9*y,255))) for y in range(8))
    def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',8,8,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b'')
def glb():
    b=struct.pack('<12f',-1,-1,.5,1,-1,.5,1,1,.5,-1,1,.5)+struct.pack('<12f',*([0,0,1]*4))+struct.pack('<8f',0,1,1,1,1,0,0,0)+struct.pack('<6H',0,1,2,0,2,3)+struct.pack('<6H',0,2,1,0,3,2)
    materials=[];meshes=[];nodes=[];samplers=[];textures=[]
    for i in range(6):
        samplers.append(dict(magFilter=9729 if i==3 else 9728,minFilter=9729 if i==3 else 9728,wrapS=10497 if i in (2,3) else 33071,wrapT=10497 if i in (2,3) else 33071))
        textures.append(dict(source=0,sampler=i))
        tex=dict(index=i)
        if i in (1,2,3):tex['extensions']={'KHR_texture_transform':dict(offset=[1.1,.1],rotation=1.5707963267948966,scale=[.7,.6],texCoord=0)}
        materials.append(dict(doubleSided=i==4,pbrMetallicRoughness=dict(baseColorFactor=[.35,.65,.8,1] if i in (1,2,3) else [1,1,1,1],metallicFactor=0,roughnessFactor=1,baseColorTexture=tex)))
        meshes.append(dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=4 if i==4 else 3,material=i)]))
        nodes.append(dict(mesh=i,translation=[4.0,1.7,0.35] if i==5 else [(i%3)*2.4,(i//3)*2.4,0]))
    j=dict(asset=dict(version='2.0',generator='G10a CC0 deterministic Python recipe/1'),scene=0,scenes=[dict(nodes=list(range(6)))],nodes=nodes,extensionsUsed=['KHR_texture_transform'],buffers=[dict(byteLength=len(b))],bufferViews=[dict(buffer=0,byteOffset=o,byteLength=n)for o,n in [(0,48),(48,48),(96,32),(128,12),(140,12)]],accessors=[dict(bufferView=0,componentType=5126,count=4,type='VEC3',min=[-1,-1,.5],max=[1,1,.5]),dict(bufferView=1,componentType=5126,count=4,type='VEC3'),dict(bufferView=2,componentType=5126,count=4,type='VEC2'),dict(bufferView=3,componentType=5123,count=6,type='SCALAR'),dict(bufferView=4,componentType=5123,count=6,type='SCALAR')],meshes=meshes,materials=materials,images=[dict(uri='asymmetric-checker.png')],textures=textures,samplers=samplers)
    jb=compact(j);jb+=b' '*((-len(jb))%4)
    return b'glTF'+struct.pack('<II',2,28+len(jb)+len(b))+struct.pack('<I',len(jb))+b'JSON'+jb+struct.pack('<I',len(b))+b'BIN\0'+b

def build(out,engine):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    original=Path(engine)
    roots=[];blobs={}
    for name in ['platform','coin','flag','uv-material-probe']:
        raw=glb() if name=='uv-material-probe' else (original/(name+'.glb')).read_bytes()
        image=png() if name=='uv-material-probe' else (original/'Textures/colormap.png').read_bytes()
        image_sha=sha(image);root_sha=sha(raw);size=8 if name=='uv-material-probe' else 512
        edge=dict(source='uri:asymmetric-checker.png' if size==8 else 'uri:Textures/colormap.png',sha256=image_sha,byte_length=len(image),width=size,height=size)
        closure=sha(compact(['autographics.textured/1',root_sha,len(raw),[edge]]))
        roots.append(dict(format='glb',sha256=root_sha,byte_length=len(raw),name=name+'.glb',closure=dict(id=closure,images=[edge])))
        blobs['assets/'+root_sha+'.glb']=raw;blobs['assets/'+image_sha+'.png']=image
    objects=[]
    for i,(a,pos,scale) in enumerate(zip(roots,[[-6,0,0],[0,0,0],[6,0,0],[-5,4,-4]],[[2,2,2],[4,4,4],[3,3,3],[1.5,1.5,1.5]])):
        objects.append(dict(id=i+1,name=a['name'],kind='model',translation=pos,scale=scale,yaw=0,pitch=0,rgba=[.9,.3,.2,1.],visible=True,parent=None,resource='closure:'+a['closure']['id'],sprite=None))
    doc=dict(schema='autographics.scene/6',document_id='gallery-g10a',resources=['circle','quad','cylinder','player','mob'],objects=objects,groups=[],assets=roots,behavior=None)
    for rel,data in blobs.items():
        f=out/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    (out/'scene.agscene').write_bytes((json.dumps(doc,indent=1)+'\n').encode())
    (out/'main.at').write_text('var amplitude=0.8\nfn app_start() {}\nfn app_update(dt float) {\n let n=ag_node_at(1)\n let x=amplitude*(ag_tick()%2)\n ag_set_local(n,0,x)\n ag_set_visible(ag_node_at(2),ag_tick()%2)\n}\n',encoding='utf-8',newline='\n')
    (out/'main-alt.at').write_bytes((out/'main.at').read_bytes().replace(b'amplitude=0.8',b'amplitude=1.6'))
    return doc
if __name__=='__main__':
 import sys
 build(sys.argv[1],sys.argv[2])
