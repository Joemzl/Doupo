"""ART-29 trial only. Pinned TA 307af89 pre-export mesh and 18 degree compressed poses."""
import bpy, ast, math, sys, csv, runpy, json, hashlib, time
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
folder=Path(sys.argv[-2]).resolve()
out=Path(sys.argv[-1]).resolve()
out.mkdir(exist_ok=False)
def read(path,h):
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==h,path
    return data
read(Path(bpy.data.filepath),'dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e')
model=read(folder/'fit_wear.py','2c652d033230d5992d0192d2d57f028aa88de75d35d795fc035be5057ef61268').decode()
check=read(folder/'wear_check.py','02dbbd5ccf8aa7cf87b2f525ac993be7a3e5ac626f8d3a29dc48d1c278365fd9')
cold=json.loads(read(folder/'compressed.json','18cda2153e25c5e91b0056745ae9ebcdabb0e172792d402f672e90eb423dba4c'))
c3=json.loads(read(folder/'c3dodge.json','79817968444752d73565b29fa5331ab538b111368eed58ee65b2f0852342b133'))
arm=json.loads(read(folder/'c3poses.json','b06782589298c19667f6c884d98dad0b26be4742d04587646ca3749235d26fee'))
obj=obs=bpy.data.objects
rig=obj['Armature']
scene=bpy.context.scene
for k in rig.keys():
    if k.startswith(('Test_','Look')):rig[k]=0.
runpy.run_path(str(root/'hem_preview_color.py'))['sync_materials']()
def r(x,a,b):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def matrix(n):
    p=rig.pose.bones[n]
    return np.array(p.matrix@p.bone.matrix_local.inverted())
def arr(v,k,n):
    a=np.empty((len(v),n),np.float32)
    v.foreach_get(k,a.ravel())
    return a
def read_xyz(o):
    return arr(o.data.vertices,'co',3).astype(float)*1000
raw=read_xyz(obj['QY_Tail_L'])
shirt=obj['QY_Tunic']
co={v.co[:]:v.index for v in shirt.data.vertices}
start=max(v.co.z for v in obj['QY_Belt'].data.vertices if v.co[:] in co)
shirt.vertex_groups.new(name='pelvis')
for v in shirt.data.vertices:
    if v.co.z>=1.175:continue
    factor=r(v.co.z,start,1.175)
    for i,w in [(g.group,g.weight) for g in v.groups]:
        shirt.vertex_groups[i].add([v.index],float(factor*w),'REPLACE')
    shirt.vertex_groups['pelvis'].add([v.index],float(1-factor),'REPLACE')
names=['QY_'+n for n in ['FrontFlap','BackFlap','Facing_L','FacingRear_L','Lining_L','Trouser_L','Trouser_R','Tail_L']]
parts={}
for n in names:
    o=obj[n]
    key=o.shape_key_add(name='Preview',from_mix=False)
    key.value=1
    parts[n[3:]]=(o,key,read_xyz(o),None)
lib=runpy.run_path(str(root/'hem_b03.py'))
delta=lib['prepare'](parts,root/'Assembly/Hem03')
source=root
batch={'digest':lib['digest']}
fit={'ramp':r}
b={'pieces':names}
# Only execute the in-memory mesh setup of the hash-pinned script, never its imports, copying or export.
r=lambda a,b,x:fit['ramp'](x,a,b)
exec(model[model.index('def shape('):model.index('if __name__')])
r=fit['ramp']
to_bl=Matrix(((0,-.01,0,0),(-.01,0,0,0),(0,0,.01,0),(0,0,0,1)))
tree=ast.parse(check)
tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ('drive','watch_hand','ue','readback')]
exec(compile(tree,'wear_check.py','exec'))
tracks={k:(.2 if k in ('RunStart','RunStop') else .6,[]) for k in ['Run','RunStart','RunStop','RunLeft','RunRight','RunBack']}
readback({**arm,**{'A_QY_'+k:cold['A_QY_'+k] for k in ['RunStop','RunLeft','RunRight','RunBack']}})
# TA C3 DodgeBack includes a denser readback. Use 5/24 s for f69.
def dodge():
    pose=min(c3['A_QY_DodgeBack'].items(),key=lambda t:abs(float(t[0])-5/24))
    print('DodgeBack',pose[0])
    world={p.name:to_bl@ue(pose[1][p.name])@ue(cold['rest'][p.name]).inverted()@to_bl.inverted()@p.bone.matrix_local for p in rig.pose.bones}
    for p in rig.pose.bones:
        v=world[p.name]
        if p.parent:v=p.parent.bone.matrix_local@world[p.parent.name].inverted()@v
        m=p.bone.matrix_local.inverted()@v
        p.rotation_quaternion=m.to_quaternion()
        p.location=m.translation
    rig['Fist_L'],rig['Fist_R']=.12,.78
def pose(i,mix=None):
    if i<0:dodge()
    else:
        t=i/120
        if mix:
            other,a=mix
            seq=tracks['Run'][1][i]
            ref=tracks[other][1][i]
        else:
            k='RunStart' if i<24 else 'Run' if i<132 else 'RunStop'
            seq=tracks[k][1][i if i<24 else (i+12)%72 if i<132 else i-132]
        for n,(q,v) in seq.items():
            p=rig.pose.bones[n]
            p.rotation_quaternion=q.slerp(ref[n][0],a) if mix else q
            p.location=v.lerp(ref[n][1],a) if mix else v
        rig['Fist_L']=rig['Fist_R']=float(.58 if mix else .58*min(r(t,0,.08),r(t,1.3,1.18)))
    rig.update_tag()
    bpy.context.view_layer.update()
    return drive()
state={'pairs':pairs}
pairs=np.array(pairs)
verts=np.array([f.vertices[:] for f in tail.data.polygons])
edges=np.array([e.vertices[:] for e in tail.data.edges])
u,v=edges.T
length=np.linalg.norm(raw[u]-raw[v],axis=1)
def evaluated(o):
    return read_xyz(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
def stats():
    p=evaluated(tail)
    gap=np.linalg.norm(p[pairs[:,0]]-evaluated(belt)[pairs[:,1]],axis=1)
    ratio=np.linalg.norm(p[u]-p[v],axis=1)/length
    j=ratio.argmax()
    return p,ratio,dict(gap=float(gap.max()),peak=float(ratio[j]),edge=edges[j].tolist(),
                        length=float(length[j]),count=int(sum(ratio>2)),minimum=float(ratio.min()))

keys=tail.data.shape_keys.key_blocks
saved={k.name:arr(k.data,'co',3).astype(float)*1000 for k in keys}
profile=np.ones(len(raw))
with (root/'Assembly/PreflightB/falloff.csv').open() as f:
    for row in csv.DictReader(f):profile[int(row['id'])]=float(row['w24'])
def soften(soft):
    for key in keys:
        target=saved[key.name]
        if soft:target=raw+(target-raw)*profile[:,None]
        key.data.foreach_set('co',np.ascontiguousarray(target*.001,np.float32).ravel())
        if key.name=='Basis':
            tail.data.vertices.foreach_set('co',np.ascontiguousarray(target*.001,np.float32).ravel())
    tail.data.update()
    bpy.context.view_layer.update()

def pants_probe():
    from mathutils import geometry
    helpers=ast.parse(check)
    helpers.body=[f for f in helpers.body if isinstance(f,ast.FunctionDef) and f.name in ('visible','crossing')]
    ctx=dict(body=obj,scene=scene,bpy=bpy,Vector=Vector,geometry=geometry,BVHTree=BVHTree)
    exec(compile(helpers,'wear_check.py','exec'),ctx)
    results={}
    for soft in (False,True):
        soften(soft)
        for i in (68,70,90,-1):
            pose(i)
            result=ctx['visible']([('QY_Tail_L','QY_'+n) for n in ('Trouser_L','Trouser_R','Belt','Facing_L','Lining_L')])
            results[('W24' if soft else 'TA')+str(i)]=result
            print(soft,i,[(n,x['segments'],x.get('player',0)) for n,x in result.items()])
    (out/'contacts.json').write_text(json.dumps(results,indent=1)+'\n',encoding='utf8')


if '--contacts' in sys.argv:
    pants_probe()
    sys.exit(0)

rows=[]
for soft in (False,True):
    soften(soft)
    def record(label,i,mi=None):
        w=pose(i,mi)
        p,ratio,s=stats()
        hits=watch_hand()
        rows.append(dict(version='w24' if soft else 'TA',label=label,i=i,**s,hand=sum(hits.values()),hits=hits))
    for j in range(157):
        record('Run',j)
    record('DodgeBack',-1)
    for n in ('RunLeft','RunRight','RunBack'):
        for j in range(73):
            for k,x in enumerate((j/72,.5,1-j/72)):
                record(n+str(k),j,(n,x))
    with (out/'sweep.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(rows[-1]['version'],max(rows[-815:],key=lambda r:r['peak']),sum(bool(r['hits']) for r in rows[-815:]),flush=True)

def studio():
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=3
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=2
    sc.render.use_persistent_data=True
    sc.render.resolution_x=sc.render.resolution_y=512
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new('Trial')
    sc.world.color=(.15,.18,.22)
    cam=bpy.data.objects.new('Study',bpy.data.cameras.new('Study'))
    sc.collection.objects.link(cam)
    cam.data.type='ORTHO'
    sc.camera=cam
    for i,(loc,power) in enumerate([((-2,-3,4),270),((3,-2,2.3),130),((1,1,3),155)]):
        light=bpy.data.objects.new(str(i),bpy.data.lights.new(str(i),'AREA'))
        sc.collection.objects.link(light)
        light.data.energy,light.data.size=power,2.2
        light.location=loc
        light.rotation_euler=(Vector((0,0,1.2))-light.location).to_track_quat('-Z','Y').to_euler()
    return sc



sc=studio()
sc.render.resolution_x=sc.render.resolution_y=400
sc.cycles.samples=5
marker=bpy.data.materials.new('Over2')
marker.use_nodes=True
nodes=marker.node_tree.nodes
glow=nodes.new('ShaderNodeEmission')
glow.inputs[0].default_value=(1,0,.12,1)
glow.inputs[1].default_value=2
marker.node_tree.links.new(glow.outputs[0],next(n for n in nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
m=tail.data
m.materials.append(marker)
base=np.array([f.material_index for f in m.polygons],dtype=np.int32)
views=dict(A=(1,-1,.15),B=(1,.42,.1),C=(.36,1,.22),D=(0,1,.05))
def render(cam,target,vec,file):
    cam.location=target+vec*2
    cam.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=.174
    sc.render.filepath=str(out/(file+'.png'))
    bpy.ops.render.render(write_still=True)
def mark(indices):
    a=base.copy()
    a[indices]=len(m.materials)-1
    m.polygons.foreach_set('material_index',a)
    m.update()
    bpy.context.view_layer.update()
def visible(p,ids,vec):
    dep=bpy.context.evaluated_depsgraph_get()
    found=[]
    for j in ids:
        tri=p[verts[j]]*.001
        pts=[tri.mean(axis=0),*(.75*tri+.25*tri.mean(axis=0))]
        for q in pts:
            ray=Vector(q)+vec*.8
            hit,loc,n,f,o,M=sc.ray_cast(dep,ray,-vec,distance=.801)
            if hit and o.name=='QY_Tail_L' and f==int(j):
                found.append(int(j))
                break
    return found
if '--tip' in sys.argv:
    soften(False)
    pose(-1)
    dep=bpy.context.evaluated_depsgraph_get()
    a=BVHTree.FromObject(tail,dep)
    bvh=BVHTree.FromObject(obj['QY_Trouser_L'],dep)
    hits=sorted({j for j,k in a.overlap(bvh)})
    point=Vector((.267565,-.150245,.401865))
    for label,axes in [('A',(1,-1,.15)),('B',(0,1,.05)),('C',(.36,1,.22))]:
        for j,indices in enumerate(([],hits)):
            mark(indices)
            render(sc.camera,point,Vector(axes).normalized(),'Tip'+label+str(j))
    sys.exit(0)

summary={}
for i in [68,69,70,90,-1]:
    label='D69' if i<0 else 'R'+str(i)
    for k,mode in enumerate(('TA','W24')):
        soften(k)
        w=pose(i)
        p,ratio,s=stats()
        ids=[f.index for f in m.polygons if any(ratio[m.loops[l].edge_index]>2 for l in f.loop_indices)]
        target=Vector(p[pairs[:,0]].mean(axis=0)*.001)+Vector((0,0,-.027))
        entry=summary[label+mode]=dict(**s,keys=w,faces=len(ids),hits=watch_hand())
        for view,axis in views.items():
            vec=Vector(axis).normalized()
            face=visible(p,ids,vec)
            stretch=[float(ratio[m.loops[l].edge_index]) for j in face for l in m.polygons[j].loop_indices]
            entry[view]=dict(ids=face,peak=max(stretch,default=0),
                             worst_edge_visible=any(set(s['edge']).issubset(verts[j]) for j in face))
            if i in (68,70,-1) and view!='D':
                mark([])
                render(sc.camera,target,vec,label+view+('3_soft' if k else '1_lock'))
                if not k:
                    mark(ids)
                    render(sc.camera,target,vec,label+view+'2_mark')
                    mark([])
        print(label,mode,len(ids),[len(entry[v]['ids']) for v in views],flush=True)
    (out/'visibility.json').write_text(json.dumps(summary,indent=1,default=float)+'\n',encoding='utf8')
