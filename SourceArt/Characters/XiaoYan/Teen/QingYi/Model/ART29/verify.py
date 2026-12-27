"""Verify the released triangle list and the morph channel roster. Does not save a scene."""
import bpy, hashlib, json, sys, runpy
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import math


def head_sweep(adapt=False):
    # Geometric preview around QY_01 head pivot, not the TA's animation weights.
    body=bpy.data.objects
    h,c=body['QY_Head_H35'],body['QY_Collar']
    def geom(o):
        return np.array([o.matrix_world@v.co for v in o.data.vertices]),np.array([t.vertices[:] for t in o.data.loop_triangles])
    p,f=geom(h)
    q,g=geom(c)
    pivot=np.array([0,-.008,1.515])
    def ramp(a,b,t):
        t=np.clip((t-a)/(b-a),0,1)
        return t*t*(3-2*t)
    w=np.maximum(ramp(1.411,1.515,p[:,2]),ramp(.042,.063,np.hypot(p[:,0],p[:,1]+.004)))[:,None]
    if adapt:
        w=np.maximum(ramp(1.466,1.515,p[:,2]),ramp(.055,.072,np.hypot(p[:,0],p[:,1]+.004)))[:,None]
    rise=ramp(.028,.122,abs(q[:,0]))[:,None]
    results={}
    for name,yaw,pitch,shrug in [
        ('Neutral',0,0,0),('TurnL',45,0,0),('TurnR',-45,0,0),
        ('Down',0,20,0),('Up',0,-20,0),('Shrug',0,0,.03),
        ('DownL',45,20,0),('DownR',-45,20,0),('UpL',45,-20,0),('UpR',-45,-20,0),('DownShrug',0,20,.03)]:
        rot=Matrix.Rotation(math.radians(yaw),3,'Z')@Matrix.Rotation(math.radians(pitch),3,'X')
        shifted=p+w*((p-pivot)@np.array(rot).T+pivot-p)
        collar=q+rise*[0,0,shrug]
        if adapt:
            flare=ramp(1.415,1.457,q[:,2])*ramp(-.012,-.048,q[:,1])*ramp(.022,.048,abs(q[:,0]))
            collar[:,2]-=.012*flare*max(0,pitch/20)*min(1,abs(yaw)/35)
        ct=BVHTree.FromPolygons(collar,g,all_triangles=True)
        ht=BVHTree.FromPolygons(shifted,f,all_triangles=True)
        pairs=ct.overlap(ht)
        pt=shifted[f[[j for i,j in pairs]]].reshape(-1,3)
        results[name]={'triangle_pairs':len(pairs),'bbox_mm':[(v*1000).round(1).tolist() for v in [pt.min(0),pt.max(0)]] if pairs else []}
    return results


def verify(root):
    fit=json.loads((root/'fit.json').read_bytes())
    proof={}
    for name,sha in fit['blend_sha256'].items():
        path=root/name
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
        bpy.ops.wm.open_mainfile(filepath=str(path))
        meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
        keys={}
        for o in meshes:
            current=np.array([o.matrix_world@v.co for v in o.data.vertices],dtype='<f4')
            assert hashlib.sha256(current.tobytes()).hexdigest()==fit['meshes'][o.name]['vertex_sha256']
            if name.endswith('Tri.blend'):
                f=np.asarray([p.vertices[:] for p in o.data.polygons],dtype='<i4')
                assert f.shape[1]==3
                assert hashlib.sha256(f.tobytes()).hexdigest()==fit['triangle_lock'][o.name]
            if o.data.shape_keys:
                key=o.data.shape_keys.key_blocks[1]
                keys[o.name]=key.name
                assert any((v.co-w.co).length>1e-5 for v,w in zip(o.data.vertices,key.data))
            assert o.data.uv_layers
        assert len(meshes)==60 and len(keys)==18
        proof[name]=dict(meshes=len(meshes),keys=keys,
                         packed_maps=len([im for im in bpy.data.images if im.packed_file]))
    if 'QY_A_Tri.blend' in proof:
        proof['preview']=head_sweep()
        proof['preview_alternative']=head_sweep(True)
    return proof


if __name__=='__main__':
    base,output=[Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]]
    result=verify(base)
    print(result.get('preview'))
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
