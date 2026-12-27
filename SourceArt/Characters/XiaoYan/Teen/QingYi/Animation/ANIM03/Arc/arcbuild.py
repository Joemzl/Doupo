import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import arc as api
import build as b
api.P=b.P
nodes=[66,79,82,92,95,105,106,107,108]
takes=[]
clips={}
for i in (1,2,3):
    k='Punch'+str(i)
    h=hit(i)
    dur=meta[k]['duration_s']
    count=round(dur*60)
    phase=h*count/dur
    j=int(phase)
    times=[t*dur/count for t in range(count+1)]
    for d in nodes:
        label=f'Arc{i}_{d:03}'
        def source(t):return api.arc(i,d,t)[0]
        mid=blend(source(times[j]),source(times[j+1]),phase-j)
        goal=source(h)
        delta={n:goal[n][0]@mid[n][0].inverted() for n in upper}
        def pose(t):
            p=source(t)
            w=ease((t-times[j]+.036)/.036)*ease((times[j+1]+.036-t)/.036)
            if abs(t-h)<1e-6:return p
            for n,q in delta.items():p[n]=(Quaternion().slerp(q,w)@p[n][0],p[n][1])
            return p
        # Uniform keys and an exact source marker. Only adjust upper tracks.
        take=b.author(label,dur,pose,times+[h],hit=h,recovery=meta[k].get('recover_s',-1))
        takes.append(take)
        clips[take.name]=dict(file='Fixed.blend',duration_s=dur,samples=count+1,contact_s=h,ue_s=count/60,ue_hit_s=phase/60,node_cm=d,punch=i)
b.ad.action=None
b.restcheck()
b.ad.action=takes[0]
b.ad.action_slot=takes[0].slots[0]
b.s.frame_start,b.s.frame_end=1,54
b.s.frame_set(14)
b.s['ANIM03_rig']=b.sha(b.ta)
dest=out/'Fixed.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
manifest=dict(nodes_cm=nodes,rig=b.sha(b.ta),sha256={dest.name:sha(dest)},clips=clips,source='0a71278',formula_sha=sha(out/'arc.py'))
(out/'fixed.json').write_text(json.dumps(manifest,indent=2)+'\n')
