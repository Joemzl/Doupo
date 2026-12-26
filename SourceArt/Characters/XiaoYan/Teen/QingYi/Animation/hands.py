"""Fist_L and Fist_R suggestions. Local combat seconds, smoothstep each segment."""
from pathlib import Path
import json
keys={
 'Idle':[(0,0,0),(.9,.16,.23),(1.8,.08,.12),(2.7,.18,.11),(3.6,0,0)],
 'Run':[(0,.58,.58),(.6,.58,.58)],
 'Dodge':[(0,0,0),(.05,.72,.78),(.17,.72,.78),(.28,0,0)],
 'Punch1':[(0,0,0),(.10,1,.88),(.34,1,.88),(.48,.66,.72),(.62,0,0)],
 'Punch2':[(0,0,0),(.09,.88,1),(.32,.88,1),(.47,.72,.68),(.62,0,0)],
 'Punch3':[(0,0,0),(.15,1,.94),(.46,1,.94),(.64,.65,.62),(.88,0,0)],
 'Pull':[(0,0,0),(.085,.78,.18),(.145,.86,0),(.18,.86,0),(.283125,.86,.64),(.383125,.84,.94),(.733125,0,0)],
 'Burst':[(0,0,0),(.15,.94,1),(.40,.94,1),(.64,.6,.75),(.9,0,0)]
}
def value(name,t):
 rows=keys[name]
 for a,b in zip(rows,rows[1:]):
  if t<=b[0]:
   u=max(0,(t-a[0])/(b[0]-a[0]))
   return [a[i]+(b[i]-a[i])*u*u*(3-2*u) for i in (1,2)]
 return list(rows[-1][1:])

if __name__=='__main__':
 from beats import spec
 for k,(d,h,*_) in spec.items():
  assert d==keys[k][-1][0] and all(0<=x<=1 for row in keys[k] for x in row[1:])
  if h:assert value(k,h)[int(spec[k][3]>0)]==(0 if k=='Pull' else 1)
 data=dict(columns=['seconds','Fist_L','Fist_R'],interpolation='smoothstep',actions={'A_QY_'+n:v for n,v in keys.items()})
 Path(__file__).with_name('hands.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
