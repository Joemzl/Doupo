import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from chain import *
from fitcheck import pairscan
readfixed('Yield.blend',[f'A_QY_Yield{i}_066' for i in range(1,4)])
def alt(i,t):return get(f'Yield{i}_066',t),hands(f'Punch{i}',t)
def combo(t,mode):
    i=1 if t<.48 else 2 if t<.95 else 3
    u=t-(0,.48,.95)[i-1]
    q=alt if mode else lambda j,s:query(j,66,s)
    p=q(i,u)
    if i>1 and u<.085:p=lerp(q(i-1,.48 if i==2 else .47),p,ease(u/.085))
    apply(*p)
    return i,u
envtable=Path('../ENV-03/Handoff/ENV03/C3/SM_TrainingTarget.json')
assert sha(envtable)=='3ff46ad0c082faab575310b06065824a33a0fde848523c3e816a3f9806f56f93'
target=json.loads(envtable.read_bytes())
structural=[f for k,v in target['parts'].items() if v['structural'] for f in target['triangles'][v['first_triangle']:v['first_triangle']+v['triangle_count']]]
assert len(structural)==4792
tree=BVHTree.FromPolygons((np.array(target['vertices_cm'])*[-.01,.01,.01]).tolist(),structural,all_triangles=True)
def test():
    import strike
    strike.ue3=(tree,)
    log=[]
    masks={}
    for ver in [0,1]:
        for i in [1,2,3]:
            sign='R' if i==2 else 'L'
            h=hit(i)
            peak=[]
            for j in range(-12,17):
                t=h+j/120
                p,w=alt(i,t) if ver else query(i,66,t)
                apply(p,w)
                pts=hand(sign)
                parts=surface(i,pts*100,66,0)[1]
                g=gap(pts,66,(tree,))
                facing=band(pts)
                if parts:peak.append([j/120,g,facing[2]])
                log.append([ver,i,round(1000*j/120,4),g,*facing[:4],parts])
                if j==0:
                    print(ver,i,g,facing[:4],parts)
                    if ver:masks[f'Arc{i}_066']=[pack(p,n) for n in P.keys() if n=='pelvis' or n in upper]
            print('window',min(peak)[0],max(peak)[0],min(x[1] for x in peak),round(max(x[2] for x in peak)-min(x[2] for x in peak),3))
    (out/'yield.json').write_text(json.dumps(dict(source=sha(out/'Yield.blend'),replace=masks))+'\n')
    with (out/'yield.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['alt','i','relative_ms','gap','reach','side','low','high','touch'])
        w.writerows(log)
    with (out/'guard.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['alt','frame','left','right','Lelbow','Relbow','skin'])
        for ver in [0,1]:
            for j in range(111):
                combo(j/60,ver)
                bends=[math.degrees(P['upperarm_'+s].vector.angle(P['lowerarm_'+s].vector)) for s in 'lr']
                skin=pairscan() if j in [3,13,29,30,41,61,62,76,98,99,100] else {}
                w.writerow([ver,j,*[band(hand(s))[0] for s in 'LR'],*[round(x,3) for x in bends],json.dumps(skin)])
if __name__=='__main__':test()
