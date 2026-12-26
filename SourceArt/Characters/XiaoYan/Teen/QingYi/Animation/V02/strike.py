"""R4 adjustments in metres and degrees. No scaling, root or timing edits."""
from beats import beat,curve,times,spec,smooth
from mathutils import Vector as V

# forward hip shift, crouch, torso pitch, yaw, follow-through,
# upper-arm and forearm directions (medial, elevation)
tuning={
 'Punch1':(.113,.086,16,23,.021, (.205,-.47),(.25,-.09)),
 'Punch2':(.094,.095,17,30,.022, (.12,-.54),(.255,-.10)),
 'Punch3':(.106,.122,20,39,.0225, (-.16,-.64),(.50,.21)),
}

def directions(name,side):
 return tuple(V((side*x,-1,z)) for x,z in tuning[name][-2:])

def stamps(name):
 if name not in tuning:return times(name)
 d,h,r,side,y=spec[name]
 return sorted(set(times(name)+[i/120 for i in range(int(120*d)+1)]))

def pose(name,t):
 if name not in tuning:return beat(name,t)
 d,h,r,side,y=spec[name]
 forward,drop,lean,turn,push,*_=tuning[name]
 w,yaw,depth,advance,pitch,hit,guard=beat(name,t)
 # Shoulder settles before the impact sample, then follows target recoil.
 f=curve(t,[(0,0),(.48*h,0),(h-.009,1),(h+.077,1),(r+.105,0),(d,0)])
 lag={'Punch1':.04,'Punch2':.05,'Punch3':.08}[name]
 extra=curve(t,[(0,0),(h+max(0,.071-.95*lag),0),(h+.104-.95*lag,1),(h+.159-.95*lag,0),(d,0)])
 def hold(x,dest):return x+(dest-x)*f
 return w,hold(yaw,side*turn),hold(depth,drop),hold(advance,forward)+push*extra,hold(pitch,lean),hold(hit,1),guard
