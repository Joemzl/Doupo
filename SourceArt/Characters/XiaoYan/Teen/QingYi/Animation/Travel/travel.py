"""Three extra QY_01 locomotion actions. Run with Blender 5.3, ANIM-02 root cwd."""
from pathlib import Path
import sys,runpy,hashlib,bpy
from mathutils import Vector as V,Quaternion as Q
from math import radians,sqrt,sin,cos,pi
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
src=here.parents[1]/'Rig/rig.py'
if not src.is_file():src=Path('../TA-09')/src.relative_to(Path.cwd())
assert hashlib.sha256(src.read_bytes()).hexdigest().startswith('d3bd2921fdc8a971')
bpy.ops.wm.read_factory_settings(use_empty=True)
rig=runpy.run_path(str(src.resolve()))['build_rig']()
rig['rig_source_sha256']=hashlib.sha256(src.read_bytes()).hexdigest()
s=bpy.context.scene
s.render.fps=60
s.unit_settings.system='METRIC'
s.frame_start,s.frame_end=1,37
P=rig.pose.bones
ad=rig.animation_data_create()
def rot(x=0,y=0,z=0):
 return Q((0,0,1),radians(z))@Q((1,0,0),radians(x))@Q((0,1,0),radians(y))
def delta(n):return P[n].bone.tail_local-P[n].bone.head_local
def turn(n,q,offset=None):
 b=P[n]
 world[n]=q
 base=b.bone.matrix_local.to_quaternion()
 p=world[b.parent.name] if b.parent else Q()
 local=base.inverted()@p.inverted()@q@base
 if local.dot(b.rotation_quaternion)<0:local.negate()
 b.rotation_mode='QUATERNION'
 b.rotation_quaternion=local
 b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
 if offset is not None:
  b.location=base.inverted()@offset
  b.keyframe_insert(data_path='location',frame=frame,group=n)
def aim(n,d):turn(n,delta(n).rotation_difference(d))

# Every 3 frames from toe-off (6) to contact (36). Lateral curve uses
# separate lead and trailing lanes. Positive X is the actor's left.
lead=[(-.043,-.100,.088,0),(.09,-.122,.267,12),(.172,-.136,.34,20),
 (.251,-.138,.321,15),(.30,-.122,.258,9),(.344,-.11,.197,6),
 (.394,-.102,.16,5),(.455,-.102,.14,4),(.512,-.095,.132,2),
 (.597,-.097,.123,0),(.557,-.10,.088,0)]
trail=[(-.557,.114,.088,0),(-.607,.12,.154,18),(-.503,.147,.186,27),
 (-.41,.152,.235,32),(-.338,.16,.265,32),(-.218,.175,.302,26),
 (-.18,.178,.28,21),(-.156,.165,.183,12),(-.148,.148,.14,4),
 (-.085,.127,.109,0),(.043,.114,.088,0)]
back=[(-.30,0,.088,0),(-.458,0,.169,3),(-.45,0,.277,14),
 (-.351,0,.362,22),(-.173,0,.411,29),(.035,0,.433,38),
 (.239,0,.412,41),(.38,0,.353,34),(.493,0,.266,27),
 (.481,0,.181,17),(.30,0,.088,0)]

def path(keys,j):
 if j<=6:
  return (keys[-1][0]-.1*j,*keys[-1][1:])
 i,u=divmod(j-6,3)
 u/=3
 a,b=keys[i:i+2]
 result=[]
 for k in range(4):
  m=(b[k]-keys[i-1][k])/2 if i else (-.30 if k==0 else 0)
  n=(keys[i+2][k]-a[k])/2 if i<9 else (-.30 if k==0 else 0)
  result.append(a[k]+(b[k]-a[k])*u*u*(3-2*u)+u*(1-u)*((1-u)*m-u*n))
 return result

def leg(a,side):
 j=(index+(0 if a==1 else 18))%36
 leading=-a==direction
 u,v,z,tilt=path((lead if leading else trail) if direction else back,j)
 if direction:
  ankle=V((direction*u,v,z))
  yaw=direction*(23 if leading else 5)
  pole=V((direction*.09-.20*a,-1,0))
 else:
  ankle=V((-.119*a,u,z))
  yaw=-6*a
  pole=V((-.20*a,-1,0))
 thigh,calf,foot,ball=[n+side for n in ('thigh','calf','foot','ball')]
 hip=P['pelvis'].bone.head_local+offset+world['pelvis']@(P[thigh].bone.head_local-P['pelvis'].bone.head_local)
 reach=ankle-hip
 l,m=delta(thigh).length,delta(calf).length
 assert reach.length<l+m,(clip,frame,side,reach.length,l+m)
 axis=reach.normalized()
 pole=(pole-axis*axis.dot(pole)).normalized()
 d=(l*l+reach.length_squared-m*m)/(2*reach.length)
 knee=axis*d+pole*sqrt(l*l-d*d)
 aim(thigh,knee)
 aim(calf,reach-knee)
 turn(foot,rot(tilt,0,yaw))
 turn(ball,rot(tilt*.86,0,yaw))

def arm(a,side):
 # Keep both hands above the waist, alternating counter-swing to the legs.
 turn('clavicle'+side,rot(pitch,bank,yaw))
 swing=a*cos(phase+.38)
 if direction:
  u=V((-.55*a-.23*direction*swing,-.17+.45*swing,-.83))
  v=V((.30*a-.09*direction,-.69,.54-.41*swing))
 else:
  u=V((-.31*a,-.06-.53*swing,-.84))
  v=V((.20*a,-.88,.43+.43*swing))
 aim('upperarm'+side,u)
 aim('lowerarm'+side,v)
 aim('hand'+side,v)
for clip,direction in [('RunLeft',1),('RunRight',-1),('RunBack',0)]:
 action=bpy.data.actions.new('A_QY_'+clip)
 action.use_fake_user=True
 action['duration_s']=.6
 action['contact_s']=-1.
 action['recover_s']=-1.
 ad.action=action
 for index in range(37):
  frame=index+1
  phase=(index%36)*pi/18
  world={}
  pulse=cos(2*phase-pi/3)
  sway=cos(phase-pi/6)
  if direction:
   offset=V((-.087*sway,.003,-.175-.031*pulse))
   twist=direction*7-5*sin(phase)
   pitch,bank,yaw=8+2*pulse,6*direction+2*sway,6*direction+10*cos(phase)
  else:
   offset=V((-.026*sway,.035,-.122-.042*pulse))
   twist=7*cos(phase+.38)
   pitch,bank,yaw=1+2*pulse,2*sway,-11*cos(phase+.38)
  turn('root',Q())
  turn('pelvis',rot(0,(-10-4.4*direction*sin(phase-.45)) if direction else 0,twist),offset)
  turn('spine_01',rot(.47*pitch,.45*bank,(twist+yaw)*.5))
  turn('spine_02',rot(pitch,bank,yaw))
  turn('neck',rot(.52*pitch,.48*bank,.48*yaw))
  turn('head',rot(3+.65*pulse,.15*bank,.13*yaw))
  for a,side in [(1,'_r'),(-1,'_l')]:
   leg(a,side)
   arm(a,side)
  assert len(world)==22
 for c in action.layers[0].strips[0].channelbag(action.slots[0]).fcurves:
  for k in c.keyframe_points:k.interpolation='LINEAR'
 print(action.name,action.frame_range[:])
ad.action=bpy.data.actions['A_QY_RunLeft']
ad.action_slot=ad.action.slots[0]
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(here/'XiaoYan_Teen_QingYi_Travel.blend'))
