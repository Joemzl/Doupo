"""Rebind approved project-authored source to TA10 v01. No engine assets."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build as b
from build import bpy,Vec,Q,P,ad,author,sample,blend,stance,ease,delta,rot,old,here
import math
travel=b.proto/'Animation/Travel/XiaoYan_Teen_QingYi_Travel.blend'
assert b.sha(travel)=='7389695f59ed79c9fc357307a2bbf99ff2d22467730f3bfbaefd285325518b60'
assert b.sha(b.base)=='99a0b22791eb6f7edb7bdd5c8e560eeb97d376d3f6482e2559336c2458c7db36'
src=here/'QY_TA10_ANIM03.blend'
assert b.sha(src)=='00ce5f2aeeedc6f017cab7239d47d175b84bde191cdb9ed25129c32104a944b6'
for file,keys in [(travel,['RunLeft','RunRight','RunBack']),(src,['RunStart','RunStop','Jump','Land'])]:
    with bpy.data.libraries.load(str(file)) as (inp,out):out.actions=['A_QY_'+n for n in keys]
    old.update(dict(zip(keys,out.actions)))
for n,a in old.items():a.name='ref_'+n
idle=sample(old['Idle'],0)
def orient(n,r,parent,pose):
    basis=P[n].bone.matrix_local.to_quaternion()
    pose[n]=(basis.inverted()@parent.inverted()@r@basis,Vec())
def world(n,pose):
    bone=P[n].bone
    basis=bone.matrix_local.to_quaternion()
    return basis@pose[n][0]@basis.inverted()
def leg(p,a,target,tilt,toe,side=0):
    suffix='_r' if a>0 else '_l'
    thigh,calf,foot,ball=[name+suffix for name in ('thigh','calf','foot','ball')]
    r=world('pelvis',p)
    pelvis=P['pelvis'].bone
    hip=pelvis.head_local+pelvis.matrix_local.to_quaternion()@p['pelvis'][1]+r@(P[thigh].bone.head_local-pelvis.head_local)
    v=target-hip
    l,m=delta(thigh).length,delta(calf).length
    assert v.length<l+m,(v.length,a,target,hip)
    z=v.normalized()
    pole=Vec((-.20*a+.09*side,-1,0))
    pole=(pole-z*pole.dot(z)).normalized()
    d=(l*l+v.length_squared-m*m)/(2*v.length)
    bend=z*d+pole*math.sqrt(l*l-d*d)
    u=delta(thigh).rotation_difference(bend)
    w=delta(calf).rotation_difference(v-bend)
    orient(thigh,u,r,p)
    orient(calf,w,u,p)
    orient(foot,rot(tilt,0,toe),w,p)
    orient(ball,rot(.86*tilt,0,toe),rot(tilt,0,toe),p)
def jump(t):
    p=sample(old['Jump'],t)
    if t>=.125:return p
    k=ease(t/.044)
    push=blend(idle,p,.33*k)
    shift=Vec((0,0,-.042+.023*k))
    push['pelvis']=(Q(),P['pelvis'].bone.matrix_local.to_quaternion().inverted()@shift)
    for a in [1,-1]:
        ankle=stance(a)
        ankle.z-=.005*k
        ankle.y-=.023*a*k
        leg(push,a,ankle,(33 if a>0 else 24)*k,-9*a)
    return blend(push,p,ease((t-.047)/.078))
def step(name,axis,start,t):
    # Enter at left contact, leave on right contact. Hold the first ankle in world space.
    forward=axis.x
    k=ease((t-.048)/.142) if start else ease(t/.20)
    run=sample(old[name],t+.10 if start else 0)
    snap=[]
    for a,suffix in [(1,'_r'),(-1,'_l')]:
        ankle=P['foot'+suffix].head.copy()
        rotfoot=P['foot'+suffix].matrix.to_quaternion()@P['foot'+suffix].bone.matrix_local.to_quaternion().inverted()
        snap.append((a,ankle,rotfoot))
    if start:
        if t>=.19:return run
        p=blend(idle,run,ease(t/.16))
    else:
        if t==0:return run
        if t>=.20:return idle
        p=blend(run,idle,k)
    if t==0 and start:return idle
    r,offset=p['pelvis']
    crouch=(.158*ease(t/.055)*(1-ease((t-.056)/.13)) if start else .055*math.sin(math.pi*t/.20))
    p['pelvis']=(r,offset+P['pelvis'].bone.matrix_local.to_quaternion().inverted()@Vec((.106*math.sin(math.pi*min(t/.16,1))**2 if start and name=='RunRight' else 0,0,-crouch)))
    for a,ankle,rotation in snap:
        toe=forward*(23 if -a==forward else 5) if forward else -6*a
        tilt=math.degrees(rotation.to_euler('ZXY').x)
        if start:
            lead=-a==forward if forward else a==1
            hold=1/60 if lead else .05
            q=ease((t-hold)/(.18-hold))
            dest=(stance(a)-axis*(min(t,hold)*6)).lerp(ankle,q)
            dest.z+=.086*math.sin(math.pi*q)
            angle=tilt*q
        else:
            q=ease((t-(.1 if a==1 else 0))/.1)
            dest=ankle.lerp(stance(a),q)
            dest.z+=.102*math.sin(math.pi*q)
            q=1-q
            angle=tilt*q
        leg(p,a,dest,angle,-9*a*(1-q)+toe*q,forward*(k if start else 1-k))
    return blend(p,run,ease((t-.151)/.039)) if start else blend(p,idle,ease((t-.166)/.034))
# Preserve original curve interpolation on already approved internal motion samples.
for name in ['Idle','Run','RunLeft','RunRight','RunBack','Punch1','Punch2','Punch3','Pull','Burst','RunStart','RunStop','Land']:
    action=old[name]
    action.name='A_QY_'+name
    action.use_fake_user=True
    sample(action,0)
    assert P['root'].matrix_basis.is_identity
# Align imported front transition endpoints to the common guard.
for n,t in [('RunStart',0),('RunStop',.2)]:
    action=old[n]
    sample(action,t)
    for key,(r,v) in idle.items():
        bone=P[key]
        if bone.rotation_quaternion.dot(r)<0:r=-r
        bone.rotation_quaternion=r
        bone.keyframe_insert(data_path='rotation_quaternion',frame=1+t*60,group=key)
for direction,axis in [('Left',Vec((1,0,0))),('Right',Vec((-1,0,0))),('Back',Vec((0,1,0)))]:
    for state in ['Start','Stop']:
        name='Run'+direction+state
        print('solve',name,flush=True)
        author(name,.20,lambda t:step('Run'+direction,axis,state=='Start',t))
author('Jump',.55,jump)
ad.action=None
for name in ('Dodge','Jump'):bpy.data.actions.remove(old[name])
b.restcheck()
ad.action=old['Idle']
ad.action_slot=ad.action.slots[0]
b.s.frame_start,b.s.frame_end=1,217
b.s.frame_set(1)
b.s['ANIM03_rig']=b.sha(b.ta)
b.s['ANIM03_reference']=b.sha(b.base)
b.s['ANIM03_travel']=b.sha(travel)
assert len(bpy.data.actions)==20
bpy.ops.wm.save_as_mainfile(filepath=str(here/'Ground_JumpB.blend'),compress=True)
