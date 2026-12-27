"""Zone02 source preparation. Local Blender, no armature save and no projection between parts."""
import sys,runpy,bpy,numpy as np,json,math,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
src=root/'Assembly/Zone02'
def check(p,h):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
check(src/'Portrait02.blend','91ec21357d4dab42bee9a50264e65bd6f7093d036cfc797b6ce6c2fd896ff735')
check(src/'Zone02.npz','ffec528f453fae7e3348114cc2aaef5555568cb7a9c6c3d001cbf4f6a8dae860')
zones=np.load(src/'Zone02.npz')
table=json.loads((root/'Assembly/FaceP1/Zones.json').read_bytes())
lib=runpy.run_path(str(root/'face_wear.py'))
coords,loops,unit,norm,tex,uv=[lib[k] for k in ('coords','loops','unit','norm','tex','uv')]

def tangent(m,ix):
    ids=loops(m)
    n=norm(m)
    raw=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('normal',raw.ravel())
    safe=raw[ids]
    same=((safe*n).sum(1)>.52)
    # Sharp rim folds keep their authored split normals on all three corners.
    fn=n.reshape(-1,3,3)
    hard=np.min((fn*np.roll(fn,1,axis=1)).sum(2),axis=1)<0.
    same &= ~np.repeat(hard,3)
    dst=n.copy()
    # A low frequency target, partial transfer only. Retain deliberate normal splits.
    use=np.zeros(len(ids),bool)
    use[(3*ix[:,None]+np.arange(3)).ravel()]=True
    mix=same&use
    dst[mix]=unit(.72*n[mix]+.28*safe[mix])
    m.normals_split_custom_set(dst.tolist())
    m.update()
    m.calc_tangents(uvmap='Zone02')
    t=np.empty_like(n)
    sign=np.empty(len(n),'f')
    m.loops.foreach_get('tangent',t.ravel())
    m.loops.foreach_get('bitangent_sign',sign)
    nr=norm(m)
    b=np.cross(nr,t)*sign[:,None]
    bad=(np.linalg.norm(t,axis=1)<.98)&use
    print('tangent',m.name,int(bad.sum()),len(t[use]),np.unique(sign[use]),t[use][0],flush=True)
    for step in range(3):
        if not bad.any():break
        print('realign',m.name,np.flatnonzero(bad).tolist(),flush=True)
        m.free_tangents()
        for i in np.flatnonzero(bad):
            dst[i]=unit((dst[i]*.82+.18*np.array(m.polygons[int(i)//3].normal))[None])[0]
        m.normals_split_custom_set(dst.tolist())
        m.update()
        m.calc_tangents(uvmap='Zone02')
        m.loops.foreach_get('tangent',t.ravel())
        m.loops.foreach_get('bitangent_sign',sign)
        nr=norm(m)
        b=np.cross(nr,t)*sign[:,None]
        bad=(np.linalg.norm(t,axis=1)<.98)&use
    assert not bad.any()
    return n,nr,t,b

def occ(v,f,normal):
    # Local cosine-weighted hemispheres. Mesh boundaries are intentional AO barriers.
    tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    active=np.unique(f)
    n=unit(normal[active].astype(float))
    helper=np.zeros_like(n)
    helper[:,0]=1.
    helper[abs(n[:,0])>.85]=[0,1,0]
    t=unit(np.cross(helper,n));b=np.cross(n,t)
    ao=np.ones(len(v),'f')
    start=[Vector(tuple(p)) for p in v[active]+n*.36]
    rad=12.
    for j in range(24):
        az=j*2.39996323
        h=(j+.5)/24
        dirs=n*math.sqrt(1-h)+(t*math.cos(az)+b*math.sin(az))*math.sqrt(h)
        dist=np.fromiter((tree.ray_cast(p,Vector(d),rad)[3] or rad for p,d in zip(start,dirs)),float,count=len(start))
        ao[active]-=(1-dist/rad)**2/24
    return np.clip(ao,.05,1)

def prepare():
    out=Path(sys.argv[-1])
    out.mkdir(exist_ok=False)
    with bpy.data.libraries.load(str(src/'Portrait02.blend')) as (data,target):
        target.collections=['ART29_Zone02']
    objects=target.collections[0].objects
    images=[]
    for name in ['Head','Cloth']:
        im,a=tex(name)
        images.append(a[:,:,:3])
    np.save(out/'pixels.npy',np.array(images))
    for name in table:
        m=objects[name].data
        v=coords(m.vertices)
        ix=zones[name+'_faces']
        tri=loops(m).reshape(-1,3)[ix]
        mi=np.array([p.material_index for p in m.polygons])[ix]
        labels=np.array([0 if '5def688b' in mat.name else 1 if mat.name.startswith('tripo_') else 2 for mat in m.materials])[mi]
        rgba=np.empty((len(m.loops),4),'f')
        m.color_attributes['UEPreview'].data.foreach_get('color',rgba.ravel())
        source_uv=uv(m).reshape(-1,3,2)[ix]
        n,nr,t,b=tangent(m,ix)
        raw=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('normal',raw.ravel())
        ids=np.zeros(len(ix),'i')
        if name=='QY_Head_H35':
            # Exclude the hair fringe from the face even where it belongs to the same source mesh.
            x,y=np.clip(source_uv.mean(1).astype(int),0,2047).T
            c=images[0][y,x]
            ids=((c[:,2]>c[:,0])&(labels==0)).astype('i')
        if name in ('QY_Tunic','QY_Collar'):
            ids=(mi==1).astype('i')
        ao=np.ones(tri.shape,'f')
        for tag in np.unique(ids):
            mask=ids==tag
            ao[mask]=occ(v,tri[mask],raw)[tri[mask]]
        take=lambda q:q.reshape(-1,3,3)[ix]
        # Do not stamp relief from the old collapsed cord and ring back onto the chest.
        if name in ('QY_Tunic','QY_Neck','QY_Collar'):
            r=lib['ramp']
            x,y,z=v.T
            old=r(48,36,abs(x))*r(-16,-33,y)*r(1312,1328,z)*r(1416,1402,z)
            ao+=(1-ao)*old[tri]
        np.savez(out/(name+'.npz'),ao=ao,n=take(n),nr=take(nr),t=take(t),b=take(b),labels=labels,
                 rgba=rgba.reshape(-1,3,4)[ix,:,:3],source=source_uv,group=ids)
        print('AO',name,len(ix),float(ao.min()),flush=True)
if __name__=='__main__':prepare()
