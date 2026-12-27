"""ART-29 Wear02 right thigh cross-check on a disposable FitB copy."""
from pathlib import Path
import hashlib
root=Path(__file__).resolve().parent
fixture=(root/'hem_right_test.py').read_bytes()
assert hashlib.sha256(fixture).hexdigest()=='ea7bf4e496ca9306aac78ab9b001a0892b11fb5856de83638744b84a00ed44f3'
exec(fixture.decode().split('\nframes=[')[0])
from collections import Counter
case=folder/'Circle02'
poses=json.loads(read(case/'circle.json','08a403c5bfdd731393e05139d0a6198aa3d5dc3b4cf4438efcb86b824862926d'))
for k in poses:tracks[k[5:]]=(.5 if k.endswith('066') else .4,None)
# Same component-to-local reconstruction as the pinned fixture, at 60 Hz for Circle.
adapt=ast.parse(check.decode().replace('round(dur*120)','round(dur*(60 if k.startswith("Circle") else 120))'))
adapt.body=[f for f in adapt.body if isinstance(f,ast.FunctionDef) and f.name=='readback']
exec(compile(adapt,'Circle60','exec'))
readback(poses)
readback(json.loads(read(case/'run.json','c4a9aba6781ed01db2da154514b6492717910906372fb5b499fd2684caa66ef5')))
def sample(k,t):
    d,seq=tracks[k]
    q=min(1,max(0,t/d))*(len(seq)-1)
    i=min(int(q),len(seq)-2)
    return interpolate(seq[i],seq[i+1],q-i)
def interpolate(a,b,f):
    return {k:(q.slerp(b[k][0],f),t.lerp(b[k][1],f)) for k,(q,t) in a.items()}
def assign(row):
    for n,(q,p) in row.items():
        bone=rig.pose.bones[n]
        bone.rotation_quaternion=q
        bone.location=p
    set_face(0,0,0,.58,.58)
    return drive()
def start():
    ctx['relief']()
    library['replace_trial'](front,root/'Assembly/Hem04/Front.npz')
    offset=.006*r(raw[:,2],800,640)
    for k in tail.data.shape_keys.key_blocks:
        p=arr(k.data,'co',3)
        p[:,0]+=offset
        k.data.foreach_set('co',p.ravel())
        if k.name=='Basis':tail.data.vertices.foreach_set('co',p.ravel())
    tail.data.update()
    bpy.context.view_layer.update()
def action(tag):
    i=int(tag[1:])
    if tag[0]=='D':return film_pose(671+i-9)[0]
    return assign(sample('Run',((i-117)/30+.1)%.6))
def circle(side,radius,i):
    u=i/{66:60,82:54,95:48,108:48}[radius]
    return assign(interpolate(sample('Circle'+side+'066',u*.5),sample('Circle'+side+'108',u*.4),(radius-66)/42))
cam=Vector((1.05,1.8,1.01))
orient=(Vector((.12,0,.78))-cam).to_track_quat('-Z','Y').to_matrix()
s=math.tan(math.radians(12.5))/384
def pick(tag):
    dg=bpy.context.evaluated_depsgraph_get()
    trees={n:BVHTree.FromObject(obj[n],dg) for n in names}
    d=0 if tag.startswith('D') else 33
    hits=[]
    for iy in range(443-d,465-d):
        for ix in range(430,505):
            direction=orient@Vector((s*(ix+.5-384),s*(383.5-iy),-1))
            cuts=[]
            for n,t in trees.items():
                co,no,idx,dist=t.ray_cast(cam,direction)
                if co is not None:cuts.append((dist,n,idx))
            if cuts:hits.append([ix,iy,*min(cuts)[1:]])
    return hits
start()
right=obj['QY_Trouser_R']
mesh=right.data
v=read_xyz(right)
tri=np.array([p.vertices[:] for p in mesh.polygons])
front_tri=np.array([p.vertices[:] for p in front.data.polygons])
q0={k.name:arr(k.data,'co',3)*1000 for k in mesh.shape_keys.key_blocks}

data={}
for tag in ('D012','D013','D014','R136','R137','R138'):
    w=action(tag)
    hits=pick(tag)
    dep=bpy.context.evaluated_depsgraph_get()
    contacts=BVHTree.FromObject(right,dep).overlap(BVHTree.FromObject(front,dep))
    data[tag]=dict(weights=w,counts=dict(Counter(i[2] for i in hits)),leftmost=sorted(hits)[:5],contacts=len(contacts),
        tip=evaluated(right)[5837].round(3).tolist(),tip_hits=sum(1 for i in hits if i[2]==right.name and 5837 in tri[i[3]]))
for radius,j in [(66,0),(82,40),(95,36),(108,36)]:
    w=circle('R',radius,j)
    dep=bpy.context.evaluated_depsgraph_get()
    contacts=BVHTree.FromObject(right,dep).overlap(BVHTree.FromObject(front,dep))
    gr=np.array(contacts)
    pts=v[np.unique(tri[gr[:,0]])]
    data['R%d_%d'%(radius,j)]=dict(weights=w,contacts=len(contacts),minimum=pts.min(0).round(2).tolist(),
         maximum=pts.max(0).round(2).tolist(),tip=bool(5837 in tri[gr[:,0]]))
(out/'right.json').write_text(json.dumps(data,indent=1)+'\n')
