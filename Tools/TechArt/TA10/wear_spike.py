from pathlib import Path
import bpy,runpy,math,numpy as np,json
from collections import Counter
from mathutils import Vector
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="check")
p["hem_release"]()
d,w=p["data"],p["work"]
poses=json.loads((w/"Pass/c3poses.json").read_bytes())
for k in poses:d["tracks"][k[5:]]=(.4,None)
d["readback"](poses)
for name,t,dx,dy in (("P001",1/30,420,492),("P002",2/30,420,498),("P003",3/30,420,490),("P015",3/30,421,486),("P005",5/30,411,466),("P015B",3/30,304,421)):
    d["move"]("PassSide"+("R" if name.startswith("P015") else "L"),t)
    d["fit"]["set_face"](0,0,0,.58,.58)
    print(name,d["drive"](),flush=True)
    dep=bpy.context.evaluated_depsgraph_get()
    eye=Vector((1.05,1.8,1.01))
    forward=(Vector((.12,0,.78))-eye).normalized()
    side=forward.cross(Vector((0,0,1))).normalized()
    up=side.cross(forward)
    a=math.tan(math.radians(12.5))/384
    hits=[]
    for y in range(dy-13,dy+22,2):
        for x in range(dx-30,dx+41,2):
            v=forward+a*((x+.5-384)*side+(383.5-y)*up)
            ok,pos,normal,idx,o,mat=bpy.context.scene.ray_cast(dep,eye,v)
            if ok:hits.append((x,y,o.name,idx))
    print(name,Counter(k for x,y,k,i in hits),hits[:8],flush=True)
    for k in set(k for x,y,k,i in hits):
        o=p["obj"][k]
        mesh=o.data
        ids={v for x,y,label,i in hits if label==k for v in mesh.polygons[i].vertices}
        q=p["arr"](mesh.vertices,"co",3)*1000
        if k=="QY_FrontFlap":
            idx=list(ids)
            ev=p['arr'](o.evaluated_get(dep).data.vertices,"co",3)*1000
            print("bounds",np.round(np.percentile(q[idx],[0,50,100],axis=0),1).tolist(),np.round(np.percentile(ev[idx],[0,50,100],axis=0),1).tolist(),flush=True)
            for key in mesh.shape_keys.key_blocks:
                if key.value:
                    print(key.name, np.round(np.percentile(p['arr'](key.data,"co",3)[idx]*1000-q[idx],50,axis=0),1).tolist(),flush=True)
        adj=[set() for _ in q]
        for e in mesh.edges:
            a,b=e.vertices[:]
            adj[a].add(b)
            adj[b].add(a)
        pieces=[]
        while ids:
            s={next(iter(ids))}
            check=set(s)
            while check:
                check=set().union(*(adj[i] for i in check))-s
                s|=check
            ids-=s
            xyz=q[list(s)]
            pieces.append((len(s),np.round(xyz.min(0),1).tolist(),np.round(xyz.max(0),1).tolist()))
        print(k,pieces[:3],flush=True)
        for i in sorted({v for x,y,label,i in hits if label==k for v in mesh.polygons[i].vertices})[:3]:
            print(i,q[i],{o.vertex_groups[g.group].name:g.weight for g in mesh.vertices[i].groups},flush=True)
