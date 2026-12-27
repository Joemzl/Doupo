import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
from strike import *
spec2=json.loads((out/'fixed.json').read_text())
nodes=spec2['nodes_cm']
def readfixed(filename,names):
    with bpy.data.libraries.load(str(out/filename)) as (a,b):
        assert set(a.actions)==set(names)
        b.actions=list(names)
    driver=rig.animation_data_create()
    for name,a in zip(names,b.actions):
        assert a.name==name
        k=name[5:]
        driver.action=a
        driver.action_slot=a.slots[0]
        dur=a['duration_s']
        meta[k]=dict(duration_s=dur)
        seq=baked[k]=[]
        count=round(60*dur)
        for j in range(count+1):
            f=1+60*dur*j/count
            s.frame_set(int(f),subframe=f%1)
            assert P['root'].matrix_basis.is_identity and rig.matrix_world.is_identity
            seq.append({b.name:(b.rotation_quaternion.normalized(),b.location.copy()) for b in P})
    driver.action=None
assert sha(out/'Fixed.blend')==spec2['sha256']['Fixed.blend']
readfixed('Fixed.blend',spec2['clips'])
def query(i,d,t,tag='Arc'):
    d=min(108,max(66,d))
    a,b=next((a,b) for a,b in zip(nodes,nodes[1:]) if d<=b)
    base='Punch'+str(i)
    p=blend(get(f'{tag}{i}_{a:03}',t),get(f'{tag}{i}_{b:03}',t),(d-a)/(b-a))
    return blend(get(base,t),p,1,upper),hands(base,t)
def vec(v):return [round(float(x)*100,7) for x in (-v[1],-v[0],v[2])]
def rotation(n,q):
    r=P[n].bone.matrix_local.to_quaternion()
    r=(r@q@r.inverted()).normalized()
    return [round(float(x),9) for x in (r.y,r.x,-r.z,r.w)]
def pack(p,n):
    q,v=p[n]
    return rotation(n,q)+vec(P[n].bone.matrix_local.to_3x3()@v)
def export():
    order=[n for n in P.keys() if n in upper or n=='pelvis']
    tracks={}
    for i in (1,2,3):
        for k in ['Punch'+str(i),'AirPunch'+str(i)]+[f'Arc{i}_{d:03}' for d in nodes]:
            p=get(k,hit(i))
            tracks[k]=[pack(p,n) for n in order]
    base={}
    for k in ['Jump','Land','Idle']:
        base[k]=dict(duration=meta[k]['duration_s'],pelvis=[pack(p,'pelvis') for p in baked[k]])
    folder=out.parent
    hashes={**spec['sha256'],short['source']:short['sha256'],'take.json':sha(folder/'take.json'),'shorttakes.json':sha(folder/'shorttakes.json'),'TA10':spec2['rig'],'Hand02':sha(fit.file),'UE03':ue3[4],'hands.py':sha(proto),'fixed.json':sha(out/'fixed.json'),**spec2['sha256'],'arc.py':sha(out/'arc.py')}
    doc=dict(space='UE cm +X forward +Y right +Z up, relative bind axis, xyzw tx ty tz',sources=hashes,nodes=nodes,order=order,parent=[P[n].parent.name for n in order],bind=[vec(P[n].bone.head_local) for n in order],hit_s=[hit(i) for i in (1,2,3)],fist=[hands('Punch'+str(i),hit(i)) for i in (1,2,3)],tracks=tracks,base=base)
    compressed=Path('../TA-10/Saved/TA10/FitA/compressed.json')
    ref=json.loads(compressed.read_bytes())['rest']
    doc['ref_wxyz']={k:ref[k] for k in order}
    hashes['compressed.json']=sha(compressed)
    hashes['Hand02_closed.json']='58184bbb6109595eb696713d49ec08ce1617a9a07a8c39dee38d5bb6b8757213'
    hashes['SM_TrainingTarget.json']='3ff46ad0c082faab575310b06065824a33a0fde848523c3e816a3f9806f56f93'
    (out/'chain.json').write_text(json.dumps(doc,separators=(',',':'))+'\n')
    # Independently evaluated contact samples, against Blender skin modifiers.
    rows=[]
    for i in (1,2,3):
        side='R' if i==2 else 'L'
        for k,params in [('ground',nodes+[75.4,87,100,106.25,107.75,110]),('air',[.055,.28,.36,.415,.51,.54])]:
            for x in params:
                if k=='ground':
                    p,w=query(i,x,hit(i))
                    raw=sample_hand(i,x,hit(i))
                else:
                    a=x+hit(i)
                    p=blend(timeline('Jump',a)[0],get(f'AirPunch{i}',hit(i)),1,upper)
                    w=hands(f'Punch{i}',hit(i))
                    raw=shape(f'AirPunch{i}',begin=x)[0]
                apply(p,w)
                pts=hand(side)
                err=float(np.linalg.norm(pts-raw,axis=1).max()*100)
                ends=[vec(P[n+'_'+side.lower()].head) for n in ('upperarm','lowerarm','hand')]
                probes=[vec(pts[j]) for j in range(0,len(pts),87)]
                rows.append(dict(k=k,i=i,x=x,joints=ends,probes=probes,rawMaxCm=round(err,6),band=band(pts)))
    (out/'readback.json').write_text(json.dumps(rows,separators=(',',':'))+'\n')
    for subset in [lambda r:r['k']=='ground' and r['x'] in nodes,lambda r:r['k']=='ground',lambda r:r['k']=='air']:
        print(max((r['rawMaxCm'],r['i'],r['x']) for r in rows if subset(r)))
if __name__=='__main__':export()
