"""Upper-body-only defensive alternative. Retain B exactly below spine_01."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import back_b
from back_b import b,turn,aim,rot,Vec,curve
def defense(t):
    p=back_b.shape(t)
    w=curve(t,(0,0),(.032,0),(.09,1),(.18,1),(.26,.48),(.28,0))
    if w==0:return p
    source=p.copy()
    turn('spine_01',rot(10,-2,1))
    turn('spine_02',rot(15,-4,-21))
    turn('neck',rot(8,-2,-9))
    turn('head',rot(5,-1,-2))
    for a,side in ((1,'_r'),(-1,'_l')):
        turn('clavicle'+side,rot(15,-4,-21))
        if a<0:
            u=(.40,-.70,-.59)
            v=(-.33,-.62,.83)
            hand=(-.28,-.48,.86)
        else:
            u=(-.46,.08,-.91)
            v=(.33,-.79,.44)
            hand=(.33,-.74,.48)
        aim('upperarm'+side,u)
        aim('lowerarm'+side,v)
        aim('hand'+side,hand)
    return b.blend(source,p,w,{n for n in p if n.startswith(('spine','neck','head','clavicle','upperarm','lowerarm','hand'))})
if __name__=='__main__':back_b.save(defense,'Back_C.blend')
