import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import build as b
import arc as api
api.P=b.P
def ankle(radius,sign,leg,u,duration):
    # The longer free side run uses no orbit rotation or circle IK weights.
    lead=sign==leg
    x=.143 if lead else -.158
    y=leg*.123
    span=.100/duration
    time=u*duration
    z=.088
    pitch=0
    if u<=span:
        y-=sign*6*(time-.050)
    else:
        t=(time-.100)/(duration-.100)
        leave=.053*math.tanh((time-.100)/.009)
        enter=.053*math.tanh((duration-time)/.009)
        f=ease(t)
        y+=sign*(-(.30+leave)*(1-f)+(.30+enter)*f)
        lift=math.sin(math.pi*t)**2
        # Keep the free boot on its side of the support line as the feet pass.
        passphase=t if lead else 1-t
        y+=leg*.237*ease(passphase/.235)*ease((.71-passphase)/.31)
        y+=leg*.193*ease(passphase/.31)*ease((.427-passphase)/.107)
        z+=lift*(.172 if lead else .155)
        x+=lift*(.032 if lead else -.046)
        pitch=math.radians(23*lift*(1-2*t))
    yaw=math.radians(leg*(17 if lead else 8))
    return Vec((-y,-x,z)),Quaternion((0,0,1),-yaw)@Quaternion((1,0,0),pitch)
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
        crossing=.5+.5*math.cos(cycle-(1.94 if sign>0 else 1.94+math.pi))
        pole=Vec((-(.30+.455*crossing**2)*a-.13*sign,-1,0))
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
for direction,name in [(1,'R'),(-1,'L')]:
    takes.append(b.author('PassSide'+name,.4,lambda t:pose(0,direction,t,.4)))
b.ad.action=None
b.restcheck()
b.ad.action=takes[0]
b.ad.action_slot=takes[0].slots[0]
b.s.frame_start,b.s.frame_end=1,25
b.s.frame_set(7)
b.s['ANIM03_rig']=b.sha(b.ta)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'PassSide.blend'),compress=True)
