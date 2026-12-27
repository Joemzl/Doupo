"""Armature-space solve, Blender metres. Does not change actor facing or bone lengths."""
import math
from mathutils import Vector as V,Quaternion as Q
nodes=(66,82,95,108,112)
side=lambda i:'_r' if i==2 else '_l'
name=lambda i,d:f'Close{i}_{d:03}'
def chamber(P,p,i):
    # Smooth limit on the active elbow while coiling. Retain the wrist axis.
    n='lowerarm'+side(i)
    r=P[n].bone.matrix_local.to_quaternion()
    a=P['upperarm'+side(i)].bone
    u=(a.tail_local-a.head_local).normalized()
    v=(r@p[n][0]@r.inverted())@(P[n].bone.tail_local-P[n].bone.head_local).normalized()
    theta=math.degrees(u.angle(v))
    if theta>135:
        limit=135+7*math.tanh((theta-135)/7)
        p[n]=(r.inverted()@Q(v.cross(u).normalized(),math.radians(theta-limit))@r@p[n][0],V())
    return p

def recoil(P,p,i,d,t):
    # Roll the striking upper arm toward the ribs as the pelvis completes the drive.
    key='upperarm'+side(i)
    reach=(112-d)/46
    u=min(1,t/(.072,.061,.049)[i-1])
    v=max(0,min(1,(t-.080)/.113))
    w=u*(2-u)*(1-v*v*(3-2*v))
    angle=math.radians((13,10,12)[i-1])*reach**2*w
    def q(n):
        b=P[n].parent
        basis=P[n].bone.matrix_local.to_quaternion()
        return (q(b.name) if b else Q())@basis@p[n][0]@basis.inverted()
    parent=q('clavicle'+side(i))@P[key].bone.matrix_local.to_quaternion()
    p[key]=(parent.inverted()@Q((1,0,0),angle)@parent@p[key][0],V())
    return p

def solve(P,p,i,d,depth):
    p=p.copy()
    def basis(n):return P[n].bone.matrix_local.to_quaternion()
    def q(n):
        b=P[n].parent
        return (q(b.name) if b else Q())@basis(n)@p[n][0]@basis(n).inverted()
    def head(n):
        b=P[n].parent
        loc=P[n].bone.head_local
        if not b:return loc
        return head(b.name)+q(b.name)@(loc-b.bone.head_local)+basis(n)@p[n][1]
    def put(n,r):
        p[n]=(basis(n).inverted()@q(P[n].parent.name).inverted()@r@basis(n),V())
    sign=-1 if i==2 else 1
    arm,fore,hand=[n+side(i) for n in ('upperarm','lowerarm','hand')]
    closeness=(112-d)/46
    src={n:q(n) for n in [arm,fore,hand,'neck']}
    # Unwind the thorax toward guard. The gaze is preserved in component space.
    yaw=sign*math.radians((18,20,23)[i-1]*closeness)
    back=math.radians(-(13,14,15)[i-1]*closeness)
    put('spine_01',Q((1,0,0),back)@Q((0,0,1),yaw)@q('spine_01'))
    put('neck',src['neck'])
    def direction(n):return P[n].bone.tail_local-P[n].bone.head_local
    a,b=direction(arm),direction(fore)
    L,M=a.length,b.length
    goal=V((sign*((.055,.056,.041)[i-1]+closeness*(.080,.075,.112)[i-1]),-depth*.01,(1.147,1.119,1.144)[i-1]-closeness*(.028,.043,.014)[i-1]))
    vec=goal-head(arm)
    z=vec.normalized()
    pole=V((sign*((.12,.23,.48)[i-1]+closeness*(.27,.47,.7)[i-1]),.05,-1))
    v=(pole-z*pole.dot(z)).normalized()
    assert abs(L-M)<vec.length<L+M,(i,d,depth,vec.length,L+M)
    t=(vec.length_squared+L*L-M*M)/(2*vec.length)
    elbow=z*t+v*math.sqrt(L*L-t*t)
    r=(src[arm]@a).rotation_difference(elbow)@src[arm]
    swing=(src[fore]@b).rotation_difference(vec-elbow)
    put(arm,r)
    put(fore,swing@src[fore])
    put(hand,swing@src[hand])
    assert (head(hand)-goal).length<1e-5
    return p
