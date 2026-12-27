import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from chain import *
import arc as api
import build as b
api.P=b.P
def head(n,p):
    bone=b.P[n]
    r=bone.bone.matrix_local
    if n=='root':return r.translation
    parent=bone.parent
    return head(parent.name,p)+worldq(parent.name,p)@(r.translation-parent.bone.matrix_local.translation+r.to_3x3()@p[n][1])
def move(p,s,delta):
    arm,elbow,hand=['upperarm'+s,'lowerarm'+s,'hand'+s]
    a,b,c=[head(n,p) for n in (arm,elbow,hand)]
    r1,r2,r3=[worldq(n,p) for n in (arm,elbow,hand)]
    L,M=(b-a).length,(c-b).length
    end=c+delta
    v=end-a
    x=v.normalized()
    pole=b-a
    pole=(pole-x*pole.dot(x)).normalized()
    if v.length>L+M-.001:
        v=x*(L+M-.001)
        end=a+v
    d=(L*L-M*M+v.length_squared)/(2*v.length)
    k=a+x*d+pole*math.sqrt(max(0,L*L-d*d))
    setworld(arm,p,(b-a).rotation_difference(k-a)@r1)
    setworld(elbow,p,(c-b).rotation_difference(end-k)@r2)
    setworld(hand,p,r3)
def soft(i,t,duration):
    p=query(i,66,t)[0]
    dt=t-hit(i)
    envelope=ease(t/.052)*ease((duration-t)/.125)
    side='_r' if i==2 else '_l'
    # Maintain the original wrist orientation, chest and shoulder rotation.
    off='_l' if i==2 else '_r'
    u=-head('hand'+off,p).y
    move(p,off,Vec((0,max(0,u-.205)*.91*envelope,0)))
    # Let the shoulder complete its turn while the elbow yields.
    pulse=ease((dt+.11)/.07)*ease((.18-dt)/.07)
    retreat=[.009,.006,.012][i-1]
    lead=ease((-dt-.006)/.047)
    back=ease((dt-.006)/.055)
    z=ease((dt+.035)/.078)*ease((.155-dt)/.075)
    move(p,side,Vec(([-.034,.025,-.043][i-1]*pulse*(1-.85*max(lead,back)),(retreat+.055*lead+.072*back)*pulse,.038*z)))
    return p
takes=[]
for i in (1,2,3):
    key='Punch'+str(i)
    d=meta[key]['duration_s']
    N=round(60*d)
    takes.append(b.author(f'Yield{i}_066',d,lambda t:soft(i,t,d),[d*j/N for j in range(N+1)]+[hit(i)],hit(i),meta[key]['recover_s']))
b.ad.action=None
b.restcheck()
b.ad.action=takes[0]
b.ad.action_slot=takes[0].slots[0]
b.s.frame_start,b.s.frame_end=1,54
b.s.frame_set(14)
b.s['ANIM03_rig']=b.sha(b.ta)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Yield.blend'),compress=True)
