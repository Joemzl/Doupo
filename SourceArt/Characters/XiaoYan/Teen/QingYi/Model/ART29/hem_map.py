"""Export index correspondence without touching either QY source file."""
import bpy, sys, json, hashlib
from pathlib import Path
from mathutils.kdtree import KDTree

root=Path(__file__).resolve().parent/'Assembly'
hem=root/'HemStudy02'
fit=root/'FitA/QY_A_Tri.blend'
assert hashlib.sha256(fit.read_bytes()).hexdigest()=='77a802bb2a1b96dd3d173487109c459a068179e4421555076090f972ee603b59'
dest=Path(sys.argv[-1]).resolve()
assert not dest.exists()
sha=json.loads((hem/'contact.json').read_text())['sha256']
assert hashlib.sha256((hem/'Hem02.blend').read_bytes()).hexdigest()==sha
bpy.ops.wm.open_mainfile(filepath=str(hem/'Hem02.blend'))
trial=dict(bpy.data.objects.items())
base=['QY_FrontFlap','QY_BackFlap','QY_Tail_L','QY_Trouser_L','QY_Trouser_R']
with bpy.data.libraries.load(str(fit),link=False) as (available,data):
    data.objects=base+['QY_Belt']
original=dict(zip(base+['QY_Belt'],data.objects))
def coords(me):return [v.co[:] for v in me.vertices]
def uv(me):return [v.uv[:] for v in me.uv_layers.active.data]
def faces(me):return [f.vertices[:] for f in me.polygons]
def tree(me):
    result=KDTree(len(me.vertices))
    for v in me.vertices:result.insert(v.co,v.index)
    result.balance()
    return result
belt=tree(original['QY_Belt'].data)
out={'source':'c902ffd','trial':sha,'parts':{}}
for n,ob in trial.items():
    me=ob.data
    me.calc_loop_triangles()
    info=dict(vertices=len(me.vertices),triangles=len(me.loop_triangles),range_inclusive=[0,len(me.vertices)-1])
    info['map']='identity' if n in base else 'new'
    if n in base:
        a=original[n].data
        assert coords(a)==coords(me) and faces(a)==faces(me) and uv(a)==uv(me)
        assert [p.vector[:] for p in a.corner_normals]==[p.vector[:] for p in me.corner_normals]
    assert len(me.shape_keys.key_blocks)==15
    if 'Trouser' not in n:
        # Geometric candidates for pinning. The test blend itself contains no weights.
        info['waist_band']=[v.index for v in me.vertices if v.co.z>=1.042]
        info['belt_exact']=[]
        for i in info['waist_band']:
            p,j,d=belt.find(me.vertices[i].co)
            if d<.000001:info['belt_exact'].append([i,j])
    if n in ('QY_FrontFlap','QY_BackFlap'):
        info['side_window']=[v.index for v in me.vertices if v.co.x>.092 and -.105<v.co.y<.015 and v.co.z<1.042]
    if 'Facing' in n:
        rear='Rear' in n
        outer='QY_BackFlap' if rear else 'QY_FrontFlap'
        info['outer']=outer
        info['opening_edge']=[13*i+(0 if rear else 12) for i in range(36)]
        info['overlap_edge']=[13*i+(12 if rear else 0) for i in range(36)]
        near=tree(original[outer].data)
        info['overlap_to_nearest_outer_mm']=[]
        for i in info['overlap_edge']:
            p,j,d=near.find(me.vertices[i].co)
            info['overlap_to_nearest_outer_mm'].append([i,j,round(d*1000,2)])
    if 'Lining' in n:
        info['waist_loop']=list(range(40))
        info['thigh_loop']=list(range(480,520))
        info['front_sector']=list(range(10))+list(range(31,40))
        info['rear_sector']=list(range(11,30))
        info['row_stride']=40
    out['parts'][n]=info
    print(n,info['map'],info['vertices'],info['triangles'],len(info.get('belt_exact',[])))
dest.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
