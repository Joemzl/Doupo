"""B experimental collision response and immediate Pull. No gameplay state writes."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from back_check import *
def delta(n):return P[n].bone.tail_local-P[n].bone.head_local
def orient(n,q,parent,p):
    r=P[n].bone.matrix_local.to_quaternion()
    p[n]=(r.inverted()@parent.inverted()@q@r,Vec())
def world(n):
    b=P[n]
    return b.matrix.to_quaternion()@b.bone.matrix_local.to_quaternion().inverted()
def ik(p,suffix,target,q):
    thigh,calf,foot,ball=[n+suffix for n in ('thigh','calf','foot','ball')]
    v=target-P[thigh].head
    l,m=delta(thigh).length,delta(calf).length
    assert v.length<l+m,(suffix,v.length)
    z=v.normalized()
    pole=Vec((-.2 if suffix=='_r' else .2,-1,0))
    pole=(pole-z*pole.dot(z)).normalized()
    d=(l*l+v.length_squared-m*m)/(2*v.length)
    knee=z*d+pole*math.sqrt(l*l-d*d)
    r=delta(thigh).rotation_difference(knee)
    c=delta(calf).rotation_difference(v-knee)
    orient(thigh,r,world('pelvis'),p)
    orient(calf,c,r,p)
    orient(foot,q,c,p)
    orient(ball,q,q,p)
def stop(t):
    # Snapshot only after the sweep returns a hard stop. No remaining world travel.
    src=get('B',t)
    vs=apply(src,t)
    targets={}
    for i,suffix in enumerate(('_r','_l')):
        ankle=P['foot'+suffix].head.copy()
        landed=min(vs[j].co.z for j in soles[i])<.015
        targets[suffix]=(ankle,world('foot'+suffix),landed)
    def pose(u):
        if u<=.068:p=blend(src,get('B',.257),ease(u/.068))
        elif u<=.10:p=get('B',.257+.023*ease((u-.068)/.032))
        else:p=get('Settle',u-.10)
        apply(p,t+u)
        for i,suffix in enumerate(('_r','_l')):
            a=1-2*i
            ankle,q,landed=targets[suffix]
            plant=Vec((-.169*a,.002+.128*a,.088))
            k=ease(u/(.058 if i==0 else .077))
            if landed:
                # Foot stays there on impact. Pick up, replace, never slide home.
                k=ease((u-(.086 if i==0 else .165))/.075)
            dest=ankle.lerp(plant,ease(k))
            dest.z=ankle.z*(1-k)+plant.z*k
            dest.z+=math.sin(math.pi*k)*(.064 if landed else .035)
            ik(p,suffix,dest,q.slerp(Quaternion((0,0,1),math.radians(-9*a)),k))
        return p
    return pose
def pull(u):
    # Retain a live clock. Both clips plant on the same stance, so restore it after the blend.
    p=blend(get('Settle',u),get('Pull',u),ease(u/.105))
    apply(p,D+u)
    for i,suffix in enumerate(('_r','_l')):
        a=1-2*i
        ik(p,suffix,Vec((-.169*a,.002+.128*a,.088)),Quaternion((0,0,1),math.radians(-9*a)))
    return p
if __name__=='__main__':
    report={}
    for name,fn in [('early',stop(.033)),('flight',stop(.133)),('brake',stop(.235)),('pull',pull)]:
        last={}
        peak=0
        floor=10
        move=0
        hits=[]
        for j in range(73):
            t=j/240
            p=fn(t)
            vs=apply(p,t+D)
            for i,suffix in enumerate(('_r','_l')):
                x=P['foot'+suffix].head.copy()
                z=min(vs[l].co.z for l in soles[i])*100
                floor=min(floor,z)
                if suffix in last:
                    a,h=last[suffix]
                    peak=max((x-a).length*100,peak)
                    if max(z,h)<1.0:move=max(move,(x-a).xy.length*100)
                last[suffix]=(x,z)
            if j%4==0:
                trees={n:f(vs) for n,f in sections.items()}
                for pair in tests:
                    a,b=pair.split('/')
                    if trees[a].overlap(trees[b]):hits.append([j,pair])
        report[name]=dict(minZ=floor,ankleStep240=peak,under1cmStep240=move,hits=hits)
        print(name,report[name])
    (here/'events.json').write_text(json.dumps(report,indent=2)+'\n')
