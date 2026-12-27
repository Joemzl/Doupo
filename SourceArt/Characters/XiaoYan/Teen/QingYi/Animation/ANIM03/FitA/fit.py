"""FitA measurement copy only. Run from ANIM-03 root using Blender background."""
import sys,math,bpy,json,hashlib,runpy
from pathlib import Path
from mathutils import Vector as Vec,Quaternion,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
src=here.parent
sys.path.insert(0,str(src))
from motion import distance,jump,clamp,ease,J,D
tmp=Path('Saved/Anim03/FitA').resolve()
file=tmp/'QY_01_FitA_TA10_v01.blend'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(file)=='5460c55826e2fed8b8fc3a00e29da56f4bc3389e67e54d80884fb94ff922159d'
bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
s=bpy.context.scene
rig=bpy.data.objects['Armature']
P=rig.pose.bones
obs={o.name.removeprefix('QY_'):o for o in s.objects if o.type=='MESH'}
assert len(P)==22 and len(obs)==60 and all(o.matrix_world.is_identity for o in obs.values())
assert sum(len(o.data.vertices) for o in obs.values())==155012
ad=rig.animation_data_create()
spec=json.loads((src/'take.json').read_text())
short=json.loads((src/'shorttakes.json').read_text())
meta={}
baked={}
for fn,h in {**spec['sha256'],short['source']:short['sha256']}.items():
    assert sha(src/fn)==h
    table=spec['clips'] if fn!=short['source'] else short['clips']
    names=[n for n,info in table.items() if info.get('file',fn)==fn]
    with bpy.data.libraries.load(str(src/fn)) as (a,b):
        b.actions=names.copy()
    for n,a in zip(names,b.actions):
        assert a.name==n
        k=n[5:]
        info=meta[k]=table[n]
        end=a['duration_s']
        count=info['samples']-1
        ad.action=a
        ad.action_slot=a.slots[0]
        frames=baked[k]=[]
        for j in range(count+1):
            f=1+60*end*j/count
            s.frame_set(int(f),subframe=f%1)
            assert rig.matrix_world.is_identity and P['root'].matrix_basis.is_identity
            frames.append({b.name:(b.rotation_quaternion.normalized(),b.location.copy()) for b in P})
ad.action=None
assert len(baked)==45
proto=Path('../WutanPrototype')/src.parents[1].relative_to(Path.cwd())/'Animation/hands.py'
hands=runpy.run_path(str(proto))['value']
upper={n for n in P.keys() if n.startswith(('spine','neck','head','clavicle','upperarm','lowerarm','hand'))}
def blend(a,b,w,mask=None):
    return {n:(r.slerp(b[n][0],w),v.lerp(b[n][1],w)) if mask is None or n in mask else (r,v) for n,(r,v) in a.items()}
def get(k,t):
    a=baked[k]
    x=clamp(t/meta[k]['duration_s'])*(len(a)-1)
    j=min(int(x),len(a)-2)
    return blend(a[j],a[j+1],x-j)
def apply(p,fist):
    for n,(q,v) in p.items():
        P[n].rotation_quaternion=q
        P[n].location=v
    rig['Fist_L'],rig['Fist_R']=fist
    rig.update_tag()
    bpy.context.view_layer.update()
    assert P['root'].matrix_basis.is_identity
def ob(k):return obs[k].evaluated_get(bpy.context.evaluated_depsgraph_get())
def xyz(k):
    v=ob(k).data.vertices
    a=np.empty((len(v),3),dtype=np.float32)
    v.foreach_get('co',a.ravel())
    return a
def close(i,d,t):
    nodes=short['nodes_cm']
    j=next(j for j in range(4) if d<=nodes[j+1])
    a,b=nodes[j:j+2]
    k='Punch'+str(i)
    p=blend(get(f'Close{i}_{a:03}',t),get(f'Close{i}_{b:03}',t),(d-a)/(b-a))
    return blend(get(k,t),p,1,upper),hands(k,t)
runs={'Run':(0,-1,0),'RunBack':(0,1,0),'RunLeft':(1,0,0),'RunRight':(-1,0,0)}
dodges={'Dodge':(0,-1,0),'DodgeBack':(0,1,0),'DodgeLeft':(1,0,0),'DodgeRight':(-1,0,0)}
air=['AirPunch1','AirPunch2','AirPunch3','AirPull','AirBurst']
single=['Punch1','Punch2','Punch3','Pull','Burst']
clips={'Idle':3.6,**{k:1.3 for k in runs},'Jump':.75,**{k:.5 for k in dodges},**{k:meta[k]['duration_s'] for k in single},**{k:.28+meta[k]['duration_s'] for k in air},'Combo':1.83,'PullBurst':1.283125,'DodgePull':1.013125,'BlockPull':1.013125,'ReleasePull':1.133125,'Close66':1.83}
def lerp(x,y,w):return blend(x[0],y[0],w),[a+(b-a)*w for a,b in zip(x[1],y[1])]
def strike(k,t):return get(k,t),hands(k,t)
def defense(t):
    p=get('DodgeBack',t) if t<=D else blend(get('DodgeBackSettle',t-D),get('Idle',t-D),ease((t-D-.1)/.1))
    l,r=hands('Dodge',t)
    return p,[l+(.12-l)*ease((t-.033)/.057)*ease((.255-t)/.075),r]
def timeline(k,t):
    m=Vec()
    if k in runs:
        p=get(k+'Start',t) if t<.2 else get(k,(t+.1)%.6) if t<1.1 else get(k+'Stop',t-1.1)
        return p,[.58*min(ease(t/.08),ease((1.3-t)/.12))]*2,Vec(runs[k])*min(1.1,t)*6
    if k in dodges:
        if k=='DodgeBack':p,w=defense(t)
        else:p,w=blend(get(k,t),get('Idle',0),ease((t-D)/.10)),hands('Dodge',t)
        return p,w,Vec(dodges[k])*distance(t)
    if k=='Jump' or k in air:
        p=get('Jump',t) if t<J else blend(get('Land',t-J),get('Idle',t-J),ease((t-J-.1)/.1))
        m.z=jump(t)
        w=[0,0]
        if k in air and t>=.28:
            u=t-.28
            alpha=ease(u/.055)*ease((meta[k]['duration_s']-u)/.10)
            p=blend(p,get(k,u),alpha,upper)
            w=[v*alpha for v in hands(k[3:],u)]
        return p,w,m
    if k in ('Combo','Close66','PullBurst'):
        seq=[('Pull',0),('Burst',.383125)] if k=='PullBurst' else [('Punch1',0),('Punch2',.48),('Punch3',.95)]
        j=max(a for a,(_,start) in enumerate(seq) if start<=t)
        getp=lambda j,u:close(j+1,66,u) if k=='Close66' else strike(seq[j][0],u)
        u=t-seq[j][1]
        p=getp(j,u)
        if j and u<.085:p=lerp(getp(j-1,seq[j][1]-seq[j-1][1]),p,ease(u/.085))
        return *p,m
    if k in ('BlockPull','DodgePull','ReleasePull'):
        cut=.4 if k=='ReleasePull' else D
        src=blocked if k=='BlockPull' else defense
        p,w=src(t)
        m.y=distance(min(t,.133) if k=='BlockPull' else t)
        if t>cut:
            u=t-cut
            p,w=lerp((p,w),strike('Pull',u),ease(u/.105))
            apply(p,w)
            fixed=p.copy()
            for a,suffix in ((1,'_r'),(-1,'_l')):
                ik(fixed,suffix,Vec((-.169*a,.002+.128*a,.088)),Quaternion((0,0,1),math.radians(-9*a)))
            p=blend(p,fixed,ease(u/.03))
        return p,w,m
    return *strike(k,t),m
def play(k,t):
    p,w,m=timeline(k,t)
    apply(p,w)
    return m
def delta(n):return P[n].bone.tail_local-P[n].bone.head_local
def orient(n,q,parent,p):
    r=P[n].bone.matrix_local.to_quaternion()
    p[n]=(r.inverted()@parent.inverted()@q@r,Vec())
def world(n):
    b=P[n]
    return b.matrix.to_quaternion()@b.bone.matrix_local.to_quaternion().inverted()
def ik(p,suffix,target,q):
    thigh,calf,foot,ball=[n+suffix for n in ('thigh','calf','foot','ball')]
    v=target-P[thigh].head
    l,m=delta(thigh).length,delta(calf).length
    assert v.length<l+m,(suffix,v.length)
    z=v.normalized()
    pole=Vec((-.2 if suffix=='_r' else .2,-1,0))
    pole=(pole-z*pole.dot(z)).normalized()
    d=(l*l+v.length_squared-m*m)/(2*v.length)
    knee=z*d+pole*math.sqrt(l*l-d*d)
    r=delta(thigh).rotation_difference(knee)
    c=delta(calf).rotation_difference(v-knee)
    orient(thigh,r,world('pelvis'),p)
    orient(calf,c,r,p)
    orient(foot,q,c,p)
    orient(ball,q,q,p)
def blocked(t):
    if t<=.133:return defense(t)
    u=t-.133
    p,w=defense(.133)
    apply(p,w)
    feet=[(P['foot'+s].head.copy(),world('foot'+s)) for s in ('_r','_l')]
    if u<=.068:p,w=lerp((p,w),defense(.257),ease(u/.068))
    elif u<=.1:p,w=defense(.257+.023*ease((u-.068)/.032))
    else:p,w=defense(D+u-.1)
    apply(p,w)
    for j,suffix in enumerate(('_r','_l')):
        a=1-2*j
        dest=Vec((-.169*a,.002+.128*a,.088))
        x,q=feet[j]
        k=ease(u/(.058 if j==0 else .077))
        target=x.lerp(dest,ease(k))
        target.z=x.z*(1-k)+dest.z*k+.035*math.sin(math.pi*k)
        ik(p,suffix,target,q.slerp(Quaternion((0,0,1),math.radians(-9*a)),k))
    return p,w
if __name__=='__main__':
    for k,d in clips.items():
        play(k,d*.5)
        print(k,xyz('Boot_L')[:,2].min(),flush=True)
    for w in (0,1):
        apply(get('Punch1',.22),[w,w])
        print(w,xyz('Digit_Index_L').min(axis=0),ob('Digit_Index_L').data.shape_keys.key_blocks[-1].value)
