import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sidecheck import *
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

def widen(p,alpha):
    apply(p,[.58,.58])
    p=p.copy()
    l,r=[P['foot_'+s].head.copy() for s in 'lr']
    dx=max(0,.168-l.x+r.x)*ease((.39-abs(l.y-r.y))/.145)*ease(alpha/.125)*ease((1-alpha)/.125)
    left=ease(.5+(l.z-r.z)/.045)
    shifts=[]
    for side,w in [('_l',left),('_r',left-1)]:
        thigh,calf,foot=[k+side for k in ('thigh','calf','foot')]
        a,b,c=[P[n].head.copy() for n in (thigh,calf,foot)]
        q=worldq(foot,p)
        end=c+Vec((dx*w,0,0))
        u,v=b-a,c-b
        d=end-a
        if d.length>=u.length+v.length:
            d.x=math.copysign(math.sqrt(max(0,(u.length+v.length)**2-d.y*d.y-d.z*d.z)),d.x)
        shifts.append(abs((a+d-c).x)*100)
        if shifts[-1]<.0001:continue
        pole=(u-u.project(d)).normalized()
        k=(u.length_squared-v.length_squared+d.length_squared)/(2*d.length)
        knee=d.normalized()*k+pole*math.sqrt(max(0,u.length_squared-k*k))
        tq=u.rotation_difference(knee)@worldq(thigh,p)
        cq=v.rotation_difference(d-knee)@worldq(calf,p)
        for n,world in [(thigh,tq),(calf,cq),(foot,q)]:setworld(n,p,world)
    return p,shifts
with (out/'sideGuard.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n').writerow
    w(['sign','u','a','prior','dxL','dxR','after','knee','sole','pants','hand'])
    for sign in [-1,1]:
        result=[]
        for j in range(48):
            for alpha in (.0625,.125,.1875,.25,.3125,.375,.4375,.5,.625,.75,.875):
                p=solve(sample('RunHem04',sign,j/48,alpha))
                dressed(p)
                dep=bpy.context.evaluated_depsgraph_get()
                def pairs(k):
                    a,b=[BVHTree.FromObject(obs[k+s],dep) for s in 'LR']
                    return len(a.overlap(b))
                n=pairs('Boot_')
                p,d=widen(p,alpha)
                if max(d)>.0001:dressed(p)
                row=[n,*d,pairs('Boot_'),(P['calf_l'].head-P['calf_r'].head).length*100,min(float(xyz('Boot_'+s)[:,2].min()*100) for s in 'LR'),pairs('Trouser_'),sum(crossing().values())]
                result.append(row)
                w([sign,round(j/48,5),alpha,*[round(x,4) for x in row]])
        a=np.array(result)
        print(sign,'min',a.min(axis=0),'max',a.max(axis=0),'count',np.count_nonzero(a,axis=0),flush=True)
