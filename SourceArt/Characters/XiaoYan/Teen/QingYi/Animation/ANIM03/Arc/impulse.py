import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from softproof import *
# Distances are consumed from an external sweep, never calculated by gameplay code here.
times=[.22,.20,.32,.28]
prep=[.100,.080,.110,.120]
settle=[.103,.090,.126,.135]
maximum=[32,26,42,50]
gaps=[108,82,66,170]
def source(i,gap,t):
    h=times[i-1]+t
    if i==4:return get('Burst',h),hands('Burst',h)
    p,w=query(i,gap,h)
    if gap<79:p=blend(p,alt(i,h)[0],clamp((79-gap)/13),upper)
    return p,w
def push(i,t,d,left):
    # +X = player forward; z = additional ankle height. Positive pitch points the toe down.
    load=clamp(d/32)
    if left:
        k=ease((t+prep[i-1])/prep[i-1]) if t<0 else 0.
        return min(.54*d,26)*k,(.55+3.95*load)*k,-(3+5*load)*k
    a=ease((t+prep[i-1]*.7)/(.7*prep[i-1])) if t<0 else 1.
    b=ease((t-.012)/(settle[i-1]-.012))
    k=a*(1-b)
    pitch=(3+19*load)*k
    rad=math.radians(pitch)
    # Roll about the ground toe before release. Pull trailing foot under pelvis as weight settles.
    x=16*(1-math.cos(rad))+8.8*math.sin(rad)
    z=(12.9 if t<0 else 16)*math.sin(rad)+8.8*(math.cos(rad)-1)
    if d==0:x=0
    if t>=0:
        x-=min(.77*d,29)*(1-b)
        z+=load*((2+clamp((d-32)/18)*2.8)*(1-b)+4*math.sin(math.pi*b))
    return x,z,pitch
def legs(p,i,t,d):
    res=p.copy()
    for s in ('_l','_r'):
        x,z,angle=push(i,t,d,s=='_l')
        if not (x or z or angle):continue
        thigh,calf,foot,ball=[n+s for n in ('thigh','calf','foot','ball')]
        hip,knee,end=[P[k].head.copy() for k in [thigh,calf,foot]]
        u,v=knee-hip,end-knee
        dst=end+Vec((0,-x,z))*.01
        ray=dst-hip
        limit=u.length+v.length-.008
        if ray.length>limit:
            ray.y=math.copysign(math.sqrt(max(0,limit**2-ray.z**2-ray.x**2)),ray.y)
        pole=(u-u.project(ray)).normalized()
        k=(u.length_squared-v.length_squared+ray.length_squared)/(2*ray.length)
        m=ray.normalized()*k+pole*math.sqrt(max(0,u.length_squared-k*k))
        tq=u.rotation_difference(m)@worldq(thigh,p)
        cq=v.rotation_difference(ray-m)@worldq(calf,p)
        fq=Quaternion((1,0,0),math.radians(angle))@worldq(foot,p)
        for n,w in [(thigh,tq),(calf,cq),(foot,fq)]:setworld(n,res,w)
    return res
def assess():
    with (out/'impulse.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['punch','d','gap','ms','origL','origR','frontX','frontZ','rearX','rearZ','leftKnee','rightKnee','minSoleL','minSoleR','rad','upperErr','frontWorld','rearWorld'])
        for i in range(1,5):
            for d in sorted(set([0,8,[32,26,16,50][i-1],maximum[i-1]])):
                log=[]
                for j in range(-15,19):
                    t=j/120
                    gap=gaps[i-1] if d==[32,26,16,50][i-1] else 66 if i!=4 else 170
                    p,wrist=source(i,gap,t)
                    apply(p,wrist)
                    guard={n:P[n].head.copy() for n in P.keys() if not n.startswith(('thigh','calf','foot','ball'))}
                    old=[-100*P['foot_'+s].head.y for s in 'lr']
                    q=legs(p,i,t,d)
                    apply(q,wrist)
                    err=max((v-P[k].head).length*100 for k,v in guard.items())
                    assert err<1e-4
                    assert all(p[n]==q[n] for n in guard)
                    ankle=[c for s in 'lr' for c in (-100*P['foot_'+s].head.y,100*P['foot_'+s].head.z)]
                    v=[xyz('Boot_'+s)*100 for s in 'LR']
                    sole=[float(a[:,2].min()) for a in v]
                    bend=[math.degrees(P['thigh_'+s].vector.angle(P['calf_'+s].vector)) for s in 'lr']
                    dist=gap+(d if t<0 else 0)
                    rad=min(float(np.sqrt(a[:,0]**2+(a[:,1]+dist)**2).min()) for a in v)
                    world=[ankle[n]+(d if t>=0 else 0) for n in (0,2)]
                    w([round(a,5) for a in [i,d,gap,t*1000,*old,*ankle,*bend,*sole,rad,err,*world]])
                    log.append([min(sole),rad,min(bend),max(bend),*world])
                print(i,d,'sole rad knees',*[round(x,3) for x in [min(a[0] for a in log),min(a[1] for a in log),min(a[2] for a in log),max(a[3] for a in log)]],'event',*[round(log[15][s]-log[14][s],2) for s in (4,5)],flush=True)
if __name__=='__main__':assess()
