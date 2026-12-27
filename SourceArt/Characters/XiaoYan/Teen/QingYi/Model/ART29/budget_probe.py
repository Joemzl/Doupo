"""Read-only FitB and Hem03 study. Run from a private copy, no saved mesh."""
from pathlib import Path
import sys,hashlib,time,json,runpy,csv,math
import numpy as np
import bpy

root=Path(__file__).resolve().parent
obs=bpy.data.objects
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'

# Capacity check only. Never apply a collapse to the source or to a rig.
from collections import defaultdict
def probe(o):
    m=o.data
    assert not m.shape_keys
    xyz=np.array([v.co[:] for v in m.vertices])*1000
    faces=np.array([p.vertices[:] for p in m.polygons])
    weights=np.zeros((len(xyz),len(o.vertex_groups)))
    for v in m.vertices:
        for g in v.groups:weights[v.index,g.group]=g.weight
    uv=np.array([l.uv[:] for l in m.uv_layers.active.data])*2048
    pos=xyz[faces]
    normal=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1.e-10)
    incident=defaultdict(set)
    adj=defaultdict(set)
    seams=set()
    refs={}
    for i,f in enumerate(faces):
        for j,a in enumerate(f):
            b=f[(j+1)%3]
            adj[a].add(b)
            adj[b].add(a)
            incident[a].add(i)
            tex=tuple(uv[3*i+j])
            if refs.setdefault(a,tex)!=tex:seams.add(a)
    # Exclude original borders, hard turns, any UV split, the contact sole and the main flex zones.
    candidates=[]
    for a,near in adj.items():
        if a in seams or xyz[a,2]<38 or len(near)!=len(incident[a]) or len(near)<4:continue
        if max(weights[a])<.99:continue
        idx=list(incident[a])
        if np.min(normal[idx]@normal[idx].T)<.94:continue
        for b in near:
            if b in seams or len(adj[a]&adj[b])!=2 or len(incident[a]&incident[b])!=2:continue
            if np.max(abs(weights[a]-weights[b]))>.01:continue
            d=xyz[b]-xyz[a]
            if d@d>64:continue
            displacement=max(abs(normal[idx]@d))
            if displacement>.35:continue
            candidates.append((float(displacement),int(a),int(b)))
    dead=set()
    keep=set()
    selection=[]
    for score,a,b in sorted(candidates):
        if a in dead or a in keep or b in dead or dead&adj[a]:continue
        ok=True
        for f in incident[a]-incident[b]:
            ids=faces[f].copy()
            ids[ids==a]=b
            p=xyz[ids]
            n=np.cross(p[1]-p[0],p[2]-p[0])
            if n@normal[f]<max(.01,.96*np.linalg.norm(n)):
                ok=False
                break
            old=uv[f*3:f*3+3]
            new=old.copy()
            new[faces[f]==a]=refs[b]
            def det(t):
                (x,y),(z,w)=t[1:]-t[0]
                return x*w-z*y
            if abs(det(new))<.5 or det(old)*det(new)<=0:
                ok=False
                break
        if ok:
            dead.add(a)
            keep.add(b)
            selection.append((score,o.name,a,b))
    return selection

start=time.perf_counter()
pool=[]
for n in ['BootCuff_L','BootCuff_R','Boot_L','Boot_R']:
    num=probe(obs['QY_'+n])
    print(n,len(num))
    pool.extend(num)
best=sorted(pool)[:1320]
print(len(best),best[-1],time.perf_counter()-start)
with Path(sys.argv[-1]).open('x',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['max_plane_mm','piece','candidate','target'])
    w.writerows(best)
