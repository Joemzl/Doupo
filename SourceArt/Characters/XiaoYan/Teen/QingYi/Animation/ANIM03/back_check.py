"""Compare A and B in one calibrated studio. All measurements use the v04 proxy."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proof import *
from mathutils import Quaternion
srcB=here/'Back_B.blend'
with bpy.data.libraries.load(str(srcB)) as (src,dst):
    names=list(src.actions)
    dst.actions=names.copy()
extra=dict(zip(names,dst.actions))
for tag,name,n in [('B','DodgeBack',17),('Hi','DodgeBack',68),('Settle','DodgeBackSettle',12)]:
    a=A[tag]=extra['A_QY_'+name]
    baked[tag]=[sample(a,a['duration_s']*j/n) for j in range(n+1)]
ad.action=None
assert len(extra)==2
def apply(p,t):
    for n,(r,v) in p.items():
        P[n].rotation_quaternion=r
        P[n].location=v
    for key,w in zip(('Fist_L','Fist_R'),hands('Dodge',min(D,t))):
        mesh.data.shape_keys.key_blocks[key].value=w
    bpy.context.view_layer.update()
    assert P['root'].matrix_basis.is_identity and rig.matrix_world.is_identity
    return mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
def take(tag,t):
    if tag in ('B','Hi'):
        p=get(tag,t) if t<=D else get('Settle',t-D)
        return apply(p,t)
    return play(tag,t)[0]
def checks():
    stats={'A':sha(srcfile),'B':sha(srcB)}
    with (here/'back.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['clip','s','d_cm','hip_cm','chest_dot','R_sole_cm','L_sole_cm','R_slip','L_slip'])
        for tag in ['DodgeBack','B','Hi','Dodge','DodgeLeft','DodgeRight']:
            axis=Vec(axes.get(tag,(0,1,0)))
            times=sorted({j/240 for j in range(116)}|{D*i/17 for i in range(18)})
            slips=[[],[]]
            floor=[]
            hip=[]
            facing=[]
            hits={}
            for t in times:
                vs=take(tag,t)
                pos=axis*distance(t)
                z=[100*min(vs[j].co.z for j in subset) for subset in soles]
                floor.extend(z)
                hip.append(P['pelvis'].head.z*100)
                facing.append(-(P['spine_02'].matrix@P['spine_02'].bone.matrix_local.inverted()@Vec((0,-1,0))-P['spine_02'].matrix@P['spine_02'].bone.matrix_local.inverted()@Vec()).y)
                row=[]
                for i,suffix in enumerate(('_r','_l')):
                    lead=i==int(tag in ('Dodge','DodgeLeft'))
                    start=t<=(2 if lead else 3)*D/17
                    if start or t>=(14 if lead else 15)*D/17:
                        a=1-2*i
                        err=(P['foot'+suffix].head+pos-Vec((-.169*a,.002+.128*a,.088))-axis*(0 if start else 4.5)).xy.length*100
                        row.append(round(err,5))
                        slips[i].append(err)
                    else:row.append('')
                write([tag,*[round(x,6) for x in [t,distance(t)*100,hip[-1],facing[-1],*z]],*row])
                if abs(t*120-round(t*120))<1e-6:
                    trees={n:fn(vs) for n,fn in sections.items()}
                    for pair in tests:
                        x,y=pair.split('/')
                        if trees[x].overlap(trees[y]):hits.setdefault(pair,[]).append(round(t,4))
            stats[tag]=dict(R=max(slips[0]),L=max(slips[1]),low=min(floor),hip=min(hip),chest=min(facing),hits=hits)
            print(tag,stats[tag],flush=True)
    (here/'back.json').write_text(json.dumps(stats,indent=2)+'\n')
if __name__=='__main__' and '--shoot' in sys.argv:
    exec((here/'film.py').read_text('utf8'))
    for o in markers:o.hide_render=True
    s.cycles.samples=3
    for tag in ('DodgeBack','B','Dodge','DodgeLeft','DodgeRight'):
        if '--only' in sys.argv and tag not in sys.argv:continue
        for i in range(30):
            if '--quick' in sys.argv and i not in (2,8,15):continue
            t=i/60
            take(tag,t)
            m=Vec(axes.get(tag,(0,1,0)))*distance(t)
            for p,o in grid:o.location=p-m
            for view in ['world','player','close']:
                path=tmp/f'blind_{tag}_{view}_{i:02}.png'
                if path.exists() and '--redo' not in sys.argv:continue
                s.render.resolution_x,s.render.resolution_y=(1152,358) if view=='world' else (576,396)
                if view=='player':
                    cam.data.type='PERSP'
                    cam.data.angle=math.radians(68)
                    at=Vec((-.32,-.40,.84))
                    cam.location=Vec((-1.49,2.62,1.62))
                else:
                    cam.data.type='ORTHO'
                    fixed=view=='world'
                    cam.data.ortho_scale=6.69 if fixed else 3.1
                    at=(Vec(axes.get(tag,(0,1,0)))*2.25-m if fixed else Vec())+Vec((0,0,.88))
                    cam.location=at+(Vec((0,8,.82)) if fixed and abs(m.x)+abs(axes.get(tag,(0,1,0))[0])>0 else Vec((-8,.0 if fixed else 1.1,.81)))
                cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
                s.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
elif __name__=='__main__':checks()
