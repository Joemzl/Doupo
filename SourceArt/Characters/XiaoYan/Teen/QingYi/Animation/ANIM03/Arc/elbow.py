import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from softproof import *
from collections import Counter
import re
def parts(side):return ['Palm_'+side]+['Digit_'+k+'_'+side for k in ('Index','Thumb','Middle','Ring','Pinky')]
def take(r,t,i):
    p,w=query(i,r,t)
    if r<79:p=blend(p,alt(i,t)[0],(79-r)/13,upper)
    apply(p,w)
def geo(keys,dep):
    vv=[];tri=[];who=[]
    for k in keys:
        ob=obs[k].evaluated_get(dep)
        m=ob.data
        coords=np.empty((len(m.vertices),3),np.float32)
        m.vertices.foreach_get('co',coords.ravel())
        m.calc_loop_triangles()
        index=np.empty((len(m.loop_triangles),3),np.int32)
        m.loop_triangles.foreach_get('vertices',index.ravel())
        tri.extend((index+len(vv)).tolist())
        vv.extend(coords.tolist())
        who.extend([k]*len(index))
    return BVHTree.FromPolygons(vv,tri,all_triangles=True),who,np.asarray(vv)
def see(d,view,eye,marks):
    yaw=math.radians(-90-view)
    pitch=math.radians(-14)
    x=Vec((math.sin(yaw),math.cos(yaw),0))
    y=Vec((math.cos(yaw)*math.sin(pitch),-math.sin(yaw)*math.sin(pitch),math.cos(pitch)))
    z=Vec((-math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),math.sin(pitch)))
    o=Vec(eye) if eye is not None else Vec((0,0,1.4))+x*.85-z*4.85
    f=480/math.tan(math.radians(34))
    def uv(v):
        ray=v-o
        return Vec((640+f*ray.dot(x)/ray.dot(z),360-f*ray.dot(y)/ray.dot(z)))
    pixels=(pts-np.array(o))@np.array([x,y,z]).T
    pix=pixels[:,:2]*[f,-f]/pixels[:,2:]+[640,360]
    lo=np.floor(pix.min(axis=0)).astype(int)
    hi=np.ceil(pix.max(axis=0)).astype(int)
    hit=Counter()
    for i in range(lo[0],hi[0]+1):
        for j in range(lo[1],hi[1]+1):
            ray=(x*(i+.5-640)-y*(j+.5-360)+z*f).normalized()
            q=glove.ray_cast(o,ray)[3]
            if q==None:continue
            other=body.ray_cast(o,ray,q)
            post=tree.ray_cast(o+Vec((0,d*.01,0)),ray,q)
            if other[3]!=None:hit[keys[other[2]]]+=1
            elif post[3]!=None:hit['post']+=1
            else:hit['clear']+=1
    S,E,W=[uv(P[k+'_'+side.lower()].head) for k in ('upperarm','lowerarm','hand')]
    D=E-S
    G=S+D*clamp((W-S).dot(D)/D.length_squared)
    return [move,marks,d,round(view,3),sum(hit.values()),hit['clear'],round(hit['clear']/sum(hit.values()),4),*[round(k,2) for k in [*S,*E,*W,(W-G).length]],json.dumps(hit)]
def measured():
    boot=Path('../CL-12/Saved/CL12/Boot1/S60.log')
    wear=Path('../CL-12/Saved/CL12/Wear2/Full.log')
    for k,f,frames in [('boot',boot,[1735,3176,3177,3178,3179]),('wear',wear,[804,805])]:
        for ln in f.read_text('utf8',errors='ignore').splitlines():
            a=re.search('M1Sample frame=(\\d+) .*? p=\\(([^)]+)\\).*?target=\\(([^)]+)\\).*?eye=\\(([^)]+)\\) yaw=([-0-9.]+)',ln)
            if not a or int(a[1]) not in frames:continue
            p,t,e=[[float(m) for m in a[n].split(',')] for n in (2,3,4)]
            yield round(p[1]-t[1]),-90-float(a[5]),[-e[0]/100,(e[1]-p[1])/100,e[2]/100],k+a[1]
with (out/'elbow.csv').open('w',newline='') as file:
    w=csv.writer(file,lineterminator='\n').writerow
    w(['punch','tag','d','side','hand','visible','ratio','sx','sy','ex','ey','wx','wy','armGap','detail'])
    records=list(measured())
    assert len(records)==7
    for move in [2,1,3]:
      side='R' if move==2 else 'L'
      byhand=parts(side)
      for d in [66,76,82]:
        for t in ([.166667,.2,.216667] if move==2 else [hit(move)]):
            take(d,t,move)
            dep=bpy.context.evaluated_depsgraph_get()
            glove,_,pts=geo(byhand,dep)
            body,keys,_=geo([k for k in obs if k not in byhand],dep)
            if t==.2:
                print(d,'wrist',vec(P['hand_r'].head),flush=True)
                for args in records:
                    if args[0]!=d:continue
                    w(see(*args))
                    for add in (12,20,25,30):
                        # Rotate only the horizontal eye vector around player, not the control axis.
                        eye=Matrix.Rotation(math.radians(add),3,'Z')@Vec(args[2])
                        w(see(d,args[1]+add,eye,args[3]+'+'+str(add)))
            for ang in [-50,-30,0,15,25,35,42,47.4,52,57,62,67,72,77,82]:
                w(see(d,ang,None,round(t*1000)))
