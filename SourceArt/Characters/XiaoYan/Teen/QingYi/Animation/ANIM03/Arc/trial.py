import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
from dodge import samples,project
from fitcheck import pairscan
import csv
c3=out/'ReviewC3.blend'
with bpy.data.libraries.load(str(c3)) as (src3,dst3):
    names=list(src3.actions)
    dst3.actions=names.copy()
aliases={'DodgeBack':'StudyBack','DodgeBackSettle':'StudySettle','Jump':'StudyJump'}
for name,a in zip(names,dst3.actions):
    k=name[5:]
    d=a['duration_s']
    meta[k]=dict(duration_s=d)
    count=round(d*60)
    ad=rig.animation_data_create()
    ad.action=a
    ad.action_slot=a.slots[0]
    frames=baked[k]=[]
    for j in range(count+1):
        f=1+60*d*j/count
        s.frame_set(int(f),subframe=f%1)
        assert P['root'].matrix_basis.is_identity
        frames.append({b.name:(b.rotation_quaternion.normalized(),b.location.copy()) for b in P})
    ad.action=None
for k in aliases:baked['old'+k]=baked[k]
def select(new):
    for k in aliases:baked[k]=baked[aliases[k] if new else 'old'+k]
def inverse(x):
    lo,hi=0.,.28
    for j in range(40):
        m=(lo+hi)/2
        if distance(m)<x:lo=m
        else:hi=m
    return hi
cross=inverse(2.10)
def arrest(t,at,known):
    # Preflight is a read-only query. Only shorten the visual flight on a known static obstacle.
    if at<.05:
        p,w=defense(t)
        apply(p,w)
        for a,suffix in ((1,'_r'),(-1,'_l')):
            ik(p,suffix,Vec((-.169*a,.002+.128*a,.088)),Quaternion((0,0,1),math.radians(-9*a)))
        return p,w
    trigger=at-.070 if known else at
    if t<=trigger:return defense(t)
    p,w=defense(trigger)
    apply(p,w)
    feet=[(P['foot'+s].head.copy(),world('foot'+s)) for s in ('_r','_l')]
    u=t-trigger
    phase=.096 if known else .065
    if u<phase:p,w=lerp((p,w),defense(.257),ease(u/phase))
    else:p,w=defense(.257+(u-phase))
    apply(p,w)
    for j,suffix in enumerate(('_r','_l')):
        a=1-2*j
        span=(.070 if known else .029)+.013*j
        x,q=feet[j]
        k=ease(u/span)
        rest=Vec((-.169*a,.002+.128*a,.088))
        plant=Vec((-.206*a,.002+.201*a,.088))
        target=x.lerp(plant,k)
        target.z+=.048*math.sin(math.pi*k) if known else 0
        replace=ease((t-at-(.049+.05*j))/.048)
        target=target.lerp(rest,replace)
        target.z+=.036*math.sin(math.pi*replace)
        ik(p,suffix,target,q.slerp(Quaternion((0,0,1),math.radians(-9*a)),k))
    return p,w
def trial(k,t,new):
    select(new)
    if k in ('stationary','wall','hard'):
        at={'stationary':1/30,'wall':cross,'hard':.133}[k]
        m=Vec((0,0 if k=='stationary' else min(distance(at),distance(t)),0))
        if new:
            p,w=arrest(t,at,k=='wall')
        elif k=='hard':p,w=blocked(t)
        else:
            # CL SourceTime after Sweep/Brake as logged for Court R12 and R42.
            event=1/30 if k=='stationary' else 5/30
            age=t+(max(t,.28*15.6/17)-t)*ease((t-event)/.068) if t>=event else t
            p,w=defense(age)
        if k=='hard' and t>D:
            u=t-D
            p,w=lerp((p,w),strike('Pull',u),ease(u/.105))
            apply(p,w)
            fixed=p.copy()
            for a,suffix in ((1,'_r'),(-1,'_l')):
                ik(fixed,suffix,Vec((-.169*a,.002+.128*a,.088)),Quaternion((0,0,1),math.radians(-9*a)))
            p=blend(p,fixed,ease(u/.03))
        apply(p,w)
        return m
    return play(k,t)
def measure():
    print('cross',cross)
    report={}
    with (out/'study.csv').open('w',newline='') as file:
        write=csv.writer(file,lineterminator='\n').writerow
        write(['case','new','ms','ankleGap','kneeGap','RankleDeg','RshinDeg','Rsole','Lsole','Rknee','Lknee','RballZ','LballZ','ankleStep','handSpan','pxAnkle','pxBall'])
        for k,d in [('DodgeBack',.48),('Jump',.75),('wall',.48),('hard',.54),('stationary',.48),('DodgePull',.52),('ReleasePull',.52)]:
            for new in [False,True]:
                last=None
                peak={}
                rows=[]
                for j in range(math.ceil(d*120)+1):
                    t=j/120
                    m=trial(k,t,new)
                    def head(n):return P[n].head.copy()*100
                    def gap(n):return (head(n+'_l')-head(n+'_r')).length
                    a,b,c=head('calf_r'),head('foot_r'),head('ball_r')
                    ankle=math.degrees((a-b).angle(c-b))
                    shin=math.degrees(math.asin(abs((b-a).normalized().z)))
                    z=[float(xyz('Boot_'+s)[:,2].min()+m.z)*100 for s in 'RL']
                    knees=[math.degrees(P['thigh_'+s].vector.angle(P['calf_'+s].vector)) for s in 'rl']
                    pts=[head('foot_'+s) for s in 'rl']
                    step=max((u-v).length for u,v in zip(last,pts)) if last else 0
                    last=pts
                    px=[]
                    if 0<j<=32 and j%2==0 and k=='DodgeBack':
                        row=samples[275+j//2]
                        def pr(n):
                            v=head(n)
                            return project(row,row['p']+Vec((-v.x,v.y,v.z)))
                        px=[(pr(n+'_l')-pr(n+'_r')).x for n in ('foot','ball')]
                    values=[t*1000,gap('foot'),gap('calf'),ankle,shin,*z,*knees,*(head('ball_'+s).z+100*m.z for s in 'rl'),step,gap('hand'),*px]
                    rows.append(values)
                    write([k,int(new),*[round(f,3) for f in values],*(['',''] if not px else [])])
                    if new and j%6==0 and k not in ('DodgePull','ReleasePull'):
                        for pair,count in pairscan().items():
                            if count>peak.get(pair,[0])[0]:peak[pair]=[count,t]
                if new:report[k]=peak
                print(k,int(new),*[round(f,3) for f in [min(r[3] for r in rows),min(min(r[5:7]) for r in rows),max(r[11] for r in rows),max(x[1]-y[1] for x,y in zip(rows,rows[1:]))]],flush=True)
    (out/'trial.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':measure()
