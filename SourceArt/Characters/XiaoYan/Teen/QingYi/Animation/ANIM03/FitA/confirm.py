import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from post03 import *
# Whole FitA geometry, independent of the forward band estimator.
def overlaps(d):
    hits={}
    for key,obj in obs.items():
        v=xyz(key)
        v[:,1]+=d*.01
        if v[:,1].min()>.2601 or v[:,1].max()<-.2601:continue
        if v[:,0].min()>.2601 or v[:,0].max()<-.2601:continue
        if v[:,2].min()>1.6001:continue
        tri=np.empty((len(obj.data.polygons),3),dtype=np.int32)
        obj.data.polygons.foreach_get('vertices',tri.ravel())
        b=BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True)
        n=len(b.overlap(ue3[0]))
        if n:hits[key]=n
    return hits
if __name__=='__main__':
    rows=[]
    for i in (1,2,3):
        k='Punch'+str(i)
        for d in (66,82,95,108,112):
            for label,u in [('base',None),('close',d),('offset1',d+1)]:
                if u and u>112:continue
                for j in (range(-3,4) if u else (0,)):
                    pts,side=shape(k,j/60,u)
                    rows.append([k,d,label,j,overlaps(d)])
    for label in ('base','close','offset1'):
        subset=[r for r in rows if r[2]==label]
        print(label,len(subset),len([r for r in subset if r[-1]]),[r for r in subset if r[-1]][:2],flush=True)
    (here/'overlap.json').write_text(json.dumps(rows,indent=2)+'\n')
