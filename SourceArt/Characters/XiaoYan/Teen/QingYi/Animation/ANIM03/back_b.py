"""Independent TA10_v01 B take. Uses A's rig, authoring and 2-bone solve only."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build as b
from build import Vec,Q,rot,turn,curve,aim,stance,author,ease,distance,D,bpy
h=D/17
# Low folded guard; one long push, split the feet early, gather into compression.
def foot(a):
    lead=a>0
    p=stance(a)
    out=(2 if lead else 3)*h
    land=(14 if lead else 15)*h
    p.y+=-distance(min(out,t)) if t<.13 else 4.5-distance(max(land,t))
    if lead:
        k=curve(t,(out,0),(.122,1),(.174,.96),(land,0))
        y=curve(t,(out,.13-distance(out)),(.132,.55),(13*h,.538),(land,.13+4.5-distance(land)))
        lift=curve(t,(out,0),(.093,1),(.16,.86),(13*h,.78),(land,0))
        tilt=5*lift-12*k-13*curve(t,(.17,0),(13*h,1),(land,0))
        x=-.169-.066*k
    else:
        k=curve(t,(out,0),(.112,.81),(.143,1),(.191,.61),(land,0))
        y=curve(t,(out,-.126-distance(out)),(.131,-.466),(.184,-.317),(land,-.126+4.5-distance(land)))
        lift=curve(t,(out,0),(.102,.62),(.154,1),(.199,.87),(land,0))
        tilt=-19*k
        x=.169+.013*k
    if out<t<land:
        p=Vec((x,y,.088+lift*(.134 if lead else .145)))
    # Bias at interior support knots for half-frame curvature of the 17-interval bake.
    if 0<t<D:
        p.z+=curve(t,(0,0),(h,.010),(2*h,.006),(3*h,.004),(4*h,0),(13*h,0),(14*h,.006),(15*h,.009),(16*h,.003),(D,0))
        if t<=out:p.y+=curve(t,(0,0),(h,.0004),(2*h,.007),(3*h,.007))
        if t>=land:p.y-=curve(t,(14*h,.005),(15*h,.006),(16*h,.003),(D,0))
    return p,tilt,-9*a
b.footpath=foot
def shape(time):
    global t
    t=time
    b.world,b.pose={},{}
    b.clip,b.t,b.side='DodgeBack',t,0
    low=curve(t,(0,.042),(.046,.240),(.084,.209),(.148,.238),(.205,.198),(.23,.229),(.257,.282),(.28,.252),(.336,.176),(.425,.056),(.48,.042))
    retreat=curve(t,(0,0),(h,0),(.05,.062),(.118,.108),(.190,.085),(.24,.082),(.265,.116),(.32,.060),(.48,0))
    torque=curve(t,(0,0),(.036,-8),(.119,14),(.178,12),(.256,-6),(.48,0))
    yaw=curve(t,(0,0),(.047,-12),(.113,-23),(.171,-28),(.25,-15),(.32,-14),(.48,0))
    pitch=curve(t,(0,5),(.039,33),(.101,22),(.14,28),(.215,31),(.26,39),(.316,26),(.48,5))
    k=curve(t,(0,0),(.042,.36),(.097,.95),(.158,1),(.23,.80),(.27,.70),(.34,.58),(.48,0))
    b.offset=Vec((-.028*k,retreat,-low))
    turn('root',Q())
    turn('pelvis',rot(0,0,torque),b.offset)
    turn('spine_01',rot(pitch*.68,-5*k,.5*(yaw+torque)))
    turn('spine_02',rot(pitch,-8*k,yaw))
    turn('neck',rot(pitch*.48,-3*k,yaw*.35))
    turn('head',rot(3.75+3*k,-2*k,-3*k))
    for a,suffix in ((1,'_r'),(-1,'_l')):
        b.leg(a,suffix)
        turn('clavicle'+suffix,rot(pitch,-8*k,yaw))
        u=Vec((-.31*a,.05+.055*a,-1)).normalized()
        v=Vec((.12*a,-.73-.14*a,-.79)).normalized()
        if a>0:
            w=curve(t,(0,0),(.04,.14),(.116,1),(.186,.93),(.248,.65),(.329,.30),(.48,0))
            u=u.slerp(Vec((-.60,.91,-.18)).normalized(),w)
            v=v.slerp(Vec((-.78,.66,-.28)).normalized(),w)
            hand=v
        else:
            u=u.slerp(Vec((.42,-.69,-.52)).normalized(),k)
            v=v.slerp(Vec((-.22,-1,.28)).normalized(),k)
            hand=v.slerp(Vec((-.21,-.25,.87)).normalized(),.66*k)
        aim('upperarm'+suffix,u)
        aim('lowerarm'+suffix,v)
        aim('hand'+suffix,hand)
    return b.pose
def save(shape,file):
    take=author('DodgeBack',D,shape,[D*i/68 for i in range(69)],recovery=.25)
    author('DodgeBackSettle',.20,lambda u:shape(D+u))
    b.ad.action=None
    for a in b.old.values():bpy.data.actions.remove(a)
    b.restcheck()
    b.ad.action=take
    b.ad.action_slot=take.slots[0]
    b.s.frame_start,b.s.frame_end=1,18
    b.s.frame_set(9)
    b.s['ANIM03_rig']=b.sha(b.ta)
    bpy.ops.wm.save_as_mainfile(filepath=str(b.here/file),compress=True)
if __name__=='__main__':save(shape,'Back_B.blend')
