import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from swingtest import *
import runpy
panel=folder/'Hem03'
assert sha(panel/'Hem03.blend')=='5db1a46a6ede520985e50fddfbc15ee063dfec6331bf29561f40cc89e42d8765'
assert sha(panel/'index.json')=='ea801d0e0c942a82f9e56fb0419d694eabc32ca25f6a2863d213c7f1b075a29f'
assert sha(panel/'hem_b03.py')=='9e83c4bb40b566597478b6ddc603e8e914b750c0423513200de746256ed0c5b4'
lib=runpy.run_path(str(panel/'hem_b03.py'))
delta=lib['prepare'](base,panel)
pieces=['QY_'+n for n in ('FrontFlap','Facing_L','Tail_L','Lining_L')]
def solve(t,angle):
    p=read(t,angle!=0)
    if angle not in (0,18):
        k='upperarm_l'
        p[k]=(read(t,False)[k][0].slerp(p[k][0],angle/18),p[k][1])
    h=put(p,t)
    lib['apply_once'](base,matrix,delta,h)
    return h
def run(v):

    with (out/f'combined{v}.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['i120','angle','x','y','z','fold','hand','cuff','forearm','leftPants','rightPants','detail'])
        for angle in ([18,16,15,17,0] if v else [18]):
            peaks=[]
            for i in range(157):
                hip=solve(i/120,angle) if v else put(read(i/120,True),i/120)
                hit=cross()
                def tree(n):return BVHTree.FromObject(obj[n],bpy.context.evaluated_depsgraph_get())
                surf=[tree(n) for n in pieces]
                def count(name):
                    tr=tree('QY_'+name)
                    return sum(len(t.overlap(tr)) for t in (surf[:3] if 'Trouser' in name else surf))
                totals=[sum(hit.values()),*[count(n) for n in ('Cuff_L','Forearm_L','Trouser_L','Trouser_R')]]
                write([i,angle,*wrist()[-3:],hip[-1],*totals,json.dumps(hit)])
                peaks.append(totals)
            print(v,angle,np.count_nonzero(peaks,axis=0),np.max(peaks,axis=0),flush=True)
if __name__=='__main__':run(3)
