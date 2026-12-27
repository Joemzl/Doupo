"""Read back C2 vs C using selected ground clips. Time in seconds. Distances cm."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import c_check as c
from c_check import *
src2=here/'Back_C2.blend'
ground=here/'Ground_JumpB.blend'
for path in (ground,src2):
    with bpy.data.libraries.load(str(path)) as (src,dst):
        names=list(src.actions)
        dst.actions=names.copy()
    assert len(names)==(20 if path==ground else 2)
    for name,a in zip(names,dst.actions):
        k={'DodgeBack':'B','DodgeBackSettle':'Settle'}.get(name[5:],name[5:])
        if path==src2:A['Prev'+k],baked['Prev'+k]=A[k],baked[k]
        A[k]=a
        d=a['duration_s']
        steps=round(d*60)
        baked[k]=[sample(a,i*d/steps) for i in range(steps+1)]
        if path==src2:
            for i,(old,new) in enumerate(zip(baked['Prev'+k],baked[k])):
                for n,(q,v) in old.items():
                    if n in ('upperarm_r','lowerarm_r','hand_r') and (k=='Settle' or i*d/steps>.18):continue
                    assert v==new[n][1] and abs(1-abs(q.dot(new[n][0])))<1.e-6,(k,i,n)
ad.action=None
def motion(tag,t,event):
    if event=='release' or t<D:return shot(tag,t)
    u=t-D
    if not tag:return pull(u)
    # Same leg IK as pull() for previous C.
    p=pull(u)
    p.update({k:v for k,v in blend(get(tag+'Settle',u),get('Pull',u),ease(u/.105)).items() if k in upper})
    return p
def frame(tag,t,event):
    p=motion(tag,t,event)
    guard_pose(p,t,'')
    if t>=D and event=='pull':
        for k,w in zip(('Fist_L','Fist_R'),hands('Pull',t-D)):
            mesh.data.shape_keys.key_blocks[k].value=w
        bpy.context.view_layer.update()
    return p
def extra():
    # Test on-time attack after an airborne block and two interrupts during settle.
    report={}
    for name,at,lag in [('blocked',.133,0),('interrupt40',None,.04),('interrupt120',None,.12)]:
        if at:brake=stop(at)
        start=D+lag
        def source(t):return brake(t-at) if at else shot('',t)
        apply(source(start),start)
        anchors={s:(P['foot'+s].head.copy(),world('foot'+s)) for s in ('_r','_l')}
        def cut(t):
            if t<=start:return source(t)
            u=t-start
            target=get('Pull',u)
            p=blend(source(t),target,ease(u/.105))
            raw=p.copy()
            apply(p,t)
            for i,suffix in enumerate(('_r','_l')):
                a=1-2*i
                foot,rotation=anchors[suffix]
                w=ease(u/.045)
                dest=foot.lerp(Vec((-.169*a,.002+.128*a,.088)),w)
                ik(p,suffix,dest,rotation.slerp(Quaternion((0,0,1),math.radians(-9*a)),w))
            return blend(raw,p,ease(u/.03))
        prev=None
        maximum=0
        near=0
        low=100
        hits=[]
        for j in range(-round((start-(at or D))*240),73):
            u=j/240
            t=start+u
            p=cut(t)
            vs=apply(p,t)
            if u>=0:
                for k,w in zip(('Fist_L','Fist_R'),hands('Pull',u)):
                    mesh.data.shape_keys.key_blocks[k].value=w
                bpy.context.view_layer.update()
                vs=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
            if not j%2:
                trees={k:f(vs) for k,f in sections.items()}
                for pair in tests:
                    a,b=pair.split('/')
                    if trees[a].overlap(trees[b]):hits.append([round(t,4),pair])
            feet=[(P['foot'+s].head.copy(),100*min(vs[i].co.z for i in sole)) for s,sole in zip(('_r','_l'),soles)]
            low=min(low,*[z for x,z in feet])
            if prev:
                for (x,z),(y,h) in zip(feet,prev):
                    maximum=max(maximum,100*(x-y).length)
                    if max(z,h)<1:near=max(near,100*(x-y).xy.length)
            prev=feet
        apply(source(start),start)
        ends={n:P[n].head.copy() for n in P.keys()}
        apply(cut(start+.000001),start)
        seam=max((v-P[n].head).length*100 for n,v in ends.items())
        report[name]=dict(start=start,minZ=low,ankleStep240=maximum,under1cmStep240=near,firstMicrosecondCm=seam,hits=hits)
    scuff=[]
    for t in (3*D/17,.05,.0541666667,.0583333333,.0625):
        vs=apply(get('B',t),t)
        scuff.append([t,min(vs[i].co.z for i in soles[1])*100,(P['foot_l'].head.y+distance(t))*100])
    report['left_time_soleZ_ankleWorldY']=scuff
    print(report,flush=True)
    return report

def manifest():
    take={}
    for path,keys in [(srcfile,['Dodge','DodgeLeft','DodgeRight','AirPunch1','AirPunch2','AirPunch3','AirPull','AirBurst']),
                      (ground,sorted(json.loads((here/'ground.json').read_text())['clips'])),(src2,['B','Settle'])]:
        if path==srcfile:
            names={a.name for a in bpy.data.actions}
            assert sha(path)==json.loads((here/'checks.json').read_text())['blend']
        else:
            with bpy.data.libraries.load(str(path)) as (src,dst):
                names=set(src.actions)
                dst.objects=['Armature']
            ref=dst.objects[0].data.bones
            assert len(ref)==22
            for bone in rig.data.bones:
                other=ref[bone.name]
                assert (other.parent and other.parent.name)==(bone.parent and bone.parent.name)
                assert other.matrix_local==bone.matrix_local and other.tail_local==bone.tail_local
        for k in keys:
            a=A[k]
            name='A_QY_'+{'B':'DodgeBack','Settle':'DodgeBackSettle'}.get(k,k)
            assert name not in take and name in names and a.name.split('.')[0]==name,(k,a.name)
            d=a['duration_s']
            assert abs(a.frame_range[1]-1-60*d)<.0001 and a.frame_range[0]==1
            take[name]=dict(file=path.name,duration_s=d,samples=len(baked[k]),last_frame=round(1+60*d,6),
                            contact_s=a['contact_s'],recover_s=a['recover_s'],mask='spine_01+' if k.startswith('Air') else 'full')
    assert len(take)==30
    result=dict(rig=s['ANIM03_rig'],bones=len(P),fps=60,frame_zero=1,sha256={x.name:sha(x) for x in (srcfile,ground,src2)},
        back_ms=dict(push_end=3000*D/17,guard=[90,180],rear_plant=14000*D/17,front_plant=15000*D/17,
                     movement_end=280,pull_if_requested=280,settle_if_idle=[280,480],blend_into_idle=[380,480],
                     pull_blend_duration=105,pull_start_effect_if_immediate=460),
        clips=take)
    (here/'take.json').write_text(json.dumps(result,indent=2)+'\n')

def inspect():
    manifest()
    out={}
    with (here/'wrist.csv').open('w',newline='') as file:
        write=csv.writer(file,lineterminator='\n').writerow
        write(['take','event','f','ms','r_xyz_cm_X','Y','Z','Rstep_cm','RworldStep_cm','R_elbowStep_cm','R_forearm_deg','Lstep_cm'])
        for tag in ['Prev','']:
            for event in ['release','pull']:
                key=('C' if tag else 'C2')+'_'+event
                prev=None
                rows=[]
                for i in range(10,32):
                    t=i/60
                    frame(tag,t,event)
                    v=P['hand_r'].head.copy()*100
                    x=v+Vec((0,distance(t)*100,0))
                    a=P['lowerarm_r'].head.copy()*100
                    q=world('lowerarm_r')
                    l=P['hand_l'].head.copy()*100
                    if prev:
                        r,w,e,h,b=prev
                        data=[(v-r).length,(x-w).length,(a-e).length,math.degrees(2*math.acos(min(1,abs(q.normalized().dot(h.normalized()))))),(l-b).length]
                        write([tag and 'C' or 'C2',event,i+18]+[round(y,4) for y in [1000*t,*v,*data]])
                        rows.append(data)
                    prev=(v,x,a,q,l)
                out[key]=dict(f35=rows[6],peak=[max(col) for col in zip(*rows)])
    for name,pose in [('settle',get('Settle',0)),('attack',pull(0))]:
        base=get('B',D)
        apply(base,D)
        v={n:P[n].head.copy() for n in P.keys()}
        apply(pose,D)
        out[name]=dict(maxHeadDeltaCm=max((v[n]-P[n].head).length*100 for n in v),wristCm=(v['hand_r']-P['hand_r'].head).length*100)
    print(out,flush=True)
    c.srcC=src2
    c.worldcheck('C2.json')
    f=here/'C2.json'
    stats=json.loads(f.read_text())
    stats={('C2'+k[1:] if k.startswith('C') else k):v for k,v in stats.items()}
    stats.update(combined=extra(),prior=sha(srcC),ground=sha(ground),wrist=out)
    f.write_text(json.dumps(stats,indent=2)+'\n')
if __name__=='__main__':inspect()
