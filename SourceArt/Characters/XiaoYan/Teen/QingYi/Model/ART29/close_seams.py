"""Read-only FitB and Hem03 study. Run from a private copy, no saved mesh."""
from pathlib import Path
import sys,hashlib,time,json,runpy,csv,math
import numpy as np
import bpy

root=Path(__file__).resolve().parent
obs=bpy.data.objects
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'
cuts=dict(Sleeve_R=(7614,3947), Sleeve_L=(7338,3807), Cuff_R=(4766,2519),
          Cuff_L=(4764,2518), Collar=(5788,3114), Tail_L=(7555,3873),
          FrontFlap=(12470,6557), BackFlap=(8860,4662))

from mathutils.bvhtree import BVHTree
import ast
folder=Path(sys.argv[-2]).resolve()
out=Path(sys.argv[-1]).resolve()
assert hashlib.sha256((folder/'panels.npz').read_bytes()).hexdigest()=='fe28b4e325083b6a773f78a1147c3ff65cec1834dae8a80eddac4fde7b590254'
assert hashlib.sha256((folder/'closearm.csv').read_bytes()).hexdigest()=='f7d26335a2e4d335f7a41dc07140a4834d3b6c9a93e23613b6732acf05c8a5fb'
rig=obs['Armature']
pieces=['QY_'+p for p in ('FrontFlap','Facing_L','Tail_L','Lining_L')]
hand=['QY_Palm_L']+['Digit_'+n+'_L' for n in ('Thumb','Index','Middle','Ring','Pinky')]
# Reuse local Hem03 test helpers only, without running its Swing track or output code.
script=root/'hem_b03_test.py'
tree=ast.parse(script.read_bytes())
tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ('xyz','ramp','matrix','init_movie')]
assert len(tree.body)==4
exec(compile(tree,script.name,'exec'))
def load_tracks():
    rows={}
    ad=rig.animation_data_create()
    for fn,keys,h in [('CloseArm.blend',['RunStartCloseArm','RunCloseArm'],'03367a3d05ce61f60170ee7bc1787cec602b18faa885e4241d879ac985e90d73'),
                      ('Ground_JumpB.blend',['RunStart','Run','RunStop'],'1173b2297ab824fec39b3eb70d17e35d1f8b6bd924d400230882bdac31a31258')]:
        path=folder/fn
        assert hashlib.sha256(path.read_bytes()).hexdigest()==h
        with bpy.data.libraries.load(str(path),link=False) as (src,dst):
            dst.actions=['A_QY_'+k for k in keys]
        for key,action in zip(keys,dst.actions):
            ad.action=action
            ad.action_slot=action.slots[0]
            rows[key]=seq=[]
            for i in range(round(60*action['duration_s'])+1):
                bpy.context.scene.frame_set(i+1)
                seq.append({b.name:(b.rotation_quaternion.normalized(),b.location.copy()) for b in rig.pose.bones})
        ad.action=None
    return rows


def live(t,new=True):
    k='RunStart' if t<.2 else 'Run' if t<1.1 else 'RunStop'
    if new and t<1.1:k+='CloseArm'
    u=(t if t<.2 else (t+.1)%.6 if t<1.1 else t-1.1)*60
    frames=tracks[k]
    i=min(int(u),len(frames)-2)
    for n,(rot,v) in frames[i].items():
        bone=rig.pose.bones[n]
        bone.rotation_quaternion=rot.slerp(frames[i+1][n][0],u-i)
        bone.location=v.lerp(frames[i+1][n][1],u-i)
    for n in rig.keys():
        if n.startswith(('Test_','Look')):rig[n]=0.
    rig['Fist_L']=rig['Fist_R']=float(.58*min(ramp(0,.08,t),ramp(1.3,1.18,t)))
    rig.update_tag()
    bpy.context.view_layer.update()
    hip=update(14)
    dep=bpy.context.evaluated_depsgraph_get()
    pelvis=matrix('pelvis')
    p={n:(xyz(obs[n].evaluated_get(dep).data.vertices)-pelvis[:3,3]*1000)@pelvis[:3,:3] for n in pieces}
    wrist=1000*(np.linalg.inv(pelvis)@np.array([*rig.pose.bones['hand_l'].head,1]))[:3]
    return p,hip,wrist


tracks=load_tracks()
update,cache=init_movie()

lib=runpy.run_path(str(root/'hem_b03.py'))
delta=lib['prepare'](cache,root/'Assembly/Hem03')
seams=json.loads((root/'Assembly/SurfaceB/results.json').read_bytes())['seams']['rest']
def indices(n):
    return np.asarray(seams[n]['pairs']).T
shirt,belt=indices('Tunic__Belt')
anchor,tail=indices('Belt__Tail_L')
assert len(tail)==50 and len(shirt)==180
def weights(name,ids):
    o=obs['QY_'+name]
    return [sum(g.weight for g in o.data.vertices[int(i)].groups if o.vertex_groups[g.group].name=='pelvis') for i in ids]
for n,ids in [('Tunic',shirt),('Belt',belt),('Tail_L',tail)]:
    w=weights(n,ids)
    print(n, min(w),max(w),len([x for x in w if x>.99999]))
assert np.array_equal(xyz(obs['QY_Belt'].data.vertices)[anchor],xyz(obs['QY_Tail_L'].data.vertices)[tail])
ref=list(csv.DictReader((folder/'closearm.csv').open()))

def ta_seam_reference():
    # Evaluate only the published Tail_L parameters on arrays, never touch TA keys or bones.
    # fit_wear.py snapshot 2c652d03, wear_check.py 02dbbd5c. Blender metres -> mm.
    o=obs['QY_Tail_L']
    raw=xyz(o.data.vertices)
    x,y,z=raw.T
    def sample(left=0,spread=0):
        angle=np.radians(left*.29)
        q=raw.copy()
        t=ramp(1045,964,z)
        q[:,0]+=(10+43*left/78)*t+7*ramp(1051,1033,z)+spread*ramp(1048,791,z)*172
        q[:,1]=-51+(y+51)*np.cos(angle)-(1045-z)*np.sin(angle)-5*t
        q[:,2]=1045-(1045-z)*np.cos(angle)-(y+51)*np.sin(angle)
        return (q*.001).astype('f').astype(float)*1000
    keys={'Basis':sample(),'Spread_L':sample(spread=1)}
    for a in (20,40,60,80,100):
        keys['Lift%d_L'%a]=sample(a)
    pairs=np.asarray(json.loads((root/'Assembly/HemStudy02/map.json').read_bytes())['parts']['QY_Tail_L']['belt_exact'])
    assert set(zip(tail,anchor))==set(map(tuple,pairs))
    locked=set(tail)
    edges=np.asarray([(a,b) for e in o.data.edges for a,b in [tuple(e.vertices)] if (a in locked)!=(b in locked)])
    def sizes(p):
        return np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)
    length=sizes(raw)
    def test(q):
        p=q.copy()
        p[tail]=raw[tail]
        stretch=sizes(p)/length
        k=stretch.argmax()
        return dict(pre=float(np.linalg.norm(q[tail]-raw[tail],axis=1).max()),
                    post=float(np.linalg.norm(p[tail]-raw[tail],axis=1).max()),
                    max_ratio=float(stretch[k]),min_ratio=float(stretch.min()),
                    edge=edges[k].tolist(),original_mm=float(length[k]),locked_mm=float(sizes(p)[k]))
    return keys,test,raw


keys,test,raw=ta_seam_reference()

def comparison(raw,tail):
    import heapq
    m=obs['QY_Tail_L'].data
    edges=np.array([e.vertices[:] for e in m.edges])
    u,v=edges.T
    lengths=np.linalg.norm(raw[u]-raw[v],axis=1)
    assert min(lengths)>0
    graph=[[] for _ in raw]
    for a,b,l in zip(u,v,lengths):
        graph[a].append((b,l))
        graph[b].append((a,l))
    distance=np.full(len(raw),np.inf)
    distance[tail]=0
    queue=[(0,a) for a in sorted(tail)]
    while queue:
        t,a=heapq.heappop(queue)
        if t>distance[a]:continue
        for b,length in graph[a]:
            if distance[b]>t+length:
                distance[b]=t+length
                heapq.heappush(queue,(t+length,b))
    variants={0:(distance>0).astype(float)}
    for mm in (24,36,52):
        variants[mm]=ramp(0,mm,distance)
    rows=[]
    def compare(i,q):
        for radius,w in variants.items():
            p=raw+(q-raw)*w[:,None]
            assert np.array_equal(p[tail],raw[tail])
            ratio=np.linalg.norm(p[u]-p[v],axis=1)/lengths
            j=ratio.argmax()
            rows.append([i,radius,float(ratio[j]),int(sum(ratio>2)),float(ratio.min()),
                         int(sum(ratio<.5)),int(u[j]),int(v[j]),float(lengths[j])])
    def save():
        with (out/'edge_test.csv').open('x',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['i','radius','max','over_2','min','below_half','v0','v1','original_mm'])
            w.writerows(rows)
        with (out/'falloff.csv').open('x',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['id','distance_mm','w24','w36','w52'])
            for i in np.flatnonzero(distance<52):
                w.writerow([i,round(distance[i],5),*[round(variants[mm][i],7) for mm in (24,36,52)]])
        for radius in variants:
            r=np.asarray([row for row in rows if row[1]==radius])
            print(radius,sum(variants[radius]<1),r[:,2:4].max(0),r[:,4].min(),r[:,5].max(),r[68])
    return compare,save


compare,save=comparison(raw,tail)
detail={'isolated':{k:test(q) for k,q in keys.items()}}
def inspect_pose(i,p,hip,wrist):
    rel=np.linalg.inv(matrix('pelvis'))
    d=-(rel@matrix('thigh_l'))[:3,2]
    tilt=np.clip(np.degrees(np.arctan2(-d[1],-d[2])),-50,100)
    w={'Spread_L':np.clip((d[0]-.085)/.43,0,1)}
    w.update({'Lift%d_L'%a:max(0,1-abs(tilt-a)/20) for a in (20,40,60,80,100)})
    q=keys['Basis'].copy()
    for k,weight in w.items():
        q+=weight*(keys[k]-keys['Basis'])
    compare(i,q)
    result=test(q)
    if i in [65,68,69,70,75,77,78,79,88,89,90,91,92,93,100]:
        weights={k:float(a) for k,a in w.items() if a}
        weights.update(HemFold=float(ramp(86,96,tilt)),HemDrop=float(ramp(42,76,tilt)*ramp(.03,.19,d[0])),Pass_L=hip[2])
        result.update(tilt=float(tilt),direction=d.tolist(),weights=weights,wrist=wrist.tolist(),
                      base3269=raw[3269].tolist(),original_offset=(p['QY_Tail_L'][3269]-raw[3269]).tolist(),
                      wear_offset=(q[3269]-raw[3269]).tolist())
        detail[i]=result
    return result

rows=[]
for i in range(157):
    p,hip,wrist=live(i/120)
    err=max(abs(wrist[j]-float(ref[i]['wrist'+c])) for j,c in enumerate('XYZ'))
    assert err<.03
    trial=inspect_pose(i,p,hip,wrist)
    a=lib['apply_once'](cache,matrix,delta,hip)
    dep=bpy.context.evaluated_depsgraph_get()
    def pos(n):
        return xyz(obs['QY_'+n].evaluated_get(dep).data.vertices)
    def gap(a,b):
        return np.linalg.norm(a-b,axis=1)
    beltXYZ=pos('Belt')
    unpinned=gap(pos('Tunic')[shirt],beltXYZ[belt])
    pel=matrix('pelvis')
    points=xyz(obs['QY_Tunic'].data.vertices)[shirt]
    same=gap(points@pel[:3,:3].T+1000*pel[:3,3],beltXYZ[belt])
    change=gap(pos('Tail_L')[tail],beltXYZ[anchor])
    targets=pieces+['QY_'+n for n in ('Tunic','Belt','Trouser_L','BackFlap','FacingRear_L','Head_H35')]
    trees=[BVHTree.FromObject(obs[n],dep) for n in targets]
    def contacts(keys,count=10):
        return sum(len(t.overlap(b)) for b in [BVHTree.FromObject(obs[n],dep) for n in keys] for t in trees[:count])
    hits=contacts(hand)
    cuff=contacts(['QY_Cuff_L'],4)
    forearm=contacts(['QY_Forearm_L'],4)
    rows.append(dict(i=i,hip=hip[0],fold=hip[2],drape=round(a,6),wrist_error=round(err,6),
                     palm=hits,cuff=cuff,forearm=forearm,shirt_max=round(max(unpinned),5),
                     shirt_pelvis_max=round(max(same),5),tail_mean=round(change.mean(),4),
                     tail_max=round(max(change),4),over_1mm=int(sum(change>1)),
                     belt_id=anchor[change.argmax()],tail_id=tail[change.argmax()],wear_pre=round(trial["pre"],5),wear_post=trial["post"],max_ratio=round(trial["max_ratio"],4)))
with (out/'close_seams.csv').open('x',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
(out/'conditions.json').write_text(json.dumps(detail,indent=2)+'\n',encoding='utf8')
save()
print({k:max(r[k] for r in rows) for k in rows[0]})
print(max(rows,key=lambda r:r['tail_max']))
