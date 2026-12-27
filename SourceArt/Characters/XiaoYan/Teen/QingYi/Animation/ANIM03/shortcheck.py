"""UE01 static target against the v04 proxy in memory. No gameplay changes."""
import sys,struct
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground_check import *
from shortcore import solve,nodes,name,side
import numpy as np
env=Path('../ENV-03/SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE01/SM_TrainingTarget.glb')
assert sha(env)=='1cde721d453ed6e58ae69754111bfd061eabba48b038ca6bbdc9228b3e65350b'
raw=env.read_bytes()
end=20+struct.unpack_from('<I',raw,12)[0]
gltf=json.loads(raw[20:end])
def array(i):
    a=gltf['accessors'][i]
    v=gltf['bufferViews'][a['bufferView']]
    return np.frombuffer(raw,'<f4' if i!=4 else '<u4',v['byteLength']//4,end+8+v['byteOffset']).reshape(-1,3)
# UE +Y is the outward face normal. Character looks toward -Y, right is -X.
verts=array(0)[:,[0,2,1]]*np.array([-1,1,1])
faces=array(4).tolist()
assert len(faces)==8676 and len(verts)==26028
post=BVHTree.FromPolygons(verts.tolist(),faces,all_triangles=True)
def fingers(i):
    return [j for obj,(bone,lo,hi) in parts.items() if bone=='hand'+side(i) and not obj.startswith('Ring') for j in range(lo,hi)]
def gap(points,d):
    rays=[]
    for pt in points:
        hit=post.ray_cast(Vec((pt.x,.6,pt.z)),Vec((0,-1,0)),1)[0]
        if hit!=None:rays.append((d+100*(pt.y-hit.y),pt.x*100,pt.z*100))
    return min(rays,default=(999,0,0))
def stats(i):
    a,b,c=[P[n+side(i)].head.copy() for n in ('upperarm','lowerarm','hand')]
    return [math.degrees((b-a).angle(c-b)),math.degrees((c-b).angle(Vec((0,-1,0)))),*list(a*100),*list(b*100),*list(c*100)]
def setup():
    data={}
    for i in (1,2,3):
        k='Punch'+str(i)
        h=A[k]['contact_s']
        hand=fingers(i)
        for d in nodes:
            clearance=(.16,.32,.10)[i-1]
            y=d-36.3+(112-d)*.035
            for j in range(12):
                p=solve(P,get(k,h),i,d,y)
                vs=pose(p,hands(k,h))
                g,x,z=gap([vs[l].co for l in hand],d)
                if abs(g-clearance)<.007:break
                y+=max(-1.8,min(1.8,g-clearance))*.88
            data[name(i,d)]=y
            print(i,d,*[round(m,2) for m in [y,g,x,z,*stats(i)]],flush=True)
    (here/'shortkeys.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':setup()
