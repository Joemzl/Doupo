"""Run from ANIM-02 worktree with Blender 5.3 --factory-startup."""
import bpy,sys,runpy,hashlib
from pathlib import Path
from mathutils import Quaternion as Q,Vector as V
from math import radians,cos,sin,tau,sqrt
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from beats import beat,times,spec,fps,curve,smooth
r4='--r4' in sys.argv
if r4:from V02 import strike
src=here.parent/'Rig/rig.py'
if not src.exists():src=Path('../TA-09')/src.relative_to(Path.cwd())
api=runpy.run_path(str(src.resolve()))
assert api['VERSION']=='QY_01'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=fps
s.unit_settings.system='METRIC'
rig=api['build_rig']()
rig['rig_source_sha256']=hashlib.sha256(src.read_bytes()).hexdigest()
print('QY_01',rig['rig_source_sha256'])
P=rig.pose.bones
assert len(P)==22
rig.animation_data_create()
def rot(x=0,y=0,z=0):
 return Q((0,0,1),radians(z))@Q((1,0,0),radians(x))@Q((0,1,0),radians(y))
def rest(n):return P[n].bone.head_local
def delta(n):return P[n].bone.tail_local-rest(n)
def follow(n):
 p=P[n].parent
 if not p:return rest(n).copy()
 return pos[p.name]+world[p.name]@(rest(n)-rest(p.name))
def setq(n,q,v=(0,0,0)):
 b=P[n]
 pos[n]=follow(n)+V(v)
 world[n]=q
 parent=world[b.parent.name] if b.parent else Q()
 base=b.bone.matrix_local.to_quaternion()
 local=base.inverted()@parent.inverted()@q@base
 if local.dot(b.rotation_quaternion)<0:local.negate()
 b.rotation_mode='QUATERNION'
 b.rotation_quaternion=local
 b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
 if n=='pelvis':
  b.location=base.inverted()@V(v)
  b.keyframe_insert(data_path='location',frame=frame,group=n)
def aim(n,direction):
 setq(n,delta(n).rotation_difference(V(direction)))
def running(t):
 # Ankle path. Locked ground speed 6 m/s during stance, then toe-off.
 pts=[(0,-.29,.088,0),(.10,.31,.088,0),(.15,.52,.255,52),(.20,.55,.44,70),
      (.25,.41,.565,78),(.30,.19,.60,70),(.35,-.045,.57,54),
      (.4,-.28,.455,35),(.45,-.45,.32,12),(.50,-.52,.245,-4),(.55,-.47,.188,-9),(.60,-.29,.088,0)]
 if t<=.10:return - .29+6*t,.088,0
 # cubic Hermite interpolation, match stance velocity across seam
 for i in range(1,len(pts)-1):
  if t>pts[i+1][0]:continue
  a,b=pts[i:i+2]
  u=(t-a[0])/.05
  result=[]
  for k in range(1,4):
   m=(b[k]-pts[i-1][k])/2 if i>1 else (.30 if k==1 else 0)
   n=(pts[i+2][k]-a[k])/2 if i+2<len(pts) else (.30 if k==1 else 0)
   result.append(a[k]+smooth(u)*(b[k]-a[k])+u*(1-u)*((1-u)*m-u*n))
  return result

def leg(side,a):
 thigh,calf,foot,ball=[k+side for k in ('thigh','calf','foot','ball')]
 y,z,angle=.002+.128*a,.088,0
 x=-a*.169
 if name=='Run':
  y,z,angle=running(round((t+(0 if a==1 else .30))%.6,7)%.6)
  # Leave room for ART-26's toe during roll-off.
  z+=.005*max(0,1-abs((t%.30)-.117)/.016)
  x=-a*.095
 if name=='Dodge':
  y-=a*hit*.155
  z+=hit*(.11 if a==1 else .045)
  angle=hit*(24 if a==1 else -5)
 hip=follow(thigh)
 reach=V((x,y,z))-hip
 l,m=delta(thigh).length,delta(calf).length
 if reach.length>l+m:
  assert reach.length<l+m+.003,(name,t,side,reach.length,l+m)
  reach.length=l+m-.0001
 axis=reach.normalized()
 pole=V((-.17*a,-1,0))
 pole=(pole-axis*pole.dot(axis)).normalized()
 k=(l*l+reach.length_squared-m*m)/(2*reach.length)
 knee=axis*k+pole*sqrt(max(0,l*l-k*k))
 aim(thigh,knee)
 aim(calf,reach-knee)
 setq(foot,rot(angle,0,-a*(3 if name=='Run' else 9)))
 setq(ball,rot(angle*.85,0,-a*(3 if name=='Run' else 9)))

def arm(side,a):
 active=a==sign
 strength=hit if active else 0
 setq('clavicle'+side,rot(pitch,0,yaw+strength*a*10))
 up=V((-.31*a,.05+.055*a,-1)).normalized()
 low=V((.12*a,-.73-.14*a,-.79)).normalized()
 wrist=None
 if name=='Run':
  swing=cos(phase+.43)*a
  up=rot(52*swing+3)@V((-.21*a,0,-1)).normalized()
  low=rot(46*swing-91)@V((.19*a,0,-1)).normalized()
 elif name=='Dodge':
  up=up.lerp(V((-.56*a,.67*a,-.60)),guard)
  low=low.lerp(V((-.25*a,-.96,.52-.69*a)),guard)
 elif sign:
  up=up.lerp(V((-.54*a,.59 if active else -.4,-.72)),guard)
  low=low.lerp(V((.14*a,-.77,.63 if active else 1.04)),guard)
  if active:
   u=V((.23*a,-1,-.10))
   v=V((.19*a,-1,.065))
   if name=='Punch3':
    u,v=V((-.24*a,-1,-.24)),V((.63*a,-1,.69))
   if name=='Pull':
    u,v=V((-.05*a,-1,-.18)),V((.24*a,-1,.06))
   if name=='Burst':
    u,v=V((-.46*a,-1,-.42)),V((.63*a,-1,.25))
   if r4 and name.startswith('Punch'):u,v=strike.directions(name,a)
   up=up.normalized().slerp(u.normalized(),strength)
   low=low.normalized().slerp(v.normalized(),strength)
   if name=='Pull':wrist=low.slerp(V((.12*a,-.34,.94)).normalized(),strength*.89)
  else:
   up=up.lerp(V((-.71*a,.22,-.72)),hit)
   low=low.lerp(V((.13*a,-.81,.80)),hit)
 aim('upperarm'+side,up)
 aim('lowerarm'+side,low)
 hand='hand'+side
 direction=(wrist if wrist is not None else low).normalized()
 neutral=delta(hand).rotation_difference(direction)
 # Roll the striking wrist palm down. For the pull, face the open palm forward.
 twist=-a*58*strength
 if name=='Pull' and active:
  palmdir=neutral@V((.866*a,0,-.5))
  normal=V((0,-1,0))
  axis=direction
  angle=__import__('math').atan2(axis.dot(palmdir.cross(normal)),palmdir.dot(normal)-palmdir.dot(axis)*normal.dot(axis))
  twist=__import__('math').degrees(angle)*strength
 setq(hand,Q(direction,radians(twist))@neutral)

for name,(d,h,r,sign,turn) in spec.items():
 action=bpy.data.actions.new('A_QY_'+name)
 action.use_fake_user=True
 action['duration_s']=d
 action['contact_s']=h if h else -1.
 action['recover_s']=r if r else -1.
 rig.animation_data.action=action
 for t in (strike.stamps(name) if r4 else times(name)):
  phase=t/d*tau
  frame=1+t*fps
  world,pos={},{}
  w,yaw,depth,advance,pitch,hit,guard=(strike.pose if r4 else beat)(name,t)
  lateral=.014*sin(phase) if name=='Idle' else -.031*cos(phase) if name=='Run' else -.04*hit*sign
  setq('root',Q())
  pelvis_yaw=-yaw*.55 if name=='Run' else yaw*.38
  setq('pelvis',rot(0,0,pelvis_yaw),(lateral,-advance,-depth))
  setq('spine_01',rot(pitch*.48,0,(yaw+pelvis_yaw)*.5))
  setq('spine_02',rot(pitch,-sign*hit*4,yaw))
  setq('neck',rot(pitch*.64,0,yaw*.57))
  setq('head',rot(3+pitch*.15,1.5*w,yaw*.12+4*w))
  for side,a in [('_r',1),('_l',-1)]:
   leg(side,a)
   arm(side,a)
  assert len(pos)==22
 for fc in action.layers[0].strips[0].channelbag(action.slots[0]).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 print(action.name,action.frame_range[:])
rig.animation_data.action=bpy.data.actions['A_QY_Idle']
s.frame_start=1
s.frame_end=217
s.frame_set(1)
rig.data.display_type='OCTAHEDRAL'
out=here/'V02/XiaoYan_Teen_QingYi_ANIM02_v02.blend' if r4 else here/'XiaoYan_Teen_QingYi_ANIM02.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out))
