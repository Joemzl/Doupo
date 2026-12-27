"""ART-29 Hem03. Blender 5.3. Offline, append deltas only to disposable TA Preview keys."""
from pathlib import Path
import hashlib
import json
import bpy
import numpy as np

NAMES = ('QY_FrontFlap', 'QY_Facing_L', 'QY_Lining_L')
HEM02 = 'd41c17353a0323e33ddc226d7faf700cfef1f718b4642280cb1f7819b85edcfc'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def coords(data):
    a = np.empty(len(data)*3, np.float32)
    data.foreach_get("co", a)
    return a.reshape(-1, 3).astype(float)*1000


def identity(o):
    m = o.data
    loops = np.empty(len(m.loops), '<i4')
    m.loops.foreach_get('vertex_index', loops)
    lengths=np.empty(len(m.polygons), "<i4")
    m.polygons.foreach_get("loop_total", lengths)
    def sha(a):
        return hashlib.sha256(a.tobytes()).hexdigest()
    uv = {}
    for layer in m.uv_layers:
        a = np.empty(len(loops)*2, '<f4')
        layer.data.foreach_get('uv', a)
        uv[layer.name] = sha(a)
    return dict(vertices=len(m.vertices), faces=len(m.polygons), loops_sha256=sha(np.r_[lengths,loops]),
                xyz_sha256=sha((coords(m.vertices)*.001).astype('<f4')), uv_sha256=uv)


def ramp(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def sculpt(rest):
    p={n:np.zeros_like(rest[n]) for n in NAMES}
    n='QY_FrontFlap'
    x,y,z=rest[n].T
    q=p[n]
    # Allow the front hem to fall between the raised thighs. Leave the high outboard arc.
    fall=ramp(-80,-1,x)*ramp(97,27,x)*ramp(925,788,z)
    q[:,1]+=fall*81
    q[:,2]-=fall*112
    # Turn the inside edge of the overlap back. Keep the free white binding legible.
    n='QY_Facing_L'
    x,y,z=rest[n].T
    q=p[n]
    t=ramp(1042,967,z)*ramp(831,887,z)
    q[:,0]+=t*3.7
    q[:,1]-=t*2.2
    q[:,2]+=t*3.7*ramp(-38,-103,y)
    # Fit the inner seam to the upper thigh from the inside. Neither end ring is moved.
    n='QY_Lining_L'
    q=p[n]
    row,col=np.divmod(np.arange(len(q)),40)
    assert len(q)==520
    u=np.sin(row*np.pi/12)**2
    u[(row==0)|(row==12)]=0
    a=col*np.pi/20
    q[:,0]-=u*(7*np.sin(a))
    q[:,1]+=u*6*np.cos(a)
    return p




def amount(hip):
    degree, drift, _ = hip
    return float(ramp(42,76,degree)*ramp(.03,.19,drift))


def build(source, dest):
    assert digest(source)==HEM02
    assert not bpy.data.objects[:], 'Start with --factory-startup and an empty scene'
    dest.mkdir(exist_ok=False)
    with bpy.data.libraries.load(str(source), link=False) as (src,dst):
        dst.objects=list(NAMES)
    objects=dict(zip(NAMES,dst.objects))
    rest={n:coords(o.data.vertices) for n,o in objects.items()}
    delta=sculpt(rest)
    manifest={}
    for n,o in objects.items():
        bpy.context.scene.collection.objects.link(o)
        assert o.name==n and o.matrix_world.is_identity and not o.modifiers
        manifest[n]=dict(identity=identity(o))
        o.shape_key_clear()
        o.shape_key_add(name='Basis',from_mix=False)
        key=o.shape_key_add(name='Hem03',from_mix=False)
        key.data.foreach_set('co',np.ascontiguousarray((rest[n]+delta[n])*.001,np.float32).ravel())
        key.value=0.
        o['usage']='Study delta in pelvis axes. Do not stack on a rig.'
    path=dest/'Hem03.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    assert len(bpy.data.objects)==3 and not bpy.data.armatures[:]
    for n in NAMES:
        o=bpy.data.objects[n]
        assert identity(o)==manifest[n]['identity']
        key=o.data.shape_keys.key_blocks['Hem03']
        measured=coords(key.data)-rest[n]
        assert key.value==0 and abs(measured-delta[n]).max()<.0001
        ids=np.flatnonzero(np.any(measured!=0,axis=1))
        manifest[n].update(changed=len(ids),ids=ids.tolist(),
                           max_mm=round(float(np.linalg.norm(measured,axis=1).max()),4))
    result=dict(source=HEM02,library=digest(path),pieces=manifest)
    (dest/'index.json').write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf8')


def prepare(base, folder):
    """Only call once in memory after TA init. Verify each mesh before allowing any writes."""
    info=json.loads((folder/'index.json').read_bytes())
    path=folder/'Hem03.blend'
    assert digest(path)==info['library'] and info['source']==HEM02
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.meshes=list(src.meshes)
    delta={}
    for n in NAMES:
        o,key,xyz,w=base[n[3:]]
        data=info['pieces'][n]
        assert o.name==n and identity(o)==data['identity'], (n,identity(o),data['identity'])
        assert key.name=='Preview' and key.value==1 and o.matrix_world.is_identity
        m,=[m for m in dst.meshes if len(m.vertices)==len(xyz)]
        assert np.array_equal(coords(m.vertices),xyz)
        d=coords(m.shape_keys.key_blocks['Hem03'].data)-xyz
        assert np.flatnonzero(np.any(d!=0,axis=1)).tolist()==data['ids']
        delta[n]=d
    for m in dst.meshes:
        bpy.data.meshes.remove(m)
    return delta


def apply_once(base, matrix, delta, hip):
    """Call exactly once *after each* fresh update(14). No rig, weight or action edits."""
    a=amount(hip)
    rel=np.linalg.inv(matrix('pelvis'))
    rots=np.stack([np.eye(3)]+[(rel@matrix(k))[:3,:3] for k in ('thigh_l','thigh_r')])
    for n in NAMES:
        o,key,_,w=base[n[3:]]
        d=delta[n]
        if n=='QY_Lining_L':
            # The upper thigh rolls past horizontal. Turn the *inner* fold toward
            # the front with the leg. Both seam rings remain fixed.
            t=ramp(86,96,hip[0])
            d=d*np.array([1.+t,1.-2*t,1.])
        if n=='QY_FrontFlap':
            if not a:
                continue
            mix=(w@rots.reshape(3,9)).reshape(-1,3,3)
            d=np.linalg.solve(mix,(a*d)[:,:,None])[:,:,0]
        p=coords(key.data)+d
        key.data.foreach_set('co',np.ascontiguousarray(p*.001,np.float32).ravel())
        o.data.update()
    bpy.context.view_layer.update()
    return a


if __name__=='__main__':
    import sys
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(*map(lambda p:Path(p).resolve(),sys.argv[-2:]))
