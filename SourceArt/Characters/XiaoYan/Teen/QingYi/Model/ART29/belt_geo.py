"""Additional B03f waist bake and transfer of split normals. Uses approved Body04 and Zone02 source UV."""
from pathlib import Path
import bpy,numpy as np,json,sys,runpy,hashlib
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29').resolve()
lib=runpy.run_path(str(root/'bake_source.py'))
coord,tex,uv,loops,norm,unit,occ=[lib[x] for x in ('coords','tex','uv','loops','norm','unit','occ')]
ramp=lib['lib']['ramp']
belt=['QY_Belt','QY_Tail_L']
def read():
    p=root/'Assembly/Body04/Body04.blend'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='17e1a36fb5314c9fff77035bc5afd2b71ecdde19e16d0af4663a37db2016efbf'
    with bpy.data.libraries.load(str(p)) as (src,dst):dst.collections=['ART29_Body04']
    return dst.collections[0].objects
def export(obs,out):
    out.mkdir(exist_ok=False)
    for n in belt:
        m=obs[n].data
        np.savez(out/(n[3:]+'.npz'),uv=uv(m).reshape(-1,3,2)/2048)
def shape(m,n):
    verts=coord(m.vertices)
    ids=loops(m)
    tri=ids.reshape(-1,3)
    start=norm(m).astype(float)
    v=verts[tri]
    face=unit(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]))
    raw=start.reshape(-1,3,3)
    # Separate the 1.7 mm cut edge from the garment. Do not average across oppositely facing strips.
    rev=(face*raw.mean(1)).sum(1)<0
    bad=(face[:,None,:]*raw).sum(2)<.12
    side=np.arange(len(v))>=7555 if n=='QY_Tail_L' else np.zeros(len(v),bool)
    raw[bad]=np.repeat(face[:,None,:],3,axis=1)[bad]
    raw[side]=face[side,None,:]
    print(n,'before',int(rev.sum()),'after',int(((face*raw.mean(1)).sum(1)<0).sum()))
    m.normals_split_custom_set(raw.reshape(-1,3).tolist())
    m.update()
def attach(m,n,data):
    layer=m.uv_layers.new(name='Zone02',do_init=False)
    layer.data.foreach_set('uv',np.asarray(data[n]/2048,'f').ravel())
    m.uv_layers.active_index=0
    m.update()
def prepare(obs,out):
    z=np.load(out/'Sash.npz')
    pixels=tex('Cloth')[1][:,:,:3]
    np.save(out/'cloth.npy',pixels)
    for n in belt:
        m=obs[n].data
        coords=coord(m.vertices)
        ids=loops(m)
        tri=ids.reshape(-1,3)
        shape(m,n)
        attach(m,n,z)
        orig,target,t,b=lib['tangent'](m,z[n+'_faces'])
        raw=np.empty((len(coords),3),'f')
        m.vertices.foreach_get('normal',raw.ravel())
        ao=occ(coords,tri,raw)[tri]
        uv0=uv(m).reshape(-1,3,2)
        np.savez(out/(n+'.npz'),n=orig.reshape(-1,3,3),nr=target.reshape(-1,3,3),t=t.reshape(-1,3,3),b=b.reshape(-1,3,3),source=uv0,ao=ao)
    # Vertices and loop normals of the existing face are used to attenuate transfer only at the submental fold.
    m=obs['QY_Head_H35'].data
    x,y,z0=coord(m.vertices).T
    jaw=ramp(34,17,abs(x))*ramp(1498,1478,z0)*ramp(1450,1462,z0)*ramp(-38,-65,y)
    np.save(out/'chin.npy',jaw[loops(m)].reshape(-1,3)[lib['zones']['QY_Head_H35_faces']])
if __name__=='__main__':
    dst=Path(sys.argv[-1])
    if sys.argv[-2]=='extract':export(read(),dst)
    else:prepare(read(),dst)
