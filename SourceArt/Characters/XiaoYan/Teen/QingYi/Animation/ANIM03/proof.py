"""Read back source, resample QY_01 like TA; attach prototype v04 in memory only."""
import sys,bpy,runpy,math,json,hashlib,csv
from pathlib import Path
from mathutils import Vector as Vec,Matrix
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from motion import *
tmp=Path('Saved/Anim03').resolve()
tmp.mkdir(exist_ok=True,parents=True)
proto=(Path('../WutanPrototype')/here.parents[1].relative_to(Path.cwd())).resolve()
base=proto/'Animation/V03/XiaoYan_Teen_QingYi_ANIM02_v03.blend'
model=proto/'Model/V04/XiaoYan_Teen_QingYi_v04.blend'
srcfile=here/'QY_TA10_ANIM03.blend'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(srcfile),load_ui=False,use_scripts=False)
s=bpy.context.scene
assert s['ANIM03_reference']==sha(base) and sha(model).startswith('b117d827')
rig=s.objects['Armature']
ad=rig.animation_data
P=rig.pose.bones
assert len(P)==22 and len(bpy.data.actions)==13 and not bpy.data.libraries
with bpy.data.libraries.load(str(base)) as (src,dst):dst.actions=list(src.actions)
A={a.name[5:]:a for a in bpy.data.actions if a not in dst.actions}
A.update({('RefDodge' if a.name.startswith('A_QY_Dodge') else a.name[5:]):a for a in dst.actions})
def sample(a,t):
    ad.action=a
    ad.action_slot=a.slots[0]
    f=1+t*60
    s.frame_set(int(f),subframe=f%1)
    assert rig.matrix_world.is_identity and P['root'].matrix_basis.is_identity
    return {b.name:(b.rotation_quaternion.copy(),b.location.copy()) for b in P}
def blend(a,b,w,mask=None):
    return {n:(v[0].slerp(b[n][0],w),v[1].lerp(b[n][1],w)) if mask is None or n in mask else v for n,v in a.items()}
baked={}
for k,a in A.items():
    d=a['duration_s']
    steps=round(d*60)
    baked[k]=[sample(a,i*d/steps) for i in range(steps+1)]
ad.action=None
def get(k,t):
    frames=baked[k]
    u=(len(frames)-1)*clamp(t/A[k]['duration_s'])
    j=min(int(u),len(frames)-2)
    return blend(frames[j],frames[j+1],u-j)
assemble=runpy.run_path(str(proto/'Rig/export.py'))['assemble']
assemble.__globals__['OUT']=tmp
mesh,info=assemble(model,rig)
parts=json.loads((tmp/'parts.json').read_text())
def ids(*prefix):return [j for name,(_,lo,hi) in parts.items() if name.startswith(prefix) for j in range(lo,hi)]
def section(*names):
    idx=ids(*names)
    indices={k:i for i,k in enumerate(idx)}
    triangles=[[indices[v] for v in tri.vertices] for tri in mesh.data.loop_triangles if tri.vertices[0] in indices]
    assert triangles,names
    return lambda vs:BVHTree.FromPolygons([vs[i].co.copy() for i in idx],triangles,all_triangles=True)
areas=dict(hand=('Finger','Thumb','Palm'),head=('Face','Sclera','Iris','Collar'),tail=('SashTail','SashChevron'),
 pants=('Trouser','Calf'),ring=('Ring',),neck=('Face','Neck'),hem=('Hem',),cuff=('Turnback',),coat=('Tunic',),
 left=('BootLeg_l','BootTop_l','Sole_l','Shoe_l','Calf_l'),right=('BootLeg_r','BootTop_r','Sole_r','Shoe_r','Calf_r'))
tests=['left/right','tail/pants','hem/pants','cuff/coat','ring/neck','hand/head']
sections={k:section(*v) for k,v in areas.items()}
soles=[ids('Sole_r'),ids('Sole_l')]
hands=runpy.run_path(str(proto/'Animation/hands.py'))['value']
upper={'spine_01','spine_02','neck','head'}|{n for n in P.keys() if n.startswith(('clavicle','upperarm','lowerarm','hand'))}
axes={'DodgeBack':(0,1,0),'Dodge':(0,-1,0),'DodgeLeft':(1,0,0),'DodgeRight':(-1,0,0),'RefDodge':(0,1,0)}
def play(k,t,begin=.10):
    fist=(0,0)
    move=Vec()
    if k in axes:
        p=get(k,t)
        if t>D:p=blend(p,get('Idle',0),ease((t-D)/.10))
        move=Vec(axes[k])*distance(t)
        fist=hands('Dodge',t)
    elif k=='Jump' or k.startswith('Air'):
        p=get('Jump',t) if t<J else get('Land',t-J)
        move.z=jump(t)
        if k!='Jump' and t>=begin:
            a=t-begin
            w=ease(a/.055)*ease((A[k]['duration_s']-a)/.10)
            p=blend(p,get(k,a),w,upper)
            fist=hands(k[3:],a)
    elif k=='Sprint':
        p=get('RunStart',t) if t<.2 else get('Run',(t+.1)%.6) if t<.5 else get('RunStop',t-.5)
        move.y=-6*min(t,.5)
        fist=(.58,.58)
    else:
        p=get(k,t)
        fist=hands(k,t)
    for n,(r,v) in p.items():
        P[n].rotation_quaternion=r
        P[n].location=v
    for key,w in zip(('Fist_L','Fist_R'),fist):mesh.data.shape_keys.key_blocks[key].value=w
    bpy.context.view_layer.update()
    assert P['root'].matrix_basis.is_identity and rig.matrix_world.is_identity
    return mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices,move
def oldD(t):
    u=clamp(t/D)
    F=lambda x:x**4*(2.5-x*(3-x))
    return 4.5*(u+.48*.15*F(u/.15) if u<.15 else .075+1.48*(u-.075) if u<.40 else 1-1.48*.6*F((1-u)/.6))
def face(k,start):
    name=k.removeprefix('Air')
    h=A[k]['contact_s']
    vs,m=play(k,h+start,start)
    side='_l' if name in ('Punch1','Punch3') else '_r'
    idx=[j for n,(b,lo,hi) in parts.items() if b=='hand'+side and not n.startswith('Ring') for j in range(lo,hi)]
    tips=[vs[i].co*100 for i in idx]
    reach=max(-v.y for v in tips)
    front=[v for v in tips if -v.y>=reach-2]
    zmin,zmax=min(v.z for v in front),max(v.z for v in front)
    return dict(clip=k,start=start,clock=h+start,side=side,forward=reach,lateral=sum(-v.x for v in front)/len(front),lower=zmin,upper=zmax,ground=m.z*100,worldLower=zmin+m.z*100)
def verify():
    report={'blend':sha(srcfile),'model':sha(model),'rig':s['ANIM03_rig'],'base':sha(base),'clips':{}}
    with (here/'samples.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['clip','seconds','path_cm','UE_X','UE_Y','UE_Z','pelvisZ','chestDot','rightSoleZ','leftSoleZ','ankleR_X','ankleR_Y','ankleL_X','ankleL_Y','support','slip_cm','oldCurveSlip_cm'])
        for k,d in {**dict.fromkeys(axes,D),'Jump':.75,'Sprint':.7,**{'Air'+n:.1+A[n]['duration_s'] for n in ('Punch1','Punch2','Punch3','Pull','Burst')}}.items():
            hits={p:[] for p in tests}
            low,hips,slips,oldslips,facing=[],[],[],[],[]
            times={i/120 for i in range(math.ceil(d*120))}|{d}
            if k in axes:times.update(D*i/17 for i in range(18))
            for t in sorted(times):
                vs,m=play(k,t)
                z=[min(vs[j].co.z for j in idx)*100+m.z*100 for idx in soles]
                hip=(P['pelvis'].head.z+m.z)*100
                chest=(P['spine_02'].matrix@P['spine_02'].bone.matrix_local.inverted()).to_3x3()@Vec((0,-1,0))
                feet=[P['foot'+side].head.copy() for side in ('_r','_l')]
                slipsNow=[0.]
                oldNow=[0.]
                support=''
                if k in axes:
                    for i,v in enumerate(feet):
                        lead=(i==0 if k in ('DodgeBack','DodgeRight','RefDodge') else i==1)
                        start=t<=(2 if lead else 3)*D/17
                        if start or t>=(14 if lead else 15)*D/17:
                            support+='RL'[i]
                            a=1-2*i
                            u=v-Vec((-.169*a,.002+.128*a,.088))
                            for fn,lst in [(distance,slipsNow),(oldD,oldNow)]:
                                lst.append(100*(u+Vec(axes[k])*(fn(t)-(0 if start else 4.5))).xy.length)
                if k=='Sprint':
                    for j,a,b,x,y in [(0,0,.05,-13,16.9),(1,0,.0166667,12.6,-16.9),(1,.2,.3,149,-9.5),(0,.5,.6,329,9.5),(1,.6,.7,312.6,-16.9)]:
                        if a<=t<=b:
                            support+='RL'[j]
                            v=feet[j]+m
                            slipsNow.append(math.hypot(-100*v.y-x,-100*v.x-y))
                low.append(min(z));hips.append(hip);facing.append(-chest.y)
                slips.append(max(slipsNow));oldslips.append(max(oldNow))
                vals=[t,m.length*100,-100*m.y,-100*m.x,100*m.z,hip,-chest.y,*z,*[a for v in feet for a in (-100*(v+m).y,-100*(v+m).x)]]
                write([k,*[round(v,6) for v in vals],support,round(slips[-1],5),round(oldslips[-1],5)])
                if abs(t*60-round(t*60))<1e-6 or t==d:
                    trees={n:fn(vs) for n,fn in sections.items()}
                    for pair in tests:
                        x,y=pair.split('/')
                        if trees[x].overlap(trees[y]):hits[pair].append(round(t,4))
            row=dict(low=min(low),hip=[min(hips),max(hips)],chest=min(facing),slip=max(slips),oldCurve=max(oldslips),hits={n:v for n,v in hits.items() if v})
            report['clips'][k]=row
            print(k,[round(x,3) for x in (min(low),min(hips),min(facing),max(slips),max(oldslips))],{n:len(v) for n,v in row['hits'].items()},flush=True)
    contacts=[face(n,0) for n in ('Punch1','Punch2','Punch3','Pull','Burst')]+[face('Air'+n,a) for n in ('Punch1','Punch2','Punch3','Pull','Burst') for a in ([.055,.28,.35] if n=='Punch1' else [.10])]
    seams={}
    for a,t,b,u in [('Jump',J,'Land',0),('RunStart',.2,'Run',.30),('Run',0,'RunStop',0),('Land',.2,'DodgeBack',0)]:
        x,y=get(a,t),get(b,u)
        angle=max(math.degrees(min(q[0].rotation_difference(y[n][0]).angle,2*math.pi-q[0].rotation_difference(y[n][0]).angle)) for n,q in x.items())
        cm=max((q[1]-y[n][1]).length*100 for n,q in x.items())
        seams[a+'_'+b]=dict(angle_deg=angle,location_cm=cm)
        assert angle<.1 and cm<.001,seams
    report['seams']=seams
    report['timing']={k:dict(frames=len(baked[k]),duration=a['duration_s'],contact=a['contact_s'],recovery=a['recover_s']) for k,a in A.items() if a not in dst.actions}
    assert len(report['timing'])==13
    for k in ('DodgeBack','Dodge','DodgeRight','DodgeLeft','Jump','Sprint'):
        row=report['clips'][k]
        assert row['slip']<1.6 and row['low']>-.9 and row['chest']>0 and not row['hits'],k
    assert contacts[5]['worldLower']>160>contacts[6]['worldLower']
    # Re-run the three C3 time offsets including 20 ms after landing.
    report['air1Checks']={}
    for start in (.055,.28,.35):
        hits=[]
        for i in range(47):
            t=i/60
            vs,m=play('AirPunch1',t,start)
            trees={n:fn(vs) for n,fn in sections.items()}
            for pair in tests:
                x,y=pair.split('/')
                if trees[x].overlap(trees[y]):hits.append([pair,i])
        report['air1Checks'][str(start)]=hits
    print('Boundary checks',seams,report['air1Checks'])
    (here/'contacts.json').write_text(json.dumps(contacts,indent=2)+'\n')
    (here/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
if '--film' in sys.argv:exec((here/'film.py').read_text('utf8'))
elif __name__=='__main__':verify()
