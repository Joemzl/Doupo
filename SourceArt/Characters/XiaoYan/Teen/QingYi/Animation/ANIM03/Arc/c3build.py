"""New C3 trials only. No writes to source actions. Blender background in ANIM-03."""
from pathlib import Path
import sys,math
sys.dont_write_bytecode=True
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent))
import back_b as back
from back_c2 import tuck
from back_b import b,Vec,Q,curve,ease,rot,D,h,distance,bpy
original=back.foot
def foot(a):
    t=back.t
    point,angle,toe=original(a)
    if a>0:
        if not 2*h<t<14*h:return point,angle,toe
        w=curve(t,(2*h,0),(.092,.80),(.130,1),(.166,.99),(.201,.44),(14*h,0))
        point.x=-.169-.200*w
        point.y=curve(t,(2*h,.13-distance(2*h)),(.104,.417),(.136,.417),(.19,.387),(14*h,.13+4.5-distance(14*h)))
        point.z=curve(t,(2*h,.094),(.082,.164),(.123,.181),(.172,.169),(.202,.154),(13*h,.143),(14*h,.094))
        angle=curve(t,(2*h,0),(.08,16),(.125,23),(.170,22),(.20,15),(13*h,8),(14*h,0))
        toe=-9-3*w
    else:
        if not 3*h<t<15*h:return point,angle,toe
        w=curve(t,(3*h,0),(.11,1),(.165,.93),(.197,.57),(15*h,0))
        point.x=.169+.144*w
        point.y=curve(t,(3*h,-.126-distance(3*h)),(.115,-.365),(.156,-.314),(.195,-.193),(13*h,-.116),(14*h,-.076),(15*h,-.126+4.5-distance(15*h)))
        point.z=curve(t,(3*h,.092),(.090,.178),(.122,.219),(.159,.235),(.195,.213),(13*h,.180),(14*h,.152),(15*h,.097))
        angle=curve(t,(3*h,0),(.104,-14),(.15,-18),(.201,-10),(14*h,-3),(15*h,0))
    return point,angle,toe
back.b.footpath=foot
with bpy.data.libraries.load(str(out.parent/'Ground_JumpB.blend')) as (src,dst):dst.actions=['A_QY_Jump']
base=dst.actions[0]
base.name='baseJump'
poses=[b.sample(base,j/60) for j in range(34)]
b.ad.action=None
def q(n,p):
    bone=b.P[n].bone
    r=bone.matrix_local.to_quaternion()
    return (q(bone.parent.name,p) if bone.parent else Q())@r@p[n][0]@r.inverted()
def turn(n,p,r):
    bone=b.P[n].bone
    basis=bone.matrix_local.to_quaternion()
    p[n]=(basis.inverted()@q(bone.parent.name,p).inverted()@r@basis,p[n][1])
def lift(t):
    j=min(int(t*60),32)
    p=b.blend(poses[j],poses[j+1],t*60-j)
    if t>=.19:return p
    # Plantar flexion leads the ballistic rise. Opposing arm sweep and staggered release.
    for a,s in [(1,'_r'),(-1,'_l')]:
        k=curve(t,(0,0),(.025,1),(.053,.86),(.115,0))
        k2=curve(t,(0,0),(.028,.34),(.072,1),(.105,.91),(.19,0))
        spread=curve(t,(0,0),(.036,1),(.075,.86),(.14,0))
        n='thigh'+s
        turn(n,p,rot(a*2.7*spread,a*2.8*spread,0)@q(n,p))
        n='foot'+s
        turn(n,p,rot((18 if a>0 else 16)*k)@q(n,p))
        n='upperarm'+s
        turn(n,p,rot((20 if a>0 else -32)*k2,-a*6*k2,0)@q(n,p))
        n='lowerarm'+s
        turn(n,p,rot((-9 if a>0 else -11)*k2)@q(n,p))
    return p
takes=[b.author('StudyBack',D,tuck,[D*i/68 for i in range(69)],recovery=.25),
       b.author('StudySettle',.2,lambda u:tuck(D+u)),b.author('StudyJump',.55,lift)]
b.ad.action=None
for a in list(bpy.data.actions):
    if a not in takes:bpy.data.actions.remove(a)
b.restcheck()
b.ad.action=takes[0]
b.ad.action_slot=takes[0].slots[0]
b.s.frame_start,b.s.frame_end=1,34
b.s.frame_set(9)
b.s['ANIM03_rig']=b.sha(b.ta)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'ReviewC3.blend'),compress=True)
