"""GD-06, combat seconds. Drives pose only. No root travel or gameplay events."""
from math import sin, cos, pi, tau

# duration, impact, recovery start, handedness (+1 right), peak chest turn
spec = {
 'Idle': (3.6,None,None,0,0),
 'Run': (.6,None,None,0,0),
 'Dodge': (.28,None,.25,0,0),
 'Punch1': (.62,.22,.34,-1,19),
 'Punch2': (.62,.20,.32,1,34),
 'Punch3': (.88,.32,.46,-1,45),
 'Pull': (.733125,.18,.383125,1,24),
 'Burst': (.90,.28,.40,1,59),
}
fps=60

def smooth(t):
 t=max(0,min(1,t))
 return t*t*(3-2*t)

def curve(t,keys):
 for (a,v),(b,w) in zip(keys,keys[1:]):
  if t<=b:return v+(w-v)*smooth((t-a)/(b-a))
 return keys[-1][1]

def times(name):
 duration,contact,recover,_,_=spec[name]
 samples=[0,duration,contact,recover]
 if name=='Pull':samples.append(.283125)
 if name in ('Run','Burst'):samples.extend(i/120 for i in range(int(duration*120)+1))
 if name=='Dodge':samples.extend([.05,.14,.225])
 return sorted({round(t,7) for t in samples if t is not None} |
               {i/fps for i in range(int(duration*fps)+1) if all(t is None or abs(t-i/fps)>.001 for t in samples)})

def beat(name,t):
 d,h,r,a,turn=spec[name]
 phase=t/d*tau
 # breathing, turn, crouch, hip travel in place, torso pitch, extension, guard
 if name=='Idle':
  w=sin(phase)
  return (w,3*w,.042-.006*w,.008*w,5-1.8*w,0,0)
 if name=='Run':
  return (0,12*cos(phase+.4),.106+.045*cos(phase*2-.9),0,14,0,0)
 if name=='Dodge':
  crouch=curve(t,[(0,0),(.05,1),(.14,.35),(.225,.88),(d,0)])
  f=curve(t,[(0,0),(.05,.25),(.135,1),(.225,.55),(d,0)])
  return (0,-26*f,.042+.154*crouch,-.075*f,5+19*crouch,f,f)
 wind=h*(.52 if name!='Burst' else .61)
 load=curve(t,[(0,0),(wind,1),(h,0),(d,0)])
 pull=name=='Pull'
 burst=name=='Burst'
 hit=curve(t,[(0,0),(wind*.82,0),(h,1),(h+.035,.98),
              (r,.17 if pull else .65),(r+.09,.07),(d,0)])
 twist=curve(t,[(0,0),(wind*.83,-.52),(h,1),(r,.56),(r+.16,-.1),(d,0)])
 guard=curve(t,[(0,0),(wind,1),(r,.95),(d,0)])
 depth={'Punch1':.035,'Punch2':.055,'Punch3':.10,'Pull':.06,'Burst':.16}[name]
 return (0,turn*a*twist,.042+depth*(load+.44*hit),-.046*load+(.13 if burst else .076)*hit,
         5+depth*62*load+(13 if burst else 7)*hit,hit,guard)

if __name__=='__main__':
 for name,(d,h,r,a,yaw) in spec.items():
  ts=times(name)
  assert ts[0]==0 and ts[-1]==d
  if h:assert beat(name,h)[5]==1 and h in ts
  assert max(abs(x-y) for x,y in zip(beat(name,0),beat(name,d)))<1e-6
  print(name,len(ts),d,h,r)
