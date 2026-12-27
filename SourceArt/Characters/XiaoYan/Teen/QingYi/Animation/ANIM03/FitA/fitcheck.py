import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit import *
import csv
def pairscan():
    dep=bpy.context.evaluated_depsgraph_get()
    trees={}
    def tree(k):
        if k not in trees:trees[k]=BVHTree.FromObject(obs[k],dep)
        return trees[k]
    pairs={}
    def pair(a,b):
        n=len(tree(a).overlap(tree(b)))
        if n:pairs[a+'/'+b]=n
    for a,b in [('Head_H35','Collar'),('Head_H35','Tunic'),('Head_H35','Ring'),('Ring','Neck'),('Ring','Tunic'),('Boot_R','Boot_L'),('Tail_L','FrontFlap'),('Tail_L','BackFlap')]:pair(a,b)
    for suffix in ('_L','_R'):
        for a,b in [('Tail_L','Trouser'),('FrontFlap','Trouser'),('BackFlap','Trouser'),('Collar','Sleeve'),('Tunic','Sleeve'),('Tunic','Cuff'),('Collar','Cuff'),('Head_H35','Cuff')]:pair(a,b+suffix)
        side=['Digit_'+f+suffix for f in ('Index','Middle','Ring','Pinky','Thumb')]
        for x in ('Head_H35','Collar','Tunic'):
            count=sum(len(tree(x).overlap(tree(key))) for key in side+['Palm'+suffix])
            if count:pairs[x+'/hand'+suffix]=count
        pairs['finger'+suffix]=sum(len(tree(a).overlap(tree(b))) for j,a in enumerate(side) for b in side[:j])
    return pairs
def extra(k):
    if k in dodges:return [2*D/17,3*D/17,.05416667,.13,14*D/17,15*D/17,.257,.28]
    if k in runs:return [.05,.20,.3,.5,.6,.8,.9,1.1,1.2]
    if k in single:return [meta[k]['contact_s'],meta[k]['recover_s']]
    if k=='Jump' or k in air:return [.03333,.275,.55,.602]+([.28+meta[k]['contact_s']] if k in air else [])
    if k in ('Combo','Close66'):return [.22,.48,.68,.95,1.27]
    if k=='PullBurst':return [.18,.383125,.663125]
    if k in ('BlockPull','ReleasePull','DodgePull'):return [.133,.166,.28,.4,.46,.58]
    return []
def anchors(k):
    if k in runs:
        lead=1 if k in ('Run','RunLeft') else 0
        return [(lead,0,1/60),(1-lead,0,.05),(1,.2,.3),(0,.5,.6),(1,.8,.9),(0,1.1,1.20),(1,1.20,1.30)]
    if k in dodges:
        lead=int(k in ('Dodge','DodgeLeft'))
        return [(lead,0,2*D/17),(1-lead,0,3*D/17),(lead,14*D/17,D),(1-lead,15*D/17,D)]
    return []
if __name__=='__main__':
    apply({n:(Quaternion(),Vec()) for n in P.keys()},[0,0])
    report={'mesh':sha(file),'rest':pairscan(),'tests':{}}
    for k,d in clips.items():
        summary={}
        for t in sorted({round(x,7) for x in extra(k)+[j/10 for j in range(math.ceil(d*10))]+[d]}):
            play(k,t)
            row=pairscan()
            for name,count in row.items():
                if count>summary.get(name,[0])[0]:summary[name]=[count,t]
        report['tests'][k]=summary
        print(k,summary.get('Head_H35/Collar'),summary.get('Tail_L/Trouser_L'),flush=True)
        (tmp/'pair.json').write_text(json.dumps(report,indent=2))
    (here/'pairs.json').write_text(json.dumps(report,indent=2)+'\n')
    stats={}
    with (here/'feet.csv').open('w',newline='') as out:
        write=csv.writer(out,lineterminator='\n').writerow
        write(['clip','seconds','boot_R_Z_cm','boot_L_Z_cm','support','ankle_delta_cm','sole_vertex_delta_cm'])
        for k,d in clips.items():
            hz=240 if k in dodges else 120 if k in runs or k=='Jump' or 'Pull' in k else 30
            windows=anchors(k)
            refs={}
            rows=[]
            for t in sorted({round(x,8) for x in extra(k)+[j/hz for j in range(math.ceil(d*hz))]+[d]}):
                m=play(k,t)
                boots=[xyz('Boot_'+x)*100+np.array(m)*100 for x in 'RL']
                z=[x[:,2].min() for x in boots]
                ankle=sole=0
                feet=''
                for idx,a,b in windows:
                    if not a-1e-7<=t<=b+1e-7:continue
                    foot='RL'[idx]
                    feet+=foot
                    pt=(P['foot_'+foot.lower()].head+m).xy*100
                    boot=boots[idx]
                    p0,v0,sel=refs.setdefault((idx,a),(pt,boot,boot[:,2]<z[idx]+.4))
                    ankle=max(ankle,(pt-p0).length)
                    sole=max(sole,float(np.linalg.norm((boot[sel,:2]-v0[sel,:2]).mean(axis=0))))
                rows.append((min(z),t,ankle,sole))
                write([k,t,*[round(f,5) for f in z],feet,round(ankle,5),round(sole,5)])
            stats[k]=[round(float(v),5) for v in [*min(rows)[:2],max(r[2] for r in rows),max(r[3] for r in rows)]]
            print(k,stats[k],flush=True)
    (here/'feet.json').write_text(json.dumps(stats,indent=2)+'\n')
