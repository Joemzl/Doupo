from pathlib import Path
import bpy,runpy,math,numpy as np
from collections import Counter
from mathutils import Vector
p=runpy.run_path(str(Path(__file__).with_name("wear_p1.py")),run_name="check")
p["hem_release"]()
d,w=p["data"],p["work"]
d["readback"](json.loads((w/"Hem12/c3poses.json").read_bytes()))
for name,t,dx,dy in (("D013",4/30,444,450),("R137",1/6,462,417),("R137edge",1/6,500,410)):
    p["pose"](t,name=="D013")
    d["drive"]()
    dep=bpy.context.evaluated_depsgraph_get()
    eye=Vector((1.05,1.8,1.01))
    forward=(Vector((.12,0,.78))-eye).normalized()
    side=forward.cross(Vector((0,0,1))).normalized()
    up=side.cross(forward)
    a=math.tan(math.radians(12.5))/384
    hits=[]
    for y in range(dy-6,dy+14):
        for x in range(dx-6,dx+16):
            v=forward+a*((x+.5-384)*side+(383.5-y)*up)
            ok,pos,normal,idx,o,mat=bpy.context.scene.ray_cast(dep,eye,v)
            if ok:hits.append((x,y,o.name,idx))
    print(name,Counter(k for x,y,k,i in hits),hits[:8],flush=True)
    for k in set(k for x,y,k,i in hits):
        o=p["obj"][k]
        mesh=o.data
        ids={v for x,y,label,i in hits if label==k for v in mesh.polygons[i].vertices}
        q=p["arr"](mesh.vertices,"co",3)*1000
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
        print(k,pieces[:8],flush=True)
        for i in sorted({v for x,y,label,i in hits if label==k for v in mesh.polygons[i].vertices})[:3]:
            print(i,q[i],{o.vertex_groups[g.group].name:g.weight for g in mesh.vertices[i].groups},flush=True)
