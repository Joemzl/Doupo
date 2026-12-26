"""Run on the released ANIM02 v02 source. Replace only A_QY_Dodge."""
import bpy,sys,math,hashlib
from pathlib import Path
from mathutils import Quaternion as Q,Vector as V
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parent))
from beats import curve,smooth
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest().startswith('020563f5aea0146e')
s=bpy.context.scene
rig=s.objects['Armature']
P=rig.pose.bones
assert len(P)==22 and s.render.fps==60
old=bpy.data.actions['A_QY_Dodge']
ad=rig.animation_data
ad.action=old
ad.action_slot=old.slots[0]
s.frame_set(1)
start={b.name:b.matrix_basis.copy() for b in P}
props=dict(old.items())
ad.action=None
bpy.data.actions.remove(old)
action=bpy.data.actions.new('A_QY_Dodge')
action.use_fake_user=True
for name,value in props.items():action[name]=value
ad.action=action
def rot(x=0,y=0,z=0):
 return Q((0,0,1),math.radians(z))@Q((1,0,0),math.radians(x))@Q((0,1,0),math.radians(y))
def vec(n):return P[n].bone.tail_local-P[n].bone.head_local
def setq(n,q,shift=(0,0,0)):
 b=P[n]
 parent=world[b.parent.name] if b.parent else Q()
 base=b.bone.matrix_local.to_quaternion()
 local=base.inverted()@parent.inverted()@q@base
 if local.dot(b.rotation_quaternion)<0:local.negate()
 b.rotation_quaternion=local
 b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
 if n=='pelvis':
  b.location=base.inverted()@V(shift)
  b.keyframe_insert(data_path='location',frame=frame,group=n)
 world[n]=q
def aim(n,v):setq(n,vec(n).rotation_difference(V(v)))
def leg(side,a):
 thigh,calf,foot,ball=[k+side for k in ('thigh','calf','foot','ball')]
 # Left knee leads into the guard, rear heel folds. Feet return in sequence.
 right=a>0
 span=curve(t,[(0,0),(.041 if right else .031,0),(.126 if right else .138,1),(.229 if right else .209,0),(.28,0)])
 lift=curve(t,[(0,0),(.035 if right else .026,0),(.121 if right else .136,1),(.223 if right else .201,0),(.28,0)])
 ankle=V((-a*(.169+.018*span),.002+.128*a+(.244 if right else -.162)*span,.088+(.348 if right else .203)*lift))
 # Ease out of the 55 ms incoming blend. Interpolating bent joints shortens
 # the leg arc between the TA bake samples, so clear the floor by a small bias.
 takeoff=curve(t,[(0,0),(.0165,.017),(.031,.0255),(.053,0)])
 settle=curve(t,[(0,0),(.195,0),(.211,.001),(.233,.0015),(.25,.0026),(.266,.0032),(.28,0)])
 ankle.z+=takeoff*(1.10 if right else 1)+settle
 hip=P['pelvis'].bone.head_local+offset+world['pelvis']@(P[thigh].bone.head_local-P['pelvis'].bone.head_local)
 reach=ankle-hip
 l,m=vec(thigh).length,vec(calf).length
 assert abs(l-m)<reach.length<l+m
 axis=reach.normalized()
 pole=V((-.17*a,-1,0))
 pole=(pole-axis*pole.dot(axis)).normalized()
 k=(l*l+reach.length_squared-m*m)/(2*reach.length)
 knee=axis*k+pole*math.sqrt(l*l-k*k)
 aim(thigh,knee)
 aim(calf,reach-knee)
 angle=(51 if right else -6)*lift
 setq(foot,rot(angle,0,-a*9))
 setq(ball,rot(angle*.85,0,-a*9))
def arm(side,a):
 setq('clavicle'+side,rot(pitch,0,yaw))
 u=V((-.31*a,.05+.055*a,-1)).normalized()
 v=V((.12*a,-.73-.14*a,-.79)).normalized()
 if a>0:
  u=u.slerp(V((-.54,-.68,-.55)).normalized(),swing)
  v=v.slerp(V((.56,-.34,.96)).normalized(),swing)
 else:
  u=u.slerp(V((.87,.69,-.27)).normalized(),swing)
  v=v.slerp(V((.61,.48,-.68)).normalized(),swing)
 aim('upperarm'+side,u)
 aim('lowerarm'+side,v)
 aim('hand'+side,v)
for t in sorted({i/120 for i in range(34)}|{.28,.04,.21,.23}):
 world={}
 frame=1+t*60
 load=curve(t,[(0,0),(.040,1),(.12,0),(.18,.12),(.222,.92),(.28,0)])
 flight=curve(t,[(0,0),(.037,0),(.131,1),(.218,0),(.28,0)])
 swing=curve(t,[(0,0),(.047,.30),(.126,1),(.19,.67),(.229,.32),(.28,0)])
 yaw=21*swing-8*load
 pitch=5+18*load+14*flight
 offset=V((.012*flight,.032*load,-.042-.125*load+.042*flight))
 setq('root',Q())
 setq('pelvis',rot(0,0,-11*flight),offset)
 setq('spine_01',rot(pitch*.48,0,(yaw-11*flight)*.5))
 setq('spine_02',rot(pitch,-8*flight,yaw))
 setq('neck',rot(pitch*.64,0,yaw*.57))
 setq('head',rot(3.75+2*load,0,2*flight))
 for side,a in [('_r',1),('_l',-1)]:
  leg(side,a)
  arm(side,a)
 assert len(world)==22
 if t in (0,.28):assert max(abs(x) for b in P for row in (b.matrix_basis-start[b.name]) for x in row)<.0001
for fc in action.layers[0].strips[0].channelbag(action.slots[0]).fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_start=1
s.frame_end=18
s.frame_set(9)
bpy.ops.wm.save_as_mainfile(filepath=str(here/'XiaoYan_Teen_QingYi_ANIM02_v03.blend'))
