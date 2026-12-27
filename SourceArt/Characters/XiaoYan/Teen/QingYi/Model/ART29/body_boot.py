"""Operate exactly once on each of four current B03f boot pieces after hem_release."""
import bpy,numpy as np,csv,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
pieces=('QY_Boot_L','QY_Boot_R','QY_BootCuff_L','QY_BootCuff_R')
def arr(a,key,n):
    v=np.empty((len(a),n),'f')
    a.foreach_get(key,v.ravel())
    return v
def pack(o,plan):
    m=o.data
    assert not m.shape_keys and len(m.uv_layers)==len(m.materials)==1
    xyz=arr(m.vertices,'co',3)
    faces=np.array([p.vertices[:] for p in m.polygons],dtype='i')
    normals=arr(m.corner_normals,'vector',3).reshape(-1,3,3)
    uv=arr(m.uv_layers.active.data,'uv',2).reshape(-1,3,2)
    selected=[row for row in csv.DictReader(plan.read_text().splitlines()) if row['piece']==o.name]
    die,dest=np.array([(int(t['candidate']),int(t['target'])) for t in selected]).T
    live=np.ones(len(xyz),bool)
    live[die]=False
    assert live[dest].all() and (xyz[die,2]>.038).all()
    assert np.max(np.sum(~live[faces],1))==1
    old=np.flatnonzero(live)
    collapse=np.arange(len(xyz))
    collapse[die]=dest
    raw=collapse[faces]
    vertex_map=(np.cumsum(live)-1)[collapse].astype('i')
    mapped=vertex_map[faces]
    kept=np.flatnonzero((mapped!=np.roll(mapped,1,1)).all(1))
    assert len(kept)==len(faces)-2*len(die)
    remap=np.full(len(faces),-1,'i')
    remap[kept]=np.arange(len(kept))
    result=mapped[kept]
    # Same vertex fan and UV seams as the surviving end. Keep authored splits on every unaffected corner.
    first=np.zeros(len(xyz),'i')
    first[faces.ravel()]=np.arange(faces.size)
    tex=uv[kept].copy()
    nn=normals[kept].copy()
    change=~live[faces[kept]]
    ids=first[raw[kept][change]]
    tex[change]=uv.reshape(-1,2)[ids]
    nn[change]=normals.reshape(-1,3)[ids]
    def face(a):
        return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    def det(t):
        a,b=(t[:,1:]-t[:,:1]).transpose(1,0,2)
        return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    def unit(a):return a/np.linalg.norm(a,axis=1,keepdims=True)
    a=xyz[faces[kept]].astype(float)*1000
    b=xyz[raw[kept]].astype(float)*1000
    changed=change.any(1)
    cosine=(unit(face(a[changed]))*unit(face(b[changed]))).sum(1)
    assert cosine.min()>.9599 and np.min(det(uv[kept][changed])*det(tex[changed]))>0
    def borders(f):
        e=np.sort(np.stack([f,np.roll(f,1,1)],2).reshape(-1,2),1)
        e,count=np.unique(e,axis=0,return_counts=True)
        return e[count!=2]
    assert np.array_equal(borders(faces),borders(raw[kept]))
    def repeats(f):
        return len(f)-len(np.unique(np.sort(f,1),axis=0))
    assert repeats(raw[kept])<=repeats(faces)
    weights=[[(g.group,g.weight) for g in v.groups] for v in m.vertices]
    def nearest(v,f,samples):
        t=BVHTree.FromPolygons((v.astype(float)*1000).tolist(),f.tolist(),all_triangles=True)
        return max(t.find_nearest(Vector(p))[3] for p in samples)
    dev=nearest(xyz,raw[kept],np.concatenate((xyz[die]*1000,(xyz[faces[~live[faces].all(1)]].mean(1)*1000))))
    rev=nearest(xyz,faces,b[changed].mean(1))
    assert max(dev,rev)<.36,(dev,rev)
    out=bpy.data.meshes.new(o.name+'_Production')
    out.from_pydata(xyz[old].tolist(),[],result.tolist())
    out.materials.append(m.materials[0])
    out.uv_layers.new(name='UVMap').data.foreach_set('uv',tex.ravel())
    out.polygons.foreach_set('use_smooth',np.array([p.use_smooth for p in m.polygons],bool)[kept])
    out.update()
    assert not out.validate(verbose=False)
    out.normals_split_custom_set(nn.reshape(-1,3).tolist())
    out.update()
    groups=[g.name for g in o.vertex_groups]
    o.data=out
    for name in groups:o.vertex_groups.new(name=name)
    for i,j in enumerate(old):
        for g,w in weights[j]:o.vertex_groups[g].add([i],w,'REPLACE')
    assert [weights[j] for j in old]==[[(g.group,g.weight) for g in v.groups] for v in out.vertices]
    assert np.array_equal(arr(out.vertices,'co',3),xyz[old])
    assert np.array_equal(arr(out.uv_layers.active.data,'uv',2),tex.reshape(-1,2))
    assert np.array_equal(np.array([p.vertices[:] for p in out.polygons]),result)
    normal_error=float(np.max(np.linalg.norm(arr(out.corner_normals,'vector',3)-nn.reshape(-1,3),axis=1)))
    assert normal_error<.002,normal_error
    report=dict(before=len(faces),after=len(result),dropped=len(die),new_faces_changed=int(changed.sum()),min_dot=float(cosine.min()),old_to_new_mm=float(dev),new_to_old_mm=float(rev),normal_max=normal_error)
    return report,dict(old_to_vertex=vertex_map,vertex_to_old=old,old_to_face=remap,face_to_old=kept,changed_old=kept[changed])
def apply(objects,root):
    plan=root/'Assembly/PreflightB/budget.csv'
    assert hashlib.sha256(plan.read_bytes()).hexdigest()=='d24117509762b96ebb3ff5d671e0c365c02478bdfec94d102de984b9e008ae8e'
    report={};mapping={}
    for name in pieces:
        report[name],data=pack(objects[name],plan)
        mapping.update({name+'_'+k:v for k,v in data.items()})
    return report,mapping
