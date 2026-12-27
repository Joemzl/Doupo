import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wearcircle import *
from arc import setworld,worldq
from rim import jobs,dist
def toworld(t,v):
    x,y=t['face']
    return Vec((t['p'][0]+100*(-x*v.y+y*v.x),t['p'][1]+100*(-y*v.y-x*v.x),v.z*100))
def local(t,v):
    x,y=t['face']
    a,b=v[0]-t['p'][0],v[1]-t['p'][1]
    return Vec((y*a-x*b,-x*a-y*b,v[2]))*.01
def localyaw(t,d):
    a,b=t['face']
    return Quaternion((0,0,1),math.atan2(b,a)-math.atan2(d[1],d[0]))
def aim(p,side,goal,q):
    thigh,calf,foot,ball=[k+side for k in ('thigh','calf','foot','ball')]
    a,b,c=[P[n].head.copy() for n in (thigh,calf,foot)]
    u,v=b-a,c-b
    d=goal-a
    margin=(u.length+v.length-d.length)*100
    if margin<.3:d=d.normalized()*(u.length+v.length-.003)
    pole=(u-u.project(d)).normalized()
    k=(u.length_squared-v.length_squared+d.length_squared)/(2*d.length)
    knee=d.normalized()*k+pole*math.sqrt(max(0,u.length_squared-k*k))
    tq=u.rotation_difference(knee)@worldq(thigh,p)
    cq=v.rotation_difference(d-knee)@worldq(calf,p)
    for n,w in [(thigh,tq),(calf,cq),(foot,q),(ball,q)]:setworld(n,p,w)
    return margin
def frame(z,i,j,h,job,sg,state):
    prev=z[i-1]
    t=z[j]
    wall=job=='wall'
    age=(j-i+1)/h
    duration=.5-.1*t['R']
    phase=age/duration
    # Study only the first transition. Retain circle cadence and roots.
    cp=circle(sg,66+42*t['R'],t['u'])
    if not wall:
        p=blend(get('Idle',0),cp,ease(age/.108))
    else:
        p=blend(cp,get('Idle',0),.42)
        # The wall feed starts in a run. Retain the measured pelvis displacement.
        p['pelvis']=(p['pelvis'][0],P['pelvis'].bone.matrix_local.to_quaternion().inverted()@(local(t,t['hip'])-P['pelvis'].bone.head_local))
    apply(p,[.58,.58])
    results={}
    for leg,k,m,suffix in [(1,'right','ballR','_r'),(-1,'left','ballL','_l')]:
        lead=sg==leg
        n='foot'+suffix
        ref=Vec(prev[k])
        refq=localyaw(t,Vec(prev[m])-ref)
        dest=P[n].head.copy()
        old=worldq(n,p)
        if not wall:
            if lead:
                w=ease(phase*3)
                # First touchdown is known from radius and integrated orbital angle.
                a=sg*math.pi*duration/3
                x,y=prev['face']
                f=Vec((math.cos(a)*x+math.sin(a)*y,-math.sin(a)*x+math.cos(a)*y))
                r=prev['d']
                predicted=dict(face=f,p=(prev['target'][0]-f.x*r,prev['target'][1]-f.y*r))
                b=sg*math.pi*duration*(-1/6)
                d=(.103 if r<90 else .176)-r*.01
                e=leg*(.186 if r<90 else .163)
                hit=toworld(predicted,Vec((-(math.sin(b)*d+math.cos(b)*e),-(.01*r+math.cos(b)*d-math.sin(b)*e),.088)))
                v=local(t,ref.lerp(hit,w))
                v.z+=.061*math.sin(math.pi*min(1,phase*3))**2
                yaw=math.atan2(f.y,f.x)+b+math.radians(leg*13)
                q=refq.slerp(localyaw(t,(math.cos(yaw),math.sin(yaw))),w)
                if phase>=1/3-1e-6:continue
            else:
                w=ease(1-(1-clamp((phase-1/6)/.41))**1.85)
                if w>=1:continue
                v=local(t,ref).lerp(dest,w)
                v.z+=.045*math.sin(math.pi*clamp((phase-1/6)/.41))**2
                q=refq.slerp(old,w)
        else:
            # Only this measured short scrape. Treat the last swing as one step, then settle.
            if lead:
                w=ease(age/.18)
                if 'hit' not in state:
                    speed=dist(t['p'],prev['p'])*h
                    state['hit']=toworld(prev,Vec((-sg*(.304+.0018*speed),.034,.088)))
                v=local(t,ref.lerp(state['hit'],w))
                v.z+=.022*math.sin(math.pi*min(1,age/.18))**2
                q=localyaw(t,prev['face'])
            else:
                if age>.18 and 'next' not in state:
                    speed=dist(t['p'],z[j-1]['p'])*h
                    state['next']=toworld(t,Vec((sg*(.176-.0024*speed),-.098,.088)))
                w=ease((age-.18)/.24)
                v=local(t,ref.lerp(state.get('next',ref),w))
                v.z+=.049*math.sin(math.pi*clamp((age-.18)/.24))**2
                q=refq.slerp(localyaw(t,prev['face']),w)
        results[k]=aim(p,suffix,v,q)
    dressed(p)
    return p,results
def test():
    with (out/'rimProbe.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['hz','frame','round','job','leg','support','oldToeStep','toeStep','sole','reachLeft','hipZ','span','bootPairs','pantPairs','kneeGap','ankleX','ankleY','toeX','toeY'])
        for h in (30,60):
            for z,i,job,sg in jobs(h):
                state={}
                last={k:Vec(z[i-1][m]) for k,m in [('left','ballL'),('right','ballR')]}
                l=[]
                for j in range(i,i+(round(.5*h) if job=='wall' else round(.30*h))):
                    t=z[j]
                    p,result=frame(z,i,j,h,job,sg,state)
                    dep=bpy.context.evaluated_depsgraph_get()
                    def pairs(k):
                        a,b=[BVHTree.FromObject(obs[k+s],dep) for s in 'LR']
                        return len(a.overlap(b))
                    count=pairs('Boot_'),pairs('Trouser_')
                    if count[1] and not result:
                        standing=circle(sg,66+42*t['R'],t['u'])
                        dressed(standing)
                        assert count[1]==pairs('Trouser_')
                        print('source',h,j,t['u'],count[1],flush=True)
                    age=(j-i+1)/h
                    for leg,k,m,suffix in [(1,'right','ballR','_r'),(-1,'left','ballL','_l')]:
                        lead=sg==leg
                        if job=='wall':plant=(age>=.18 if lead else age<=.18 or age>=.42)
                        else:
                            ph=age/(.5-.1*t['R'])
                            plant=1/3-1e-6<=ph<=2/3+1e-6 if lead else ph<=1/6+1e-6
                        toe=toworld(t,P['ball'+suffix].head)
                        ankle=toworld(t,P['foot'+suffix].head)
                        row=[int(plant),dist(t[m],z[j-1][m]),dist(toe,last[k]),float(xyz('Boot_'+m[-1])[:,2].min()*100),result.get(k,99),P['pelvis'].head.z*100,(P['foot_l'].head-P['foot_r'].head).xy.length*100,*count,(P['calf_l'].head-P['calf_r'].head).length*100,*ankle.xy,*toe.xy]
                        l.append(row)
                        write([h,j,t['r'],job,k,*[round(v,4) for v in row]])
                        last[k]=toe
                a=np.array(l)
                print(h,i,'low reach gap',a[:,[3,4,9]].min(axis=0),'pairs',a[:,[7,8]].max(axis=0),'hip',np.max(abs(np.diff(a[::2,5]))),flush=True)
if __name__=='__main__':test()
