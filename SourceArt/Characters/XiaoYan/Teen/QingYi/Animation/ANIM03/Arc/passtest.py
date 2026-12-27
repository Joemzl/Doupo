import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from passmix import *

with (out/'passTest.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n').writerow
    w(['sign','u','a','boots','knee','sole','pants','hand'])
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
                row=[pairs('Boot_'),(P['calf_l'].head-P['calf_r'].head).length*100,min(float(xyz('Boot_'+s)[:,2].min()*100) for s in 'LR'),pairs('Trouser_'),sum(crossing().values())]
                result.append(row)
                w([sign,round(j/48,5),alpha,*[round(x,4) for x in row]])
        a=np.array(result)
        print(sign,'min',a.min(axis=0),'max',a.max(axis=0),'count',np.count_nonzero(a,axis=0),flush=True)
