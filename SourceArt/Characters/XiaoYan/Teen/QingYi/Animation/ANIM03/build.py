"""ANIM-03. Run Blender 5.3 in background from the task worktree."""
import sys,math,json,hashlib,runpy,bpy
from pathlib import Path
from mathutils import Vector as Vec, Quaternion as Q, Matrix
from math import radians,sqrt
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from motion import D,J,ease,clamp,distance,jump,speed
tmp=Path('Saved/Anim03').resolve()
tmp.mkdir(exist_ok=True,parents=True)
q=here.parents[1].relative_to(Path.cwd())
proto=(Path('../WutanPrototype')/q).resolve()
ta=q/'Rig/TA10/QY_01_TA10_v01.blend'
if not ta.exists():ta=Path('../TA-10')/ta
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
manifest=json.loads(ta.with_suffix('.json').read_text())
assert sha(ta)==manifest['sha256']=='477d83b3450b896a8e63bf945ae1a471404f9b526f7db3edf7154f44cf70e8c4'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=60
s.unit_settings.system='METRIC'
with bpy.data.libraries.load(str(ta.resolve())) as (src,dst):dst.objects=['Armature']
rig=dst.objects[0]
s.collection.objects.link(rig)
P=rig.pose.bones
assert rig['release']=='TA10_v01' and len(P)==22
def restcheck():
    for b in rig.data.bones:
        ref=manifest['bones'][b.name]
        assert (b.parent and b.parent.name)==ref['parent'] and b.use_deform==ref['deform']
        assert b.matrix_local==Matrix(ref['rest']) and list(b.tail_local)==ref['tail_m']
restcheck()
ad=rig.animation_data_create()
base=proto/'Animation/V03/XiaoYan_Teen_QingYi_ANIM02_v03.blend'
with bpy.data.libraries.load(str(base)) as (src,dst):dst.actions=list(src.actions)
old={a.name[5:]:a for a in dst.actions}
assert len(old)==8
old['Dodge'].name='ReferenceOnly'
def sample(a,t):
    ad.action=a
    ad.action_slot=a.slots[0]
    f=1+t*60
    s.frame_set(int(f),subframe=f%1)
    return {b.name:(b.rotation_quaternion.copy(),b.location.copy()) for b in P}
def blend(a,b,w,mask=None):
    return {n:(v[0].slerp(b[n][0],w),v[1].lerp(b[n][1],w)) if mask is None or n in mask else v for n,v in a.items()}
def rot(x=0,y=0,z=0):return Q((0,0,1),radians(z))@Q((1,0,0),radians(x))@Q((0,1,0),radians(y))
def delta(n):return P[n].bone.tail_local-P[n].bone.head_local
def turn(n,r,loc=(0,0,0)):
    b=P[n]
    basis=b.bone.matrix_local.to_quaternion()
    parent=world[b.parent.name] if b.parent else Q()
    world[n]=r
    pose[n]=(basis.inverted()@parent.inverted()@r@basis,basis.inverted()@Vec(loc))
def aim(n,u):turn(n,delta(n).rotation_difference(Vec(u)))
def curve(t,*keys):
    for (x,m),(y,n) in zip(keys,keys[1:]):
        if t<=y:return m+(n-m)*ease((t-x)/(y-x))
    return keys[-1][-1]
directions={'DodgeBack':(0,1,0),'Dodge':(0,-1,0),'DodgeLeft':(1,0,0),'DodgeRight':(-1,0,0)}
def stance(a):return Vec((-.169*a,.002+.128*a,.088))
def footpath(a):
    p=stance(a)
    if dodge:
        # Drive with front left for backstep. Outside leg leads laterally.
        lead=(a==1 if back else a==-1 if front else a==-side)
        out=(2 if lead else 3)*D/17
        land=(14 if lead else 15)*D/17
        first=p-axis*distance(min(t,out))
        last=p+axis*(4.5-distance(max(land,t)))
        apex=.126 if lead else .148
        high=curve(t,(out,0),(apex,1),(land,0))
        if back:
            mid=Vec((-.19*a,.445 if lead else -.356,.236 if lead else .191))
            pitch=(24 if lead else -8)*high
        elif front:
            mid=Vec((-.176*a,-.353 if lead else .436,.35 if lead else .325))
            pitch=(-6 if lead else 43)*high
        else:
            mid=Vec((side*(.525 if lead else -.214),-.128 if lead else .269,.184 if lead else .341))
            pitch=(8 if lead else 32)*high
        return (first if t<=apex else last).lerp(mid,high),pitch,-9*a+side*high*14
    if clip=='Jump':
        lift=curve(t,(0,0),(.083,.115),(.255 if a>0 else .31,1),(.535 if a>0 else .55,0))
        mid=Vec((-.178*a,-.304 if a>0 else .317,.422 if a>0 else .285))
        return p.lerp(mid,lift),(6 if a>0 else 36)*lift,-9*a
    if clip=='RunStart':
        hold=.05 if a>0 else .016667
        p.y+=6*min(t,hold)
        lift=ease((t-hold)/(.145-hold))
        return p.lerp(Vec((-.14*a,.37 if a>0 else -.31,.28 if a>0 else .18)),lift),lift*(29 if a>0 else 2),-9*a
    if clip=='RunStop':
        k=ease((t-.10)/.10) if a>0 else ease(t/.10)
        start=Vec((-.095*a,-.29 if a>0 else .19,.088 if a>0 else .60))
        ankle=start.lerp(p,k)
        lift=math.sin(math.pi*k) if a>0 else 0
        ankle.z+=.095*lift
        return ankle,12*lift if a>0 else 70*(1-k),-a*(3+6*k)
    return p,0,-9*a
def leg(a,suffix):
    thigh,calf,foot,ball=[n+suffix for n in ('thigh','calf','foot','ball')]
    ankle,tilt,toe=footpath(a)
    hip=P['pelvis'].bone.head_local+offset+world['pelvis']@(P[thigh].bone.head_local-P['pelvis'].bone.head_local)
    v=ankle-hip
    l,m=delta(thigh).length,delta(calf).length
    assert abs(l-m)<v.length<l+m,(clip,t,a,v.length,l+m,list(ankle))
    z=v.normalized()
    pole=Vec(((-.17 if clip=="RunStop" else -.20)*a+.11*side,-1,0))
    pole=(pole-z*pole.dot(z)).normalized()
    d=(l*l+v.length_squared-m*m)/(2*v.length)
    knee=z*d+pole*sqrt(l*l-d*d)
    aim(thigh,knee)
    aim(calf,v-knee)
    turn(foot,rot(tilt,0,toe))
    turn(ball,rot((.85 if clip=="RunStop" else .86)*tilt,0,toe))
def arm(a,suffix):
    turn('clavicle'+suffix,rot(pitch,bank,yaw))
    u=Vec((-.31*a,.05+.055*a,-1)).normalized()
    v=Vec((.12*a,-.73-.14*a,-.79)).normalized()
    if back:
        # Left guard remains visible over lead knee. Right counterbalances behind hip.
        U,W= ((.48,-.65,-.60),(-.35,-.58,.90)) if a<0 else ((-.78,.70,-.42),(-.59,.31,-.72))
    elif side:
        U,W= ((side*.84,.45,-.38),(side*.72,.13,-.81)) if a==-side else ((-side*.41,-.62,-.54),(side*.51,-.61,.72))
    elif front or clip=='RunStart':
        U,W= ((-.43,-.68,-.61),(.46,-.49,.82)) if a>0 else ((.73,.69,-.21),(.58,.13,-.83))
    elif clip=='Jump':
        U,W= ((.54,-.71,-.62),(-.28,-.65,.85)) if a<0 else ((-.85,.60,-.38),(-.61,.21,-.65))
    else:
        U,W= ((-.69*a,.08,-.68),(-.39*a,-.81,-.19))
    u=u.slerp(Vec(U).normalized(),swing)
    v=v.slerp(Vec(W).normalized(),swing)
    aim('upperarm'+suffix,u)
    aim('lowerarm'+suffix,v)
    aim('hand'+suffix,v)
def make(name,time):
    global clip,t,world,pose,back,front,side,axis,dodge,offset,pitch,yaw,bank,swing
    clip,t=name,time
    world,pose={},{}
    dodge=clip in directions
    axis=Vec(directions.get(clip,(0,0,0)))
    side=axis.x
    back,front=axis.y>0,axis.y<0
    if dodge:
        load=curve(t,(0,0),(.034,1),(.097,.29),(.176,.35),(.227,.57),(.249,1),(.28,.38))
        fly=curve(t,(0,0),(.043,.18),(.12,1),(.175,.89),(.248,0))
        swing=curve(t,(0,0),(.035,.24),(.111,1),(.173,.96),(.244,.47),(.28,.18))
        drop=.042+.15*load+(.064 if back else .032)*fly
        offset=Vec((side*(.024*load+.06*fly),(.026*load*ease((t-D/17)/.025) if back else .026*load)+(.045 if back else -.072 if front else .013)*fly,-drop))
        pitch=5+19*load+(11 if back else 39 if front else 16)*fly
        bank=side*(21*fly+6*load)
        yaw=(-25 if back else 22 if front else 19*side)*swing
        twist=(-10 if back else 12 if front else 5*side)*fly
    elif clip=='Jump':
        load=curve(t,(0,0),(.033,1),(.11,0),(.48,0),(.55,.43))
        swing=curve(t,(0,0),(.048,.29),(.22,1),(.38,.79),(.55,.34))
        offset=Vec((-.016*swing,.016*load,-.042-.075*load+.011*swing))
        pitch,bank,yaw,twist=5+12*load+9*swing,-6*swing,-23*swing,0*swing
    elif clip=='Land':
        load=curve(t,(0,.43),(.052,1),(.163,.12),(.20,0))
        swing=curve(t,(0,.34),(.077,.61),(.20,0))
        offset=Vec((0,.041*load,-.042-.161*load))
        pitch,bank,yaw,twist=5+25*load,0,0,0
    else:
        load=curve(t,(0,0 if clip=='RunStart' else .66),(.05,1),(.115,.68),(.20,.6 if clip=='RunStart' else 0))
        swing=curve(t,(0,0 if clip=='RunStart' else .36),(.094,.9),(.20,.8 if clip=='RunStart' else 0))
        offset=Vec((0,(-.026 if clip=='RunStart' else .05)*load,-.042-.152*load))
        pitch,bank,yaw,twist=5+18*load,0,13*swing,0
    if clip=='RunStop':
        k=ease(t/.09)
        offset=Vec((-.031,0,-.106-.045*math.cos(.9))).lerp(offset,k)
        twist=-6.6*math.cos(.4)*(1-k)
    turn('root',Q())
    turn('pelvis',rot(0,0,twist),offset)
    turn('spine_01',rot(pitch*.48,bank*.44,(twist+yaw)*.5))
    turn('spine_02',rot(pitch,bank,yaw))
    turn('neck',rot(pitch*.55,bank*.42,yaw*.48))
    turn('head',rot(3.75+load*2,bank*.13,yaw*.10))
    for a,suffix in ((1,'_r'),(-1,'_l')):
        leg(a,suffix)
        arm(a,suffix)
    assert len(pose)==22
    return pose
def author(name,dur,func,extra=(),hit=-1.,recovery=-1.):
    a=bpy.data.actions.new('A_QY_'+name)
    a.use_fake_user=True
    a['duration_s'],a['contact_s'],a['recover_s']=dur,hit,recovery
    prev={}
    times=sorted({round(i/120,8) for i in range(math.ceil(dur*120))}|{dur}|{round(x,8) for x in extra})
    for t in times:
        data=func(t)
        ad.action=a
        for n,(r,p) in data.items():
            b=P[n]
            if n in prev and prev[n].dot(r)<0:r=-r
            b.rotation_quaternion=r
            b.location=p
            prev[n]=r.copy()
            b.keyframe_insert(data_path='rotation_quaternion',frame=1+t*60,group=n)
            if n=='pelvis':b.keyframe_insert(data_path='location',frame=1+t*60,group=n)
    for c in a.layers[0].strips[0].channelbag(a.slots[0]).fcurves:
        for k in c.keyframe_points:k.interpolation='LINEAR'
    print('Wrote',a.name,a.frame_range[:],flush=True)
    return a
if __name__ == '__main__':
    new={}
    for k in directions:
        new[k]=author(k,D,lambda t:make(k,t),[D*i/17 for i in range(18)],recovery=.25)
    new['Jump']=author('Jump',J,lambda t:make('Jump',t))
    touch=make('Jump',J)
    new['Land']=author('Land',.2,lambda t:blend(touch,make('Land',t),ease(t/.045)))
    new['RunStart']=author('RunStart',.2,lambda t:blend(make('RunStart',t),sample(old['Run'],.10+t),ease((t-.08)/.12)))
    new['RunStop']=author('RunStop',.2,lambda t:blend(sample(old['Run'],0),make('RunStop',t),ease(t/.076),{n for n in P.keys() if n.startswith(('clavicle','upperarm','lowerarm','hand','spine','neck','head'))}) | {n:w for n,w in make('RunStop',t).items() if n.startswith(('pelvis','thigh','calf','foot','ball'))})
    upper={'spine_01','spine_02','neck','head'}|{n for n in P.keys() if n.startswith(('clavicle','upperarm','lowerarm','hand'))}
    def airborne(t):
        # Reuse authored arm path. Remove the ground pelvis and soften axial roll.
        src=sample(old[attack],t)
        pose={n:(Q(),Vec()) for n in P.keys()}
        pose.update({n:src[n] for n in upper})
        pel=P['pelvis'].bone.matrix_local.to_quaternion()
        yaw=pel@src['pelvis'][0]@pel.inverted()
        basis=P['spine_01'].bone.matrix_local.to_quaternion()
        lead=ease((t-h+.18)/.18)*ease((h+.21-t)/.16)
        lean=rot((16 if attack.startswith('Punch') else 10)*lead)
        pose['spine_01']=(basis.inverted()@lean@yaw@basis@src['spine_01'][0],Vec())
        # Advance shoulder through spinal flexion, keep striking arm orientation.
        for key in ('clavicle_l','clavicle_r','neck'):
            b=P[key]
            rest=b.bone.matrix_local.to_quaternion()
            parent=b.parent.matrix.to_quaternion()@b.parent.bone.matrix_local.to_quaternion().inverted()
            pose[key]=(rest.inverted()@parent.inverted()@lean.inverted()@parent@rest@src[key][0],Vec())
        return pose
    for attack in ['Punch1','Punch2','Punch3','Pull','Burst']:
        a=old[attack]
        h=a['contact_s']
        new['Air'+attack]=author('Air'+attack,a['duration_s'],airborne,[h],h,a['recover_s'])
    ad.action=None
    for a in old.values():bpy.data.actions.remove(a)
    restcheck()
    ad.action=new['DodgeBack']
    ad.action_slot=ad.action.slots[0]
    s.frame_start,s.frame_end=1,18
    s.frame_set(8)
    s['ANIM03_rig']=sha(ta)
    s['ANIM03_reference']=sha(base)
    bpy.ops.wm.save_as_mainfile(filepath=str(here/'QY_TA10_ANIM03.blend'),compress=True)
