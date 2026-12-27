"""15 independent QY_01 full pose trials. Client blends only spine_01 and children."""
from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shortcore import chamber,recoil,solve,nodes,name
import build as b
from build import bpy,ad,P,here,author,sample,blend,ease
depth=json.loads((here/'shortkeys.json').read_text())
source=here/'Ground_JumpB.blend'
assert b.sha(source)=='1173b2297ab824fec39b3eb70d17e35d1f8b6bd924d400230882bdac31a31258'
for a in b.old.values():bpy.data.actions.remove(a)
with bpy.data.libraries.load(str(source)) as (src,dst):dst.actions=['A_QY_Punch'+str(i) for i in (1,2,3)]
upper={n for n in P.keys() if n.startswith(('spine','neck','head','clavicle','upperarm','lowerarm','hand'))}
takes=[]
for i,src in enumerate(dst.actions,1):
    duration,hit,recover=[src[k] for k in ('duration_s','contact_s','recover_s')]
    count=round(duration*60)
    motion=[sample(src,duration*j/count) for j in range(count+1)]
    ad.action=None
    def base(t):
        f=max(0,min(count,t*count/duration))
        j=min(count-1,int(f))
        return blend(motion[j],motion[j+1],f-j)
    wind=hit-(.119,.105,.157)[i-1]
    out=hit+(.238,.225,.290)[i-1]
    for d in nodes:
        ref=solve(P,base(hit),i,d,depth[name(i,d)])
        def shape(t):
            p=base(t)
            if t<=wind or t>=out:return chamber(P,p,i)
            if t<=hit:
                u=(t-wind)/(hit-wind)
                w=ease(u)*.83+.17*u*u
                src=base(wind)
            else:
                u=(t-hit)/(out-hit)
                w=(1-u)**(1.35 if i!=3 else 1.17)
                src=base(out)
            result=blend(p,blend(src,ref,w,upper),1,upper)
            return chamber(P,recoil(P,result,i,d,t-hit) if t>hit else result,i)
        a=author(name(i,d),duration,shape,[wind,hit,out]+[duration*j/count for j in range(count+1)],hit,recover)
        a['distance_cm']=d
        a['wind_s']=wind
        a['out_s']=out
        takes.append(a)
    ad.action=None
    bpy.data.actions.remove(src)
b.restcheck()
assert len(bpy.data.actions)==15 and len(b.s.objects)==1
ad.action=takes[0]
ad.action_slot=takes[0].slots[0]
b.s.frame_start,b.s.frame_end=1,54
b.s.frame_set(14,subframe=.2)
b.s['ANIM03_rig']=b.sha(b.ta)
b.s['ground']=b.sha(source)
bpy.ops.wm.save_as_mainfile(filepath=str(here/'ShortStudy.blend'),compress=True)
