"""Convert ENV-03 A01 directly from portable glTF. Local UE XYZ metres, source glTF XZY."""
import json, struct, hashlib
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MOON = ROOT/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit'
INPUT = MOON/'ENV03'
OUT = MOON/'UE04'
OUT.mkdir(exist_ok=True)
gl = INPUT/'Portable/scenes/scene.gltf'
doc = json.loads(gl.read_text(encoding='utf8'))
def buffer(info):
    path=gl.parent/info['uri']
    b=path.read_bytes()
    assert len(b)==info['byteLength'] and hashlib.sha256(b).hexdigest()==path.stem
    return b
buffers=[buffer(i) for i in doc['buffers']]

def read(i):
    a=doc['accessors'][i]
    view=doc['bufferViews'][a['bufferView']]
    fmt=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']])
    width={'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1}[a['type']]
    return np.ndarray((a['count'],width),dtype=fmt,buffer=buffers[view['buffer']],
                      offset=view.get('byteOffset',0)+a.get('byteOffset',0),
                      strides=(view.get('byteStride',fmt.itemsize*width),fmt.itemsize))

world={}
def visit(i,parent):
    node=doc['nodes'][i]
    assert not {'translation','rotation','scale'}.intersection(node)
    m=parent@np.array(node.get('matrix',np.eye(4))).reshape(4,4).T
    if 'mesh' in node:
        assert node['mesh'] not in world
        world[node['mesh']]=(m,node['name'])
    for k in node.get('children',[]):visit(k,m)
for i in doc['scenes'][doc.get('scene',0)]['nodes']:visit(i,np.eye(4))
assert len(world)==44 and world[43][1]=='SM_TrainingTarget'

def raw(i):
    mat,label=world[i]
    if i==43:
        assert np.allclose(mat[:3,3],[0,0,-2])
        mat=np.eye(4)
    for j,pr in enumerate(doc['meshes'][i]['primitives']):
        att=pr['attributes']
        points=read(att['POSITION'])
        ids=(read(pr['indices']) if 'indices' in pr else np.arange(len(points))).reshape(-1,3)
        xyz=(points[ids]@mat[:3,:3].T+mat[:3,3])[...,[0,2,1]]
        material=doc['materials'][pr['material']]
        c=np.broadcast_to(material['pbrMetallicRoughness'].get('baseColorFactor',[1,1,1])[:3],xyz.shape).copy().astype(float)
        if 'COLOR_0' in att:c*=read(att['COLOR_0'])[ids][...,:3]
        yield j,pr['material'],xyz,c

def normals(p):
    return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])

def uv_plane(p,scale=1):
    k=np.abs(normals(p)).argmax(axis=1)
    ids=np.stack(((k+1)%3,(k+2)%3),axis=-1)
    return np.take_along_axis(p,ids[:,None,:],axis=2)*[scale,-scale]

def glb(name,p,color,uv):
    # Faces already have source glTF winding. Preserve flat normals for chiselled planes.
    xyz=p[:,:,[0,2,1]]
    n=normals(xyz)
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    v=xyz.reshape(-1,3)
    smooth=np.repeat(n,3,axis=0)
    if name=='SM_Ancient':
        # Use welded normal averages for bark, retaining independent UV corners.
        _,idx=np.unique(v.round(5),axis=0,return_inverse=True)
        idx=idx.reshape(-1)
        sums=np.zeros((int(idx.max())+1,3))
        np.add.at(sums,idx,smooth)
        blended=.10*smooth+.9*sums[idx]
        smooth=blended/np.maximum(np.linalg.norm(blended,axis=1,keepdims=True),1e-7)
    arrays=[v,smooth,np.clip(color.reshape(-1,3),0,1),
            uv.reshape(-1,2),np.arange(len(v))[:,None]]
    blob=bytearray()
    acc=[]; views=[]
    for i,a in enumerate(arrays):
        assert np.isfinite(a).all()
        data=a.astype('<u4' if i==4 else '<f4').tobytes()
        views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(data),target=34963 if i==4 else 34962))
        acc.append(dict(bufferView=i,componentType=5125 if i==4 else 5126,count=len(a),
                        type={1:'SCALAR',2:'VEC2',3:'VEC3'}[a.shape[1]]))
        blob.extend(data)
    acc[0].update(min=v.min(0).tolist(),max=v.max(0).tolist())
    info=dict(asset={'version':'2.0','generator':'ENV03 A01 derivative'},scene=0,scenes=[dict(nodes=[0])],
              nodes=[dict(name=name,mesh=0)],meshes=[dict(name=name,primitives=[dict(
                  attributes={'POSITION':0,'NORMAL':1,'COLOR_0':2,'TEXCOORD_0':3},indices=4)])],
              buffers=[dict(byteLength=len(blob))],bufferViews=views,accessors=acc)
    js=json.dumps(info,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    (OUT/(name+'.glb')).write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(blob)+len(js)+28,len(js),b'JSON')+js+
                                   struct.pack('<I4s',len(blob),b'BIN\0')+blob)

if __name__=='__main__':
    for i in range(44):
        if i in range(12,38):continue
        for j,k,p,c in raw(i):
            if j>12:break
            area=np.linalg.norm(normals(p),axis=1)
            print(i,j,k,world[i][1][:13],len(p),'deg',sum(area<1e-9),'color',c.mean((0,1)).round(3),
                  'min',p.min((0,1)).round(2),'max',p.max((0,1)).round(2))
