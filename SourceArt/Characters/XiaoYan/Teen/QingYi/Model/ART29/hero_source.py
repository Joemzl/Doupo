"""ART-29 Bake05 | Read UV05 once. Export original texel coordinates, AO and Detail color."""
from pathlib import Path
import bpy,sys,runpy,json
import numpy as np
root=Path(__file__).resolve().parent
out=Path(sys.argv[-1]).resolve()
out.mkdir(exist_ok=False)
src=root/'Assembly/UV05'
lib=runpy.run_path(str(root/'bake_source.py'))
r=lib['lib']['ramp']
def read(seq,attr,width):
    a=np.empty((len(seq),width),'f')
    seq.foreach_get(attr,a.ravel())
    return a
def load(path,h):
    lib['check'](path,h)
    with bpy.data.libraries.load(str(path)) as (lib0,dst):
        names=lib0.objects[:]
        dst.objects=names[:]
    return dict(zip(names,dst.objects))
obs=load(src/'UV05.blend','6526c24acc760069e44aeaa6e37ec09eb9f0c3d9e40e3770ac9087dca4897823')
layout=dict(np.load(src/'Layout.npz'))
slots=dict(np.load(src/'Slots.npz'))
frames=dict(np.load(src/'Frames.npz'))
assert set(obs)==set(slots)
images=[lib['tex'](k)[1][:,:,:3] for k in ('Head','Cloth')]
np.save(out/'pixels.npy',np.stack(images))
old=load(root/'Assembly/Bake03/LocalBake.blend','e229dda1c30f2aa29375730257479490482cb2b6d317cd21fb5679116b744240')
def byte(a):return np.rint(np.clip(a,0,1)*255).astype('uint8')
colors={}
audit={}
for n,o in sorted(obs.items()):
    m=o.data
    v=lib['coords'](m.vertices)
    ix=lib['loops'](m)
    lp=layout[n+'_loops']
    tri=ix[lp]
    faces=layout[n+'_faces']
    mi=np.array([p.material_index for p in m.polygons])
    mats=list(m.materials)
    labels=np.array([0 if '5def688b' in mat.name else 1 if mat.name.startswith('tripo_') else 2 for mat in mats])[mi[faces]]
    uv=m.uv_layers.get('UVMap')
    if uv is None:assert min(labels)==2,n
    source=read(uv.data,'uv',2)[lp]*2048 if uv else np.zeros((*lp.shape,2),'f')
    col=np.array([mat.diffuse_color[:] for mat in mats])[np.repeat(mi,[p.loop_total for p in m.polygons])]
    col[:,:3]=np.where(col[:,:3]<=.0031308,12.92*col[:,:3],1.055*np.maximum(0,col[:,:3])**(1/2.4)-.055)
    if n in old and old[n].data.color_attributes.get('UEPreview'):
        prior=old[n].data
        assert np.array_equal(lib['loops'](prior),ix),n
        col=read(prior.color_attributes['UEPreview'].data,'color',4)
    col[:,3]=1.
    before=byte(col)
    if n.startswith(('QY_Palm_','Digit_')):
        w=r(895,840,v[ix,2])[:,None]
        col[:,:3]=(1-w)*[.962,.610,.405]+w*[.927,.56,.357]
    colors[n]=byte(col)
    raw=read(m.vertices,'normal',3)
    nr=frames[n+'_normal']
    assert np.max(abs(nr-lib['norm'](m)))<.0001
    frame=frames[n+'_tangent']
    t=frame[:,:3]
    b=np.cross(nr,t)*frame[:,3:]
    # Recover a limited part of the measured fold direction. Keep the face, hard edges and jaw locked.
    f=read(m.polygons,'normal',3)[faces]
    dot=(nr[lp]*f[:,None,:]).sum(2)
    keep=(dot.min(1)>.65)&(labels==1)&(slots[n][faces]==1)
    if n in ('QY_Tunic','QY_Neck','QY_Collar','QY_Forearm_L','QY_Forearm_R'):
        keep[:]=False
    target=nr[lp].copy()
    target[keep]=.92*target[keep]+.08*f[keep,None,:]
    group=np.zeros(len(lp),'i')
    if n=='QY_Head_H35':
        x,y=np.clip(source.mean(1).astype(int),0,2047).T
        c=images[0][y,x]
        group=((c[:,2]>c[:,0])&(labels==0)).astype('i')
    if n in ('QY_Tunic','QY_Collar'):group=(mi[faces]==1).astype('i')
    ao=np.ones(tri.shape,'f')
    for g in np.unique(group):
        mask=(group==g)&(slots[n][faces]!=2)
        if mask.any():ao[mask]=lib['occ'](v,tri[mask],raw)[tri[mask]]
    x,y,z=v.T
    if n in ('QY_Tunic','QY_Neck','QY_Collar'):
        oldcord=r(48,36,abs(x))*r(-16,-33,y)*r(1312,1328,z)*r(1416,1402,z)
        ao+=(1-ao)*oldcord[tri]
    if n=='QY_Head_H35':
        jaw=r(34,17,abs(x))*r(1498,1478,z)*r(1450,1462,z)*r(-38,-65,y)
        ao+=(1-ao)*.82*jaw[tri]
    np.savez(out/(n+'.npz'),ao=ao,n=target,nr=nr[lp],t=t[lp],b=b[lp],labels=labels,
             rgba=colors[n][lp][:,:,:3].astype('f')/255,source=source,
             xyz=v[tri],normal=f,vi=tri,before=before)
    audit[n]=dict(source=[mat.name for mat in mats],p1=n in old,
                  labels=np.bincount(labels,minlength=3).tolist(),fold=int(keep.sum()),
                  slot=np.bincount(slots[n][faces],minlength=3).tolist())
    print(n,audit[n],flush=True)
np.savez_compressed(out/'FitColor.npz',**colors)
(out/'sources.json').write_text(json.dumps(audit,indent=1)+'\n')
