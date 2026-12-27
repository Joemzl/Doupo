"""Isolate the tunic-to-belt seam. In memory only. Never save the rig."""
from pathlib import Path
import sys,json,runpy,math,hashlib
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

ctx=runpy.run_path(str(Path(__file__).with_name('surface_views.py')))
out=ctx['folder']
out.mkdir(exist_ok=False)
ctx['studio']()
rig,sc,items=[ctx[k] for k in ('rig','sc','objects')]
shirt,belt=items['Tunic'],items['Belt']
lookup={v.co[:]:v.index for v in shirt.data.vertices}
def seam(piece):
    return [(lookup[v.co[:]],v.index) for v in piece.data.vertices if v.co[:] in lookup]
pairs=seam(belt)
assert len(pairs)==180
high=max(shirt.data.vertices[i].co.z for i,j in pairs)
low=min(shirt.data.vertices[i].co.z for name in ('Sleeve_L','Sleeve_R','Collar') for i,j in seam(items[name]))
end=min(1.175,low-.003)
assert end>high
print('ramp',high,end,low)


def trial():
    pelvis=shirt.vertex_groups.get('pelvis') or shirt.vertex_groups.new(name='pelvis')
    count=0
    for v in shirt.data.vertices:
        if v.co.z>=end:continue
        w=max(0,min(1,(v.co.z-high)/(end-high)))
        w=w*w*(3-2*w)
        vg=[(shirt.vertex_groups[g.group],g.weight) for g in v.groups if shirt.vertex_groups[g.group].name in rig.pose.bones]
        assert abs(sum(val for _,val in vg)-1)<1.e-5
        assert len(vg)<=3 and all(g.name!='pelvis' for g,_ in vg)
        for g,val in vg:
            if w*val<1.e-9:g.remove([v.index])
            else:g.add([v.index],w*val,'REPLACE')
        pelvis.add([v.index],1-w,'REPLACE')
        count+=1
    shirt.data.update()
    bpy.context.view_layer.update()
    return count


def inspect():
    dep=bpy.context.evaluated_depsgraph_get()
    a=shirt.evaluated_get(dep).data.vertices
    t=BVHTree.FromObject(shirt,dep)
    result={}
    for name in ('Belt','Sleeve_R','Sleeve_L','Collar'):
        o=items[name]
        b=o.evaluated_get(dep).data.vertices
        values=[1000*(a[i].co-b[j].co).length for i,j in seam(o)]
        result[name]=dict(pairs=len(values),over1=sum(v>1 for v in values),peak_mm=max(values),
                         touching_triangles=len(t.overlap(BVHTree.FromObject(o,dep))))
    return result


def draw(views,k,side):
    ctx['aim'](*views[k])
    sc.render.filepath=str(out/(k+'_'+side+'.png'))
    bpy.ops.render.render(write_still=True)


anim=ctx['action_file'].parent
spec=json.loads((anim/'take.json').read_text())
actions=[]
for key,time in [('DodgeRight',.13),('DodgeBack',.166),('Run',.1),('RunBack',.2)]:
    name='A_QY_'+key
    filename=spec['clips'][name]['file']
    p=anim/filename
    assert hashlib.sha256(p.read_bytes()).hexdigest()==spec['sha256'][filename]
    with bpy.data.libraries.load(str(p),link=False) as (src,data):
        data.actions=[name]
    actions.append((key,time,data.actions[0]))
result=dict(start_m=high,end_m=end,shirt_pairs=pairs)
for stage in ('1Before','2After'):
    if stage=='2After':result['affected']=trial()
    result[stage]=rows={}
    ctx['pose'](False)
    rows['rest']=inspect()
    for key,t,action in actions:
        ad=rig.animation_data_create()
        ad.action=action
        ad.action_slot=action.slots[0]
        f=1+60*t
        sc.frame_set(int(f),subframe=f%1)
        bpy.context.view_layer.update()
        rows[key]=inspect()
        if key=='DodgeRight':
            dep=bpy.context.evaluated_depsgraph_get()
            pts=belt.evaluated_get(dep).data.vertices
            center=sum((v.co for v in pts),pts[0].co*0)/len(pts)
            view={'Belt':(center,(-.75,1,.12),.33),'Front':(center,(.45,-1,.12),.33)}
            for label in view:draw(view,label,stage)
    for key,data in rows.items():print(stage,key,data['Belt'])
    if stage=='2After':
        assert max(v['peak_mm'] for item in rows.values() for v in item.values())<.001
(out/'weights.json').write_text(json.dumps(result,indent=1)+'\n',encoding='utf8')
