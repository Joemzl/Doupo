import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from passcheck import *
from circlecheck import circle
# The arm readback depends on a fresh Hem04 scene. Pull only the run sequence here.
with bpy.data.libraries.load(str(out/'Hem04Twelve.blend')) as (_,b):
    b.actions=['A_QY_RunHem04']
ad=rig.animation_data_create()
ad.action=b.actions[0]
ad.action_slot=ad.action.slots[0]
meta['RunHem04']=dict(duration_s=.6)
baked['RunHem04']=[]
for f in range(37):
    s.frame_set(1+f)
    baked['RunHem04'].append({bone.name:(bone.rotation_quaternion.normalized(),bone.location.copy()) for bone in P})
ad.action=None
import ast
from arc import worldq,setworld
tree=ast.parse((out/'edge.py').read_text('utf8'))
tree.body=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name=='solve']
exec(compile(tree,'edge.py','exec'))
with bpy.data.libraries.load(str(out/'ReviewC3.blend')) as (_,b):
    b.actions=['A_QY_StudyBack']
ad.action=b.actions[0]
ad.action_slot=ad.action.slots[0]
s.frame_set(1)
back={bone.name:(bone.rotation_quaternion.normalized(),bone.location.copy()) for bone in P}
ad.action=None
def sample(mode,sg,u,a):
    src=free(1,sg,u)
    if mode=='reverse':dst=free(1,-sg,u)
    elif mode=='orbit':dst=circle(sg,108,(u+1/24)%1)
    elif mode=='rest':dst=get('Idle',0)
    elif mode=='backstep':dst=back
    else:dst=get(mode,((u-1/24)%1)*.6)
    return blend(src,dst,a)
if __name__=='__main__':
    with (out/'passMix.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['sign','mix','u','a','low','kneeGap','boots','pants','hands','afterLow','afterBoot','afterPants','afterHands'])
        for mode in ('RunHem04','RunBack','reverse','orbit','rest','backstep'):
            result=[]
            for sign in [-1,1]:
                for j in range(24):
                    u=j/24
                    for alpha in (.25,.5,.75):
                        p=sample(mode,sign,u,alpha)
                        dressed(p)
                        dep=bpy.context.evaluated_depsgraph_get()
                        def pairs(k):
                            a,b=[BVHTree.FromObject(obs[k+s],dep) for s in 'LR']
                            return len(a.overlap(b))
                        low=min(float(xyz('Boot_'+s)[:,2].min()*100) for s in 'LR')
                        gap=(P['calf_l'].head-P['calf_r'].head).length*100
                        row=[low,gap,pairs('Boot_'),pairs('Trouser_'),sum(crossing().values())]
                        if low<-.12:
                            q=solve(p)
                            dressed(q)
                            row.extend([min(float(xyz('Boot_'+s)[:,2].min()*100) for s in 'LR'),pairs('Boot_'),pairs('Trouser_'),sum(crossing().values())])
                        else:row.extend([low,*row[-3:]])
                        result.append(row)
                        w([sign,mode,round(u,5),alpha,*[round(x,4) for x in row]])
            a=np.array(result)
            print(mode,'low knee',a[:,:2].min(axis=0),'boot pant hands',np.count_nonzero(a[:,2:5],axis=0),min(a[:,5]),np.count_nonzero(a[:,6:],axis=0),flush=True)
