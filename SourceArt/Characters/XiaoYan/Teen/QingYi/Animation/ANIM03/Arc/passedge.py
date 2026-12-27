import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from passmix import *
# Diagnostic leg poses only. Animation root stays at identity. Jump Z is external.
with bpy.data.libraries.load(str(out/'ReviewC3.blend')) as (_,b):
    b.actions=['A_QY_StudyJump']
ad.action=b.actions[0]
ad.action_slot=ad.action.slots[0]
meta['StudyJump']=dict(duration_s=.55)
baked['StudyJump']=[]
for f in range(34):
    s.frame_set(1+f)
    baked['StudyJump'].append({bone.name:(bone.rotation_quaternion.normalized(),bone.location.copy()) for bone in P})
ad.action=None
def pose(mode,sign,u,t):
    src=free(1,sign,u)
    if mode=='Jump':return blend(src,get('StudyJump',t),clamp(t/.09))
    if mode=='LandRun':return blend(get('StudyJump',.55),src,ease(t/.033))
    if mode=='LandRest':return blend(get('Land',.10),src,ease(t/.033))
    if mode=='Cancel':return blend(src,back,ease(t/(.28/17)))
    if mode=='Unlock':return blend(circle(sign,108,(u+1/24)%1),src,ease(t/.09))
    raise ValueError(mode)
with (out/'passEdge.csv').open('w',newline='') as f:
    wr=csv.writer(f,lineterminator='\n').writerow
    wr(['case','sign','u','ms','rawMin','finalMin','boots','pants','kneeGap','hands'])
    for mode in ['LandRun','LandRest','Jump','Cancel','Unlock']:
        rows=[]
        for sign in (-1,1):
            for j in range(24):
                u=j/24
                for k in ([1,2,3,4] if mode.startswith('Land') else [1,2] if mode=='Cancel' else [2,4,6,8,10]):
                    p=pose(mode,sign,u,k/120)
                    def low():return min(float(xyz('Boot_'+leg)[:,2].min())*100 for leg in 'LR')
                    dressed(p)
                    before=low()
                    if before<-.12 and mode!='Jump':dressed(solve(p))
                    dep=bpy.context.evaluated_depsgraph_get()
                    def pairs(group):
                        a,b=[BVHTree.FromObject(obs[group+s],dep) for s in 'LR']
                        return len(a.overlap(b))
                    r=[before,low(),pairs('Boot_'),pairs('Trouser_'),(P['calf_l'].head-P['calf_r'].head).length*100,sum(crossing().values())]
                    wr([mode,sign,round(u,5),round(k*1000/120,3),*[round(x,4) for x in r]])
                    rows.append(r)
        a=np.array(rows)
        print(mode,len(rows),a.min(axis=0),np.count_nonzero(a[:,[2,3,5]],axis=0),flush=True)
