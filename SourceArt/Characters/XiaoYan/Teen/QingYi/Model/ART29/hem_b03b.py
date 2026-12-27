"""Hem04 against TA 6f61a44 B03b on a private reference."""
from pathlib import Path
import hashlib
root=Path(__file__).resolve().parent
prev=(root/'circle_probe.py').read_bytes()
assert hashlib.sha256(prev.replace(b'\r\n',b'\n')).hexdigest()=='189829b01b111fcffbde02d95bff16358a9d3beb2c34ed347c48d4257b303416'
exec(prev.decode().split('\ndata={}')[0].replace('k.startswith("Circle")','k.startswith(("Circle","PassSide"))'))
env=dict(obj=obj,r=lambda a,b,x:r(x,a,b),arr=arr,bpy=bpy,np=np)
code=ast.parse(read(case/'b03b.py','b64c69874cbb68c3a7a9f98ef1197a6ef2e1148117e29459926970a4e2b2549f'))
code.body=[q for q in code.body if isinstance(q,ast.FunctionDef) and q.name=='pants_trial']
exec(compile(code,'B03b','exec'),env)
env['pants_trial']()
pt=json.loads(read(case/'pass.json','aeadd2b781f60eef9dcc19d2825d6e949891fb78e8130c28290cdf5d155f3ff3'))
for k in pt:tracks[k[5:]]=(.4,None)
readback(pt)
def view(label):
    f=int(label[1:])
    if label[0]=='D':
        w=action('D%03d'%(9+f))
    elif label[0]=='P':
        w=assign(sample('PassSide'+('L' if f%24<12 else 'R'),f%12/30))
    elif label[0]=='S':w=circle('R',66,f%15*4)
    else:w=action('R%d'%(117+f%39))
    cam=scene.camera
    cam.data.type='PERSP'
    cam.location=Vector((-4.8,1.16,2.56) if label[0]=='D' else (2.2,-2,1.12))
    cam.rotation_euler=(Vector((0,0,.82 if label[0]=='D' else .84))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.angle=math.radians(16 if label[0]=='D' else 24)
    bpy.context.view_layer.update()
    return w
def rays(label,at):
    cm=scene.camera
    dep=bpy.context.evaluated_depsgraph_get()
    tt={n:BVHTree.FromObject(obj[n],dep) for n in names}
    k=math.tan(cm.data.angle*.5)/384
    for x,y in at:
        direction=cm.matrix_world.to_3x3()@Vector((k*(x+.5-384),k*(383.5-y),-1))
        res=[]
        for n,t in tt.items():
            co,no,i,d=t.ray_cast(cm.location,direction)
            if co is not None:res.append((d,n,i,co,no))
        if res:
            d,n,i,co,no=min(res)
            print(x,y,n,i,(read_xyz(obj[n])[list(obj[n].data.polygons[i].vertices)]).mean(0).round().tolist(),(np.array(no)*10).round().astype(int).tolist())
        else:print(x,y,'none')
from mathutils import geometry
def visible(cam):
    dep=bpy.context.evaluated_depsgraph_get()
    a,b=[obj['QY_'+n].evaluated_get(dep).data for n in ['FrontFlap','Trouser_L']]
    result=[]
    def tree(m):
        return BVHTree.FromPolygons([v.co[:] for v in m.vertices],[p.vertices[:] for p in m.polygons])
    for i,j in tree(a).overlap(tree(b)):
        t1=[a.vertices[k].co for k in a.polygons[i].vertices]
        t2=[b.vertices[k].co for k in b.polygons[j].vertices]
        pts=[]
        for t,u in ((t1,t2),(t2,t1)):
            for x,y in zip(t,t[1:]+t[:1]):
                p=geometry.intersect_ray_tri(*u,y-x,x,True)
                if p is not None and (p-x).length<(y-x).length+1.e-6:pts.append(p)
        if pts:
            p=sum(pts,Vector())/len(pts)
            hit,loc,no,face,ob,mat=scene.ray_cast(dep,cam,(p-cam).normalized(),distance=(p-cam).length-.00035)
            result.append([i,j,round(1000*(pts[-1]-pts[0]).length,3),ob.name if hit else 'clear'])
    return result
# Lower edge of the actual front cloth, excluding the new thickness.
ix=[]
for x in range(-130,66,5):
    sel=np.flatnonzero((abs(rest[:,0]-x)<3)&(np.arange(len(rest))<6557))
    if len(sel):ix.append(sel[np.argmin(rest[sel,2])])
def profile():
    p=evaluated(front)[ix]
    screen=np.array([world_to_camera_view(scene,scene.camera,Vector(pt*.001)) for pt in p])
    return np.column_stack([rest[ix],p,screen[:,0]*768,(1-screen[:,1])*768]).round(1)
def soften_local(dy,sz,wide):
    data=np.load(root/'Assembly/Hem04/Front.npz')
    x,y,z=rest.T
    for k in library['KEYS']:
        p=data[k].copy().astype(float)*1000
        if k.startswith('Lift'):
            a=int(k[4:-2])
            skin=r(z,933,825)
            xy=r(x,-115,-75)*r(x,6,-35)
            p[:,1]-=dy*r(a,12,42)*(1-.20*r(a,45,80))*xy*skin
            p[:,2]+=sz*r(a,12,42)*r(x,-98,-65)*r(x,0,-42)*skin
            patch=r(a,60,80)*r(x,58,91)*r(x,148,115)*r(z,914,856)
            p[:,1]-=wide*patch
            p[:,2]+=wide*.402*patch
        front.data.shape_keys.key_blocks[k].data.foreach_set('co',np.ascontiguousarray(p*.001,'f').ravel())
    front.data.update()
    bpy.context.view_layer.update()
def show(tag,ver):
    w=view(tag)
    vis=visible(scene.camera.location)
    print(ver,tag,collisions(),Counter(h[3] for h in vis),both_hands(),flush=True)
    sc=scene
    sc.render.resolution_x=sc.render.resolution_y=768
    sc.render.use_border=True
    sc.render.use_crop_to_border=True
    sc.render.border_min_x=.36 if tag[0]=='D' else .15
    sc.render.border_max_x=.78 if tag[0]=='D' else .59
    sc.render.border_min_y=.3;sc.render.border_max_y=.66
    sc.render.filepath=str(out/(ver+tag+'.png'))
    bpy.ops.render.render(write_still=True)
def scan():
    rows=[]
    for tag in ['R%03d'%n for n in range(84,101)]+['S%03d'%n for n in range(30,45)]+['P%03d'%n for n in range(48,72)]+['D%03d'%n for n in range(1,9)]:
        w=view(tag)
        c=collisions()
        dg=bpy.context.evaluated_depsgraph_get()
        ft=BVHTree.FromObject(front,dg)
        hits={}
        for side in 'LR':
            for part in ['QY_Palm','QY_Cuff','QY_Forearm']+['Digit_'+x for x in ['Thumb','Index','Middle','Ring','Pinky']]:
                name=part+'_'+side
                n=len(ft.overlap(BVHTree.FromObject(obj[name],dg)))
                if n:hits[name]=n
        rows.append(dict(tag=tag,contacts=c,hits=hits,weights=w,visible=visible(scene.camera.location) if c[1]>0 else []))
    return rows
for ver,amp in [('A',(0,0,0)),('B',(31,11,34))]:
    soften_local(*amp)
    rows=scan()
    print(ver,'left/right/hands',[(q['tag'],q['contacts'][:2],q['hits']) for q in rows if any(q['contacts'][:2]) or q['hits']],flush=True)
    (out/(ver+'.json')).write_text(json.dumps(rows,indent=1)+'\n')
    for label in ['R087','R088','S030','D007','P068']:show(label,ver)
if '--dense' in sys.argv:
    ks={k:library['read_key'](front.data.shape_keys.key_blocks[k]) for k in library['KEYS']}
    np.savez_compressed(out/'Front05.npz',signature=library['signature'](front),**ks)
    library['replace_trial'](front,out/'Front05.npz')
    def measure():
        dep=bpy.context.evaluated_depsgraph_get()
        ft=BVHTree.FromObject(front,dep)
        def n(o):return len(ft.overlap(BVHTree.FromObject(o,dep)))
        hits={o.name:q for o in obj if o.name.startswith(('Digit_','QY_Palm','QY_Cuff','QY_Forearm')) and (q:=n(o))}
        return dict(hands=hits,right=n(right),left=n(obj['QY_Trouser_L']))
    dense={}
    control={}
    ids=['Lift80_R','Lift100_R']
    for label,amp in [('A',(0,0,0)),('B',(31,11,34))]:
        soften_local(*amp)
        control[label]={}
        for k in range(112,177):
            j=k/4
            assign(sample("Run",(j+12)/120))
            control[label][j]=measure()
    (out/'adjacent.json').write_text(json.dumps(control,indent=1)+'\n')
    print('f73',[(i,control['A'][i]['left'],control['B'][i]['left']) for i in control['A'] if control['A'][i]['left'] or control['B'][i]['left']],flush=True)
    for j in range(157):
        pose(j)
        dense['run'+str(j)]=measure()
    for k in ('RunLeft','RunRight','RunBack'):
        for j in range(73):
            for i,mix in enumerate((j/72,.5,1-j/72)):
                pose(j,(k,mix))
                dense[k+str(j)+'_'+str(i)]=measure()
    print('dense',len(dense),sum(bool(q['hands']) for q in dense.values()),flush=True)
    for side in 'LR':
        for rad,n in [(66,60),(82,54),(95,48),(108,48)]:
            for j in range(n+1):
                circle(side,rad,j)
                dense['circle'+side+str(rad)+'_'+str(j)]=measure()
    print('circle',len(dense)-814,sum(bool(q['right']) for n,q in dense.items() if n.startswith('circle')),flush=True)
    (out/'dense.json').write_text(json.dumps(dense,indent=1)+'\n')
