"""Read back all ground clips, TA time sampling, contacts and projected movement."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proof import *
ground=here/'Ground_JumpB.blend'
archive=get
prev=baked['Jump']
with bpy.data.libraries.load(str(ground)) as (src,dst):
    names=list(src.actions)
    dst.actions=names.copy()
clips=dict(zip([n[5:] for n in names],dst.actions))
assert len(clips)==20
for k,a in clips.items():
    A[k]=a
    d=a['duration_s']
    steps=round(d*60)
    baked[k]=[sample(a,i*d/steps) for i in range(steps+1)]
ad.action=None
def diff(x,y):
    angular=max(math.degrees(min(q[0].rotation_difference(y[n][0]).angle,2*math.pi-q[0].rotation_difference(y[n][0]).angle)) for n,q in x.items())
    shift=max((v[1]-y[n][1]).length*100 for n,v in x.items())
    return [round(angular,4),round(shift,5)]
def pose(p,w):
    for n,(r,v) in p.items():
        P[n].rotation_quaternion=r
        P[n].location=v
    for key,u in zip(('Fist_L','Fist_R'),w):mesh.data.shape_keys.key_blocks[key].value=u
    bpy.context.view_layer.update()
    return mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
dirs={'Run':Vec((0,-1,0)),'RunRight':Vec((-1,0,0)),'RunLeft':Vec((1,0,0)),'RunBack':Vec((0,1,0))}
def sprint(name,t):
    if t<.2:p=get(name+'Start',t)
    elif t<1.1:p=get(name,(t+.1)%.6)
    else:p=get(name+'Stop',t-1.1)
    return pose(p,[.58*min(ease(t/.08),ease((1.3-t)/.12))]*2),dirs[name]*min(1.1,t)*6
def chain(a,b,t,cut):
    if t<cut:return play(a,t)
    u=t-cut
    k=ease(u/.085)
    p=blend(get(a,cut),get(b,u),k)
    wa,wb=hands(a,cut),hands(b,u)
    return pose(p,[x+(y-x)*k for x,y in zip(wa,wb)]),Vec()
def report():
    checks={'source':sha(ground),'clips':{},'seams':{},'tests':{}}
    for k,a in sorted(clips.items()):
        checks['clips'][k]=dict(duration=a['duration_s'],hit=a['contact_s'],recovery=a['recover_s'],samples=len(baked[k]))
    for n in ['Idle',*dirs]:
        checks['seams'][n]=diff(baked[n][0],baked[n][-1])
    for n in dirs:
        checks['seams'][n+'Start']=diff(baked[n+'Start'][-1],baked[n][18])
        checks['seams'][n+'Stop']=diff(baked[n][0],baked[n+'Stop'][0])
        checks['seams'][n+'FromIdle']=diff(baked['Idle'][0],baked[n+'Start'][0])
        checks['seams'][n+'ToIdle']=diff(baked['Idle'][0],baked[n+'Stop'][-1])
    checks['seams']['JumpLand']=diff(baked['Jump'][-1],baked['Land'][0])
    print('seams',checks['seams'],flush=True)
    with (here/'gait.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['name','seconds','R_z','L_z','pelvisZ','rightKnee_deg','leftKnee_deg','support','horizontalErrorCm'])
        cases={n:1.3 for n in dirs}
        cases.update({'Jump':.75,'Idle':3.6,'Punch1':.62,'Punch2':.62,'Punch3':.88,'Pull':.733125,'Burst':.9,'OneTwo':.61,'TwoThree':.64,'Link':.83})
        for k,d in cases.items():
            hits={}
            anchors={}
            errors=[]
            low=[]
            for t in sorted(set([j/120 for j in range(math.ceil(d*120))]+[d])):
                window=[]
                if k in dirs:
                    vs,m=sprint(k,t)
                    lead=1 if k in ('Run','RunLeft') else 0
                    for idx,a,b in [(lead,0,1/60),(1-lead,0,.05),(1,.2,.3),(0,.5,.6),(1,.8,.9),(0,1.1,1.20),(1,1.20,1.30)]:
                        if a<=t<=b:window.append((idx,a))
                elif k=='OneTwo':vs,m=chain('Punch1','Punch2',t,.34)
                elif k=='TwoThree':vs,m=chain('Punch2','Punch3',t,.32)
                elif k=='Link':vs,m=chain('Pull','Burst',t,.383125)
                else:vs,m=play(k,t)
                z=[min(vs[j].co.z for j in subset)*100+m.z*100 for subset in soles]
                low.extend(z)
                e=0
                for idx,a in window:
                    point=(P[['foot_r','foot_l'][idx]].head+m).xy
                    e=max(e,(point-anchors.setdefault((idx,a),point)).length*100)
                errors.append(e)
                if k in dirs or k=='Jump':
                    angles=[math.degrees(P['thigh'+s].vector.angle(P['calf'+s].vector)) for s in ('_r','_l')]
                    write([k,*[round(x,5) for x in (t,*z,(P['pelvis'].head.z+m.z)*100,*angles)],''.join('RL'[i] for i,a in window),round(e,5)])
                if abs(t*60-round(t*60))<1e-5 or t==d:
                    trees={n:fn(vs) for n,fn in sections.items()}
                    for pair in tests:
                        a,b=pair.split('/')
                        if trees[a].overlap(trees[b]):hits.setdefault(pair,[]).append(round(t,5))
            checks['tests'][k]=dict(minZ=min(low),maxSupport=max(errors) if k in dirs else None,hits=hits)
            print(k,round(min(low),3),round(max(errors),3),{n:len(v) for n,v in hits.items()},flush=True)
    checks['contacts']=[face(k,0) for k in ('Punch1','Punch2','Punch3','Pull','Burst')]
    (here/'ground.json').write_text(json.dumps(checks,indent=2)+'\n')
if __name__=='__main__':report()
