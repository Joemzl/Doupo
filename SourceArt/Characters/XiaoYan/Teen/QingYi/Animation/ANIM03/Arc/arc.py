"""C3 R2. A fixed inside line, distance-dependent, no access to target yaw or side."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'FitA'))
import fit
# Reuse only evaluated local animation samples. Reopen the independent Hand02 copy.
import bpy
fit.tmp=Path('Saved/Anim03/Arc').resolve()
fit.file=fit.tmp/'QY_01_FitA_Hand02.blend'
assert fit.sha(fit.file)=='02fefe363f6b79bb52d444fa2b56146aa2fb1dd459020d2eac8cc304873408bd'
bpy.ops.wm.open_mainfile(filepath=str(fit.file),load_ui=False,use_scripts=False)
fit.s=bpy.context.scene
fit.rig=bpy.data.objects['Armature']
fit.P=fit.rig.pose.bones
fit.obs={o.name.removeprefix('QY_'):o for o in fit.s.objects if o.type=='MESH'}
assert len(fit.obs)==60 and len(fit.P)==22 and all(o.matrix_world.is_identity for o in fit.obs.values())
assert sum(len(o.data.vertices) for o in fit.obs.values())==155012
from post03 import *
import contact
def worldq(n,p):
    b=P[n]
    basis=b.bone.matrix_local.to_quaternion()
    return (worldq(b.parent.name,p) if b.parent else Quaternion())@basis@p[n][0]@basis.inverted()
def setworld(n,p,q):
    b=P[n]
    basis=b.bone.matrix_local.to_quaternion()
    p[n]=(basis.inverted()@worldq(b.parent.name,p).inverted()@q@basis,p[n][1])
def hit(i):return [.22,.20,.32][i-1]
def arc(i,d,t,shift=None,yaw=None,arm=None,drive=None):
    k='Punch'+str(i)
    side='_r' if i==2 else '_l'
    sign=1 if i==2 else -1
    h=hit(i)
    lead=[.119,.105,.157][i-1]
    w=ease((t-h+lead)/lead)*ease((h+.155-t)/.155)
    d=max(66,min(108,d))
    if shift==None:shift=3.6-.4*clamp((d-66)/26)
    if arm==None:arm=8*clamp((94-d)/28)
    stock=get(k,t)
    p,fist=close(i,min(112,d+shift),t)
    if drive==None:drive=ease((d-106)/2)*.38
    u=ease((t-h+lead)/lead)*(1-ease((t-h)/.060))
    p=blend(p,stock,drive*u,upper)
    if yaw==None:yaw=min(7.,3.2+.10*(108-d))
    head=worldq('neck',p)
    setworld('spine_01',p,Quaternion((0,0,1),math.radians(sign*yaw*w))@worldq('spine_01',p))
    setworld('neck',p,head)
    n='upperarm'+side
    setworld(n,p,Quaternion((0,0,1),math.radians(sign*arm*w))@worldq(n,p))
    return p,fist
def sample_hand(i,d,t,**kw):
    apply(*arc(i,d,t,**kw))
    return hand('R' if i==2 else 'L')
def bench():
    for i in (1,2,3):
        for d in (66,82,95,100,102,104,106,108):
            pts=sample_hand(i,d,hit(i))
            q=band(pts)
            print(i,d,[round(x,2) for x in q[:2]],*[gap(pts,d*math.cos(math.radians(a)),ue3,-d*.01*math.sin(math.radians(a))) for a in (-5,-3,0,3,5)],flush=True)
if __name__=='__main__':
    if '--measure' in sys.argv:
        contact.here=out
        contact.ue2=ue3
        # Pass UE03 explicitly. Python default arguments bind before runtime reassignment.
        contact.gap.__defaults__=(ue3,0)
        contact.scan()
        result=json.loads((out/'contact.json').read_text())
        result['UE03']=result.pop('UE02')
        (out/'contact.json').write_text(json.dumps(result,indent=2)+'\n')
    bench()
