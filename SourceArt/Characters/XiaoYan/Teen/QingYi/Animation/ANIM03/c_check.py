"""C vs frozen B, pose parity and event review. Background only."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from events import *
assert sha(srcB)=='af150308d6be6773f4bb60c8a76275d72b7ce0757f5d40cc5af6ba21b13d03e6'
srcC=here/'Back_C.blend'
with bpy.data.libraries.load(str(srcC)) as (src,dst):
    keys=list(src.actions)
    dst.actions=keys.copy()
ref=dict(zip(keys,dst.actions))
for key,suffix,count in [('B','DodgeBack',17),('Settle','DodgeBackSettle',12)]:
    A['Orig'+key],baked['Orig'+key]=A[key],baked[key]
    a=A[key]=ref['A_QY_'+suffix]
    baked[key]=[sample(a,a['duration_s']*j/count) for j in range(count+1)]
    for prev,now in zip(baked['Orig'+key],baked[key]):
        for n,(r,v) in prev.items():
            if key=='Settle' or n not in upper:
                assert v==now[n][1] and abs(1-abs(r.dot(now[n][0])))<1e-6,(key,n)
ad.action=None
def clip(tag,t):
    return get(tag+'B',t) if t<=D else get(tag+'Settle',t-D)
def shot(tag,t):
    p=clip(tag,t)
    if t>D:p=blend(p,get('Idle',t-D),ease((t-D-.1)/.1))
    return p
def guard_pose(p,t,version):
    vs=apply(p,t)
    if version:return vs
    w=ease((t-.033)/.057)*ease((.255-t)/.075)
    if w<=0:return vs
    key=mesh.data.shape_keys.key_blocks['Fist_L']
    key.value+=(.12-key.value)*w
    bpy.context.view_layer.update()
    return mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
def worldcheck(output='C.json'):
    results={'B':sha(srcB),'C':sha(srcC)}
    faceidx=ids('Face','Collar','Neck')
    from mathutils.kdtree import KDTree
    for tag in ['Orig','']:
        stopEarly,stopPeak,stopLate=[stop(x) for x in (.033,.133,.235)]
        for name,fn,d in [('release',lambda u:shot(tag,u),.55),('early',stopEarly,.30),('rock',stopPeak,.30),('late',stopLate,.30),('pull',pull,.30)]:
            if tag and name!='release':continue
            hits=[]
            gap=1000
            dot=2
            worst=0
            low=100
            footstep=0
            peak=0
            last={}
            worstTick=None
            for j in range(round(d*240)+1):
                t=j/240
                p=fn(t)
                if name=='release' and not tag:
                    vs=apply(shot('Orig',t),t)
                    lower=[P[n].head.copy() for n in P.keys() if n not in upper]+[vs[i].co.copy() for foot in soles for i in foot]
                vs=guard_pose(p,t if name=='release' else D+t,tag)
                if name=='pull':
                    for key,value in zip(('Fist_L','Fist_R'),hands('Pull',t)):
                        mesh.data.shape_keys.key_blocks[key].value=value
                    bpy.context.view_layer.update()
                    vs=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
                if name=='release' and not tag:
                    comp=[P[n].head.copy() for n in P.keys() if n not in upper]+[vs[i].co for foot in soles for i in foot]
                    worst=max(worst,max((a-b).length*100 for a,b in zip(lower,comp)))
                chest=(P['spine_02'].matrix@P['spine_02'].bone.matrix_local.inverted()).to_3x3()@Vec((0,-1,0))
                dot=min(dot,-chest.y)
                for i,side in enumerate(('_r','_l')):
                    z=100*min(vs[x].co.z for x in soles[i])
                    low=min(z,low)
                    ankle=P['foot'+side].head.copy()
                    if name=='release':ankle.y+=distance(t)
                    if side in last:
                        l,h=last[side]
                        peak=max(peak,100*(l-ankle).length)
                        if max(h,z)<1 and 100*(l-ankle).xy.length>footstep:
                            footstep=100*(l-ankle).xy.length
                            worstTick=(side,t)
                    last[side]=(ankle,z)
                if j%2:continue
                trees={n:f(vs)for n,f in sections.items()}
                for pair in tests:
                    a,b=pair.split('/')
                    if trees[a].overlap(trees[b]):hits.append([round(t,4),pair])
                if name=='release' and .09<=t<=.18:
                    tree=KDTree(len(faceidx))
                    for i in faceidx:tree.insert(vs[i].co,i)
                    tree.balance()
                    gap=min(gap,min(tree.find(vs[i].co)[2] for i in ids(*areas['hand']))*100)
            row=dict(closestStep=worstTick,chest=dot,minZ=low,ankleStep240=peak,under1cmStep240=footstep,hits=hits)
            if name=='release':row.update(minHandGap=gap,maxLowerDelta=worst)
            results[(tag or 'C')+name]=row
            print(tag,name,row,flush=True)
    (here/output).write_text(json.dumps(results,indent=2)+'\n')
if __name__!='__main__':pass
elif '--shoot' not in sys.argv:worldcheck()
else:
    exec((here/'film.py').read_text('utf8'))
    for o in markers:o.hide_render=True
    for tag in ['Orig','']:
        for i in range(30):
            t=i/60
            guard_pose(shot(tag,t),t,tag)
            m=Vec((0,distance(t),0))
            for pos,o in grid:o.location=pos-m
            for view in ('side','player'):
                s.render.resolution_x,s.render.resolution_y=576,396
                path=tmp/f"guard_{tag or 'C'}_{view}_{i:02}.png"
                if view=='player':
                    cam.data.type='PERSP'
                    cam.data.angle=math.radians(68)
                    at=Vec((.32,-.40,.84))
                    cam.location=Vec((1.49,2.62,1.62))
                else:
                    cam.data.type='ORTHO'
                    cam.data.ortho_scale=3.1
                    at=Vec((0,0,.88))
                    cam.location=at+Vec((-8,1.1,.81))
                cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
                s.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
