"""Read back ShortStudy. Neighbour blend applied to spine subtree over unchanged Punch."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shortcheck import *
source=here/'ShortStudy.blend'
with bpy.data.libraries.load(str(source)) as (src,dst):
    keys=list(src.actions)
    dst.actions=keys.copy()
assert len(keys)==15
for key,a in zip(keys,dst.actions):
    k=key[5:]
    A[k]=a
    h=a['contact_s']
    d=a['duration_s']
    n=round(d*60)
    baked[k]=[sample(a,d*j/n) for j in range(n+1)]
ad.action=None
def mix(i,d,t):
    j=next(j for j in range(4) if d<=nodes[j+1])
    a,b=nodes[j:j+2]
    base=get('Punch'+str(i),t)
    use=blend(get(name(i,a),t),get(name(i,b),t),(d-a)/(b-a),upper)
    return blend(base,use,1,upper)
def show(i,d,t):
    k='Punch'+str(i)
    return pose(mix(i,d,t),hands(k,t))
def scan():
    meta=dict(source=sha(source),target=sha(env),mesh=sha(model),ground=sha(ground),cases=[])
    size=len(mesh.data.vertices)
    coords=np.empty((size,3),dtype=np.float32)
    tris=np.array([list(f.vertices) for f in mesh.data.loop_triangles],dtype=np.int32)
    report=[]
    for i in (1,2,3):
        k='Punch'+str(i)
        h=A[k]['contact_s']
        idx=fingers(i)
        for d in nodes:
            times=sorted({round(j/120,8) for j in range(math.ceil(120*A[k]['duration_s']))}|{round(h+j/60,8) for j in range(-3,4)}|{A[k]['duration_s']})
            play(k,h)
            ref=pose(get(k,h),hands(k,h))
            orig=gap([ref[x].co for x in idx],d)[0]
            row=dict(i=i,d=d,original=orig,peakElbow=0,peakWrist=0,body=[],groups=[],trace=[],minGap=999)
            for j,t in enumerate(times):
                vs=show(i,d,t)
                a,b,c=[P[obj+side(i)].head for obj in ('upperarm','lowerarm','hand')]
                if math.degrees((b-a).angle(c-b))>row['peakElbow']:row['peakTime']=t
                row['peakElbow']=max(row['peakElbow'],math.degrees((b-a).angle(c-b)))
                row['peakWrist']=max(row['peakWrist'],math.degrees((c-b).angle(P['hand'+side(i)].tail-c)))
                vs.foreach_get('co',coords.ravel())
                coords[:,1]+=d*.01
                # Only candidate triangles with a vertex in the front slab, exact BVH overlap.
                if coords[:,1].min()<.261:
                    sel=tris[(coords[tris,1].min(axis=1)<.261)]
                    sel=sel[(coords[sel,0].min(axis=1)<.261)&(coords[sel,0].max(axis=1)>-.261)]
                    if len(sel):
                        unique,inv=np.unique(sel,return_inverse=True)
                        tree=BVHTree.FromPolygons(coords[unique].tolist(),inv.reshape(-1,3).tolist(),all_triangles=True)
                        hits=tree.overlap(post)
                        if hits:
                            bad=set(sel[a,0] for a,b in hits)
                            row['body'].append([round(t,4),[obj for obj,(_,lo,hi) in parts.items() if any(lo<=x<hi for x in bad)]])
                if abs(t-h)<.1:
                    g,x,z=gap([vs[l].co for l in idx],d)
                    row['minGap']=min(row['minGap'],g)
                    if abs(t-h)<1e-6:
                        row.update(gap=g,x=x,z=z,stats=stats(i),height=[100*f(vs[l].co.z for l in idx) for f in (min,max)])
                    if abs((t-h)*60-round((t-h)*60))<1e-6 and abs(t-h)<.051:row['trace'].append([round(t,6),round(g,4)])
                if j%2==0 or t==h:
                    trees={n:f(vs) for n,f in sections.items()}
                    for pair in tests+['hand/coat','hand/pants','cuff/head','hand/hem','hand/neck']:
                        a,b=pair.split('/')
                        if trees[a].overlap(trees[b]):row['groups'].append([round(t,4),pair])
            meta['cases'].append(row)
            print(i,d,'gap',round(row['gap'],2),'min',round(row['minGap'],2),'body',len(row['body']),row['body'][:1],'groups',len(row['groups']),row['groups'][:1],flush=True)
    for i in (1,2,3):
        h=A['Punch'+str(i)]['contact_s']
        idx=fingers(i)
        for d in range(66,113):
            gs=[]
            for dt in (-.0083333,0,.0083333):
                vs=show(i,d,h+dt)
                gs.append(round(gap([vs[l].co for l in idx],d)[0],4))
            report.append([i,d,*gs])
    meta['sweep']=report
    (here/'short.json').write_text(json.dumps(meta,indent=2)+'\n')
    for i in (1,2,3):
        spans=[line[3] for line in report if line[0]==i]
        print('sweep',i,min(spans),max(spans))
if __name__=='__main__':scan()
