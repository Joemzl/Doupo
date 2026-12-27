import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from chain import *
readfixed('Swing.blend',['A_QY_RunClear','A_QY_RunStartClear'])
readfixed('ReviewC3.blend',['A_QY_StudyBack','A_QY_StudySettle','A_QY_StudyJump'])
def lerpn(a,b,w,lower=False):
    def mix(n):
        x,v=a[n]
        y,t=b[n]
        if x.dot(y)<0:y=-y
        return (x*(1-w)+y*w).normalized(),v.lerp(t,w)
    return {n:mix(n) if not lower or n.startswith(('thigh','calf','foot','ball')) else b[n] for n in a}
def heights(p):
    apply(p,[.58,.58])
    return [P[k+'_r'].head.z*100 for k in ('foot','ball')]+[xyz('Boot_R')[:,2].min()*100,P['foot_l'].head.z*100,xyz('Boot_L')[:,2].min()*100]
def solve(p):
    # Component-space rigid boot bounding rectangle. Do not change pelvis or foot orientation.
    apply(p,[.58,.58])
    p=p.copy()
    for side in ('_l','_r'):
        thigh,calf,foot,ball=[k+side for k in ('thigh','calf','foot','ball')]
        a,b,c=[P[n].head.copy() for n in (thigh,calf,foot)]
        q=worldq(foot,p)
        x,y,z=[(q@Vec(v)).z for v in [(1,0,0),(0,1,0),(0,0,1)]]
        minimum=.088*z+.057*abs(x)+max(.16*y,-.070*y)
        if c.z>=minimum:continue
        end=Vec((c.x,c.y,minimum))
        u,v=b-a,c-b
        d=end-a
        if d.length>=u.length+v.length:continue
        pole=(u-u.project(d)).normalized()
        k=(u.length_squared-v.length_squared+d.length_squared)/(2*d.length)
        knee=d.normalized()*k+pole*math.sqrt(max(0,u.length_squared-k*k))
        tq=u.rotation_difference(knee)@worldq(thigh,p)
        cq=v.rotation_difference(d-knee)@worldq(calf,p)
        for n,w in [(thigh,tq),(calf,cq),(foot,q)]:setworld(n,p,w)
    return p
def run():
    with (out/'edge.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['key','hz','time','source','alpha','ankleR','toeR','shoeR','ankleL','shoeL','flight','worldSoleMin'])
        for hz in (30,60,120):
            for kind,old in [('stop',get('RunClear',.13333333)),('jump',get('RunStartClear',1/6))]:
                last={}
                metrics={}
                jumps={}
                for j in range(int(.2*hz)+1):
                    t=j/hz
                    st=kind=='stop'
                    age=t if st else t+1/hz
                    src=get('RunStop',t) if st else get('StudyJump',age)
                    flight=0 if st else 360*(age/.55)*(1-age/.55)
                    a=ease(t/(.075 if st else .28/17))
                    mixed=lerpn(old,src,a)
                    tests=[('src',src),('UEproxy',mixed)]
                    if st:tests.append(('lower',solve(mixed)))
                    else:
                        for duration in [60,75,90]:
                            tests.append(('legs'+str(duration),lerpn(old,mixed,ease(t*1000/duration),True)))
                        for power in [1,1.35,1.55]:
                            tests.append(('curve'+str(power),lerpn(old,mixed,1-(1-clamp(t/.090))**power,True)))
                    for tag,p in tests:
                        h=heights(p)
                        w([kind,hz,round(t,6),tag,round(a,5),*[round(float(v),5) for v in h+[flight,flight+min(h[2],h[4])]]])
                        metrics[tag]=min(metrics.get(tag,100),flight+min(h[2],h[4]))
                        if j:jumps[tag]=max(jumps.get(tag,0),abs(last[tag]-h[0]))
                        last[tag]=h[0]
                print(hz,kind,'sole',metrics,'ankle step',jumps)
if __name__=='__main__':run()
