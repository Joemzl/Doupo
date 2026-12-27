"""C3 on ENV03 A01 target triangles. No game data writes."""
import sys,math,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground_check import *
import numpy as np
env=Path('../ENV-03/SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03/Portable/scenes/scene.gltf')
scene=json.loads(env.read_text('utf8'))
buf=(env.parent/scene['buffers'][0]['uri']).resolve()
assert sha(buf)==buf.stem
raw=buf.read_bytes()
def access(i):
    a=scene['accessors'][i]
    b=scene['bufferViews'][a['bufferView']]
    assert b.get('byteStride',12)==12 and b['buffer']==0
    size=3 if a['type']=='VEC3' else 1
    return np.frombuffer(raw,{5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']],a['count']*size,b['byteOffset']+a.get('byteOffset',0)).reshape(-1,size)
node,=[o for o in scene['nodes'] if o.get('name')=='SM_TrainingTarget']
assert node['matrix'][:12]==[1,0,0,0,0,1,0,0,0,0,1,0]
triangles=[]
for prim in scene['meshes'][node['mesh']]['primitives']:
    xyz=access(prim['attributes']['POSITION'])
    triangles.append(xyz[access(prim['indices']).reshape(-1)])
xyz=np.concatenate(triangles)*100
assert len(xyz)==150108
verts=xyz[:,[2,0,1]]*np.array([-1,1,1])
faces=np.arange(len(verts)).reshape(-1,3).tolist()
def sector(x,y,reach,deg):
    angle=math.radians(deg/2)
    if math.hypot(x,y)>reach+26.00001:return False
    if x>=math.cos(angle)*math.hypot(x,y):return True
    q=max(0,min(reach,x*math.cos(angle)+abs(y)*math.sin(angle)))
    return math.hypot(q*math.cos(angle)-x,q*math.sin(angle)-abs(y))<=26.00001
def local(v):return Vec((-v.y*100,-v.x*100,v.z*100))
def model(n,off=0):
    name='Punch'+str(n)
    side='_r' if n==2 else '_l'
    vs,m=play(name,A[name]['contact_s']+off)
    idx=[j for obj,(bone,lo,hi) in parts.items() if bone=='hand'+side and not obj.startswith('Ring') for j in range(lo,hi)]
    remap={v:i for i,v in enumerate(idx)}
    polys=[[remap[v] for v in f.vertices] for f in mesh.data.loop_triangles if f.vertices[0] in remap]
    pts=[local(vs[j].co) for j in idx]
    return pts,polys,*[local(P[k+side].head) for k in ('upperarm','lowerarm','hand')]
def analyze(n=1,angle=0,off=0):
    pts,polys,shoulder,elbow,wrist=model(n,off)
    rad=math.radians(angle)
    u,v=math.cos(rad),math.sin(rad)
    pole=BVHTree.FromPolygons((verts@np.array([[u,v,0],[-v,u,0],[0,0,1]])).tolist(),faces,all_triangles=True)
    l,m=(elbow-shoulder).length,(wrist-elbow).length
    vec=wrist-shoulder
    def bend(target):
        t=target.length
        return round(math.degrees(math.acos((t*t-l*l-m*m)/(2*l*m))),3) if abs(l-m)<=t<=l+m else None
    reach=math.sqrt((l+m)**2-vec.y**2-vec.z**2)-vec.x
    forward=max(p.x for p in pts)
    # Free camera: static target offset in the attack frame, straight lunge.
    def trial(d):
        x=d*u-[32,26,42][n-1]
        y=d*v
        origin=Vec((x,y,0))
        hand=[p-origin for p in pts]
        contact=bool(pole.overlap(BVHTree.FromPolygons(hand,polys,all_triangles=True)))
        nearest=min(pole.find_nearest(p)[3] for p in hand)
        front=[]
        for p in pts:
            hit=pole.ray_cast(Vec((-100,p.y-y,p.z)),Vec((1,0,0)),200)[0]
            if hit is not None:front.append((x+hit.x-p.x,p.x,p.y,p.z,-hit.x))
        gap=min(front)[0] if front else None
        def correction(dx,dy):
            t=vec+Vec((dx,dy,0))
            return [bend(t),round(math.degrees(vec.angle(t)),3)]
        # Discrete feasibility scan, fixed lengths, original bend plane and hand orientation.
        proposal=None
        if off==0 and abs(angle)<=20:
            import mathutils
            center=local(P['spine_01'].head)
            options=[]
            for yaw in (-6,-3,0,3,6):
                R=mathutils.Matrix.Rotation(math.radians(yaw),3,'Z')
                arm=[R@(p-center)+center for p in pts]
                for side in (-3,0,3):
                    uv=Vec((0,side,0))
                    rays=[]
                    for p in arm:
                        hit=pole.ray_cast(Vec((-100,p.y-y+side,p.z)),Vec((1,0,0)),200)[0]
                        if hit!=None:rays.append(x+hit.x-p.x)
                    if not rays:continue
                    dx=min(rays)
                    if abs(dx)>5:continue
                    target=R@vec+Vec((dx,side,0))
                    flex=bend(target)
                    if flex==None or not 15<=flex<=80:continue
                    upper=R@(elbow-shoulder)
                    lower=R@(wrist-elbow)
                    unit=target.normalized()
                    poleV=(upper-unit*upper.dot(unit)).normalized()
                    a=(l*l+target.length_squared-m*m)/(2*target.length)
                    elbowNew=unit*a+poleV*math.sqrt(l*l-a*a)
                    upperDeg=math.degrees(elbowNew.angle(upper))
                    wristDeg=math.degrees((target-elbowNew).angle(lower))
                    if upperDeg<=14 and wristDeg<=16:
                        options.append((abs(yaw)*.46+abs(dx)+abs(side),yaw,dx,side,flex,upperDeg,wristDeg))
            if options:proposal=list(min(options))[1:]
        return dict(proposal=proposal,start=d,distance=math.hypot(x,y),theta=angle,postAngle=math.degrees(math.atan2(y,x)),range110=sector(x,y,110,130 if n==3 else 110),range70=sector(x,y,70,130 if n==3 else 110),
            overlap=contact,nearest=nearest,signedAxial=gap,axialElbow=correction(gap,0)[0] if gap!=None else None,nearestRay=min(front) if front else None)
    starts=[127,140,168,169] if n==1 and not angle else [140] if angle else [108+[32,26,42][n-1]]
    return dict(n=n,t=A['Punch'+str(n)]['contact_s']+off,angle=angle,forward=forward,elbow=bend(vec),maxExtra=reach,
                lengths=[l,m],wristVector=list(vec),samples=[trial(d) for d in starts])
if __name__=='__main__':
    normal=[analyze(n) for n in (1,2,3)]
    oblique=[analyze(1,a) for a in (-60,-45,-30,-20,-15,-10,-5,5,10,15,20,30,45,60)]
    time=[analyze(n,0,off) for n in (1,2,3) for off in (-.10,-.05,-1/60,1/60,2/60,3/60)]
    for item in normal+oblique:
        for x in item['samples']:
            print(item['n'],x['start'],x['theta'],x['range110'],x['overlap'],round(x['nearest'],2),round(x['signedAxial'],2) if x['signedAxial']!=None else '-',x['axialElbow'],round(item['elbow'],2),round(item['maxExtra'],2))
    (here/'reach.json').write_text(json.dumps(dict(scene=sha(env),buffer=sha(buf),source=sha(ground),normal=normal,oblique=oblique,time=time),indent=2)+'\n')
