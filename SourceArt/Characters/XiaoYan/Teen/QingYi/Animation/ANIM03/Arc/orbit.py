import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import csv
def trajectory(rate,hz,r,side,mode,leg):
    # Isolated single stance, no preceding Follow, no prior weight velocity.
    pos=Vec()
    target=Vec((r,0,0))
    dt=1/hz
    follow=Vec()
    age=0
    rows=[]
    while age<.100001:
        f=(target-pos).normalized()
        right=Vec((-f.y,f.x,0))
        d=(target-pos).length
        angular=math.radians(rate)
        pure=mode=='orbit'
        vt=min(600 if pure else 600/math.sqrt(2),angular*d)
        forward=0 if pure else -600/math.sqrt(2)
        w=vt/(vt+abs(forward))
        phase=age+(.3 if leg=='l' else 0)
        key='RunRight' if side==1 else 'RunLeft'
        p=blend(get('RunBack',phase),get(key,phase),w)
        apply(p,[.58,.58])
        def world(n):
            v=P[n+'_'+leg].head*100
            return pos-f*v.y-right*v.x+Vec((0,0,v.z))
        foot,ball=world('foot'),world('ball')
        yaw=math.atan2(f.y,f.x)
        if not rows:
            start,toe=foot,ball
        error=start-foot
        error.z=0
        if error.length>10:error=error.normalized()*10
        error.z=min(5,max(0,8.8-foot.z))
        goal=Vec((f.dot(error),right.dot(error),error.z))
        diff=goal-follow
        follow+=diff if diff.length<=135*dt else diff.normalized()*135*dt
        shift=f*follow.x+right*follow.y
        rows.append((age,(foot-start).xy.length,(foot+shift-start).xy.length,(ball+shift-toe).xy.length,math.degrees(yaw),d,vt))
        if pure:
            angle=vt/d*dt
            step=(1-math.cos(angle))*d*f+side*math.sin(angle)*d*right
        else:step=(forward*f+side*vt*right)*dt
        pos+=step
        age+=step.length/600
    return [len(rows),*[round(max(v),4) for v in list(zip(*rows))[1:4]],round(rows[-1][5],4),round(rows[0][6],4)]
with (out/'orbit.csv').open('w',newline='') as f:
    write=csv.writer(f,lineterminator='\n').writerow
    write(['limit','fps','radius','side','case','support','frames','ankleRaw','ankleFollow','ballFollow','endR','initialTangent'])
    for rate in [180,210]:
        for hz in [30,60]:
            for r in [66,82,95,108,140,164,191,220]:
                for sign in [-1,1]:
                    for k in ('orbit','away'):
                        for leg in 'rl':
                            write([rate,hz,r,sign,k,leg,*trajectory(rate,hz,r,sign,k,leg)])
