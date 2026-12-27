import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import build as b
import arc as api
api.P=b.P
def ankle(radius,sign,leg,u,duration):
    lead=sign==leg
    x=(.103 if radius==66 else .176) if lead else (-.143 if radius==66 else -.168)
    y=leg*(.186 if radius==66 else .163)
    z=.088
    r=radius/100
    span=1/3
    def plant(a):
        theta=sign*math.pi*duration*a
        c,s=math.cos(theta),math.sin(theta)
        yaw=theta+math.radians(leg*(13 if lead else 7))
        return Vec((-(s*(x-r)+c*y),-(r+c*(x-r)-s*y),z)),yaw
    if u<=span:
        v,yaw=plant(u-span/2)
        return v,Quaternion((0,0,1),-yaw)
    q=(u-span)/(1-span)
    # Continue the plant tangent briefly then lift through a low arc.
    f=.019/duration
    a,ya=plant(span/2+f*math.tanh((u-span)/f))
    c,yc=plant(-span/2-f*math.tanh((1-u)/f))
    w=ease(q)
    v=a.lerp(c,w)
    lift=math.sin(math.pi*q)**2
    v.z+=lift*(.103 if radius==108 else .083)
    v.y+=(-.030 if lead else .033)*lift
    yaw=ya+(yc-ya)*w
    return v,Quaternion((0,0,1),-yaw)@Quaternion((1,0,0),math.radians(10*lift*(1-2*q)))
def pose(r,sign,t,d):
    u=(t/d)%1
    cycle=2*math.pi*u
    locom=get('RunRight' if sign==1 else 'RunLeft',.6*u)
    guard=get('Punch1',.106)
    p=blend(locom,guard,.42,upper)
    basis=b.P['pelvis'].bone.matrix_local
    v=Vec((-.027*math.cos(cycle-1.02),.004*math.sin(cycle),.765-.018*math.cos(2*(cycle-.94))))
    rot=b.rot(3,2.4*math.cos(cycle),-sign*3+3*math.sin(cycle))
    p['pelvis']=(basis.to_quaternion().inverted()@rot@basis.to_quaternion(),basis.to_quaternion().inverted()@(v-basis.translation))
    for a,s in [(1,'_r'),(-1,'_l')]:
        x,q=ankle(r,sign,a,(u if a>0 else u+.5)%1,d)
        thigh,calf,foot,ball=[k+s for k in ('thigh','calf','foot','ball')]
        hip=v+rot@(b.P[thigh].bone.head_local-basis.translation)
        ray=x-hip
        l,m=b.delta(thigh).length,b.delta(calf).length
        assert ray.length<l+m,(t,r,sign,a,ray.length,l+m)
        z=ray.normalized()
        pole=Vec((-.30*a-.13*sign,-1,0))
        pole=(pole-z*pole.dot(z)).normalized()
        link=(l*l+ray.length_squared-m*m)/(2*ray.length)
        bend=z*link+pole*math.sqrt(l*l-link*link)
        thighQ=b.delta(thigh).rotation_difference(bend)
        calfQ=b.delta(calf).rotation_difference(ray-bend)
        for n,par,world in [(thigh,rot,thighQ),(calf,thighQ,calfQ),(foot,calfQ,q),(ball,q,q)]:
            ref=b.P[n].bone.matrix_local.to_quaternion()
            p[n]=(ref.inverted()@par.inverted()@world@ref,Vec())
    return p
takes=[]
for r,d in [(66,.5),(108,.4)]:
    for sign,label in [(1,'R'),(-1,'L')]:
        takes.append(b.author(f'Circle{label}{r:03}',d,lambda t:pose(r,sign,t,d)))
b.ad.action=None
b.restcheck()
b.ad.action=takes[0]
b.ad.action_slot=takes[0].slots[0]
b.s.frame_start,b.s.frame_end=1,31
b.s.frame_set(4)
b.s['ANIM03_rig']=b.sha(b.ta)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Circle.blend'),compress=True)
