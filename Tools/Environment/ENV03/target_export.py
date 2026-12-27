"""Export approved UE03 LOD0 geometry. Only writes Handoff/ENV03/C3, no game assets."""
from pathlib import Path
import numpy as np
import json,hashlib,struct,sys

root=Path(__file__).resolve().parents[3]
out=root/'Handoff/ENV03/C3'
path=Path('Doupo/Environments/XiaoFamily/HillCourt/Moonlit/SM_TrainingTarget')
asset=root/'Content'/path.with_suffix('.uasset')
source=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE03/SM_TrainingTarget.glb'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(source)=='5c7ec6b2bff349bf2094826bec6e53b64f48984b1070ae9e11b045ffd8f5e385'
read=json.loads((root/'Saved/ENV03'/sys.argv[1]/'C3_target.json').read_text('utf8'))
assert digest(asset)==read['asset_sha256']=='12f3bddf4727c7d170ff870f76679044f795698f89cfb65a5eae78956733299e'
p=np.array(read['vertices_cm'])[np.array(read['triangles'])]
blob=source.read_bytes()
n=struct.unpack_from('<I',blob,12)[0]
info=json.loads(blob[20:20+n])
def view(a,dtype):
    return np.frombuffer(blob,dtype,info['accessors'][a]['count']*(3 if a==0 else 1),28+n+info['bufferViews'][a]['byteOffset'])
q=view(0,'<f4').reshape(-1,3)[view(4,'<u4')].reshape(-1,3,3)[:,:,[0,2,1]].astype(float)*100
assert p.shape==q.shape==(5364,3,3)

from scipy.spatial import cKDTree
from itertools import permutations
# UE vertex splits and face remapping are allowed. Require a bijection on faces.
delta,order=cKDTree(p.mean(1)).query(q.mean(1))
assert len(set(order.tolist()))==len(p)
tri=p[order]
perms=list(permutations(range(3)))
errors=np.stack([np.linalg.norm(tri[:,r,:]-q,axis=2).max(axis=1) for r in perms])
best=errors.min(0)
assert best.max()<.0001,best.max()
# Source order fixed by prepare.py at 5752e87 post(j,k), then 4 runner pins.
groups=[
    ('core',252,'wood',True),('runner_l',12,'base',True),('runner_r',12,'base',True),
    ('bridge',12,'base',True),('underwrap',224,'wood_pad',True),('rope',4280,'hemp',True),
    ('red_knot',168,'cloth',False),('red_tail_l',80,'cloth',False),('red_tail_r',80,'cloth',False),
    ('pin',100,'iron',False),('foot_pegs',144,'pegs',False)]
def geometry(x):
    v,t=np.unique(x.reshape(-1,3),axis=0,return_inverse=True)
    return dict(vertices_cm=v.tolist(),triangles=t.reshape(-1,3).tolist())
meta=dict(version='ENV03.C3.UE03.1',commit='5752e8773eb7a15c0559cf664a1dab7826e9e470',
          engine=read['engine'],asset='/Game/'+path.as_posix(),asset_sha256=digest(asset),
          glb_sha256=digest(source),lod=0,section=0,unit='cm',index_base=0,origin_cm=[0,0,0],
          local_face_axis=[0,1,0],up_axis=[0,0,1],yaw_deg=0,rotation_xyzw=[0,0,0,1])
model={**meta,**geometry(tri),'parts':{}}
report={**meta,'read_vertices':len(read['vertices_cm']),'matched_faces':len(tri),'max_error_cm':float(best.max()),
        'max_centroid_error_cm':float(delta.max()),'parts':{},'source_face_to_ue_face':order.tolist()}
offset=0
for name,count,kind,strike in groups:
    block=tri[offset:offset+count]
    lo,hi=block.min((0,1)),block.max((0,1))
    radius=float(np.linalg.norm(block[:,:,:2],axis=2).max())
    record=dict(first_triangle=offset,triangle_count=count,kind=kind,structural=strike,
                visual_contact=True,max_radius_cm=radius,bounds_cm=[lo.tolist(),hi.tolist()])
    model['parts'][name]={**record,**geometry(block)}
    report['parts'][name]=record
    offset+=count
assert offset==5364
assert model['parts']['red_knot']['bounds_cm'][0][0]>0 and model['parts']['red_knot']['bounds_cm'][0][1]>0
assert abs(model['parts']['rope']['max_radius_cm']-26)<.001
out.mkdir(exist_ok=True,parents=True)
target=out/'SM_TrainingTarget.json'
target.write_bytes((json.dumps(model,separators=(',',':'),allow_nan=False)+'\n').encode())
loaded=json.loads(target.read_bytes())
def restore(o):return np.array(o['vertices_cm'])[np.array(o['triangles'])]
assert np.array_equal(restore(loaded),tri)
assert np.array_equal(np.concatenate([restore(loaded['parts'][name]) for name,*_ in groups]),tri)
report['file_sha256']=digest(target)
report['json_roundtrip_error_cm']=0.0
report['combined_unique_vertices']=len(model['vertices_cm'])
(out/'readback.json').write_bytes((json.dumps(report,separators=(',',':'))+'\n').encode())
print('UE C3',len(tri),len(model['vertices_cm']),best.max(),digest(target))
for k,g in report['parts'].items():print(k,g['first_triangle'],g['triangle_count'],np.round(g['bounds_cm'],4).tolist())
