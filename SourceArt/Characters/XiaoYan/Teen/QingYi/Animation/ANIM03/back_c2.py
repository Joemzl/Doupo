"""C2. Keep C's front guard and support. Carry the bent rear arm through the cut."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import back_c
from back_b import b,Vec,curve,Q,save

def tuck(t):
    p=back_c.defense(t)
    if t<=.18 or t>=.48:return p
    # Recover the actual blended clavicle transform, not the unblended target.
    parent=Q()
    for n in ('root','pelvis','spine_01','spine_02','clavicle_r'):
        basis=b.P[n].bone.matrix_local.to_quaternion()
        parent=parent@basis@p[n][0]@basis.inverted()
    for n,start,guard,rest,lag in [
        ('upperarm_r',(-.46,.08,-.91),(-.36,.18,-.94),(-.31,.105,-1),0),
        ('lowerarm_r',(.33,-.79,.44),(.25,-.92,.14),(.12,-.87,-.79),.012),
        ('hand_r',(.33,-.74,.48),(.23,-.90,.16),(.12,-.87,-.79),.018)]:
        a=curve(t,(.18,0),(.264+lag,1))
        w=curve(t,(.293+lag,0),(.458+lag,1))
        direction=Vec(start).normalized().slerp(Vec(guard).normalized(),a).slerp(Vec(rest).normalized(),w)
        world=b.delta(n).rotation_difference(direction)
        basis=b.P[n].bone.matrix_local.to_quaternion()
        p[n]=(basis.inverted()@parent.inverted()@world@basis,Vec())
        parent=world
    return p

if __name__=='__main__':save(tuck,'Back_C2.blend')
