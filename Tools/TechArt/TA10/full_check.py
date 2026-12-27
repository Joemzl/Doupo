"""Read only the approved ART-29 GLB copy. Geometry in QY_01 Blender centimetres."""
from collections import defaultdict, Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

import bpy
import numpy as np

WORK = Path(__file__).resolve().parents[3]/"Saved/TA10/Full"
SRC = WORK/"original.glb"


def components(edges):
    graph = defaultdict(set)
    for a,b in edges:
        graph[a].add(b)
        graph[b].add(a)
    while graph:
        stack = [next(iter(graph))]
        group = []
        while stack:
            k = stack.pop()
            if k in graph:
                group.append(k)
                stack.extend(graph.pop(k))
        yield group


def section(z):
    # Keys are the exact welded edge endpoint IDs. Never join two close surfaces by tolerance.
    lines,xy = [],{}
    for tri in faces[(zmin<z)&(zmax>z)]:
        hits = []
        for a,b in zip(tri,[tri[1],tri[2],tri[0]]):
            p,q = points[a],points[b]
            if (p[2]<z)!=(q[2]<z):
                k = (min(a,b),max(a,b))
                xy[k] = p[:2]+(q[:2]-p[:2])*(z-p[2])/(q[2]-p[2])
                hits.append(k)
        assert len(hits)==2
        lines.append(hits)
    boxes = []
    for ids in components(lines):
        vs = np.array([xy[i] for i in ids])
        boxes.append(np.r_[vs.min(0),vs.max(0)].round(3).tolist())
    return sorted(boxes)


blob = SRC.read_bytes()
digest = sha256(blob).hexdigest()
assert __debug__ and digest=="c91718680678f0a6ab28a49a6e6a0b41d3a0d179ae453f9063051d6273af007c"
doc = json.loads(blob[20:20+struct.unpack_from("<I",blob,12)[0]])
assert all("uri" not in f for f in doc["buffers"]+doc["images"])
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.import_scene.gltf(filepath=str(SRC),merge_vertices=False)=={'FINISHED'}
obj, = bpy.context.scene.objects
m = obj.data
assert obj.matrix_world.is_identity and not m.shape_keys and not obj.vertex_groups
assert len(m.vertices)==131519 and len(m.polygons)==239460
vs = np.array([list(v.co) for v in m.vertices])
raw = np.array([list(p.vertices) for p in m.polygons])
assert raw.shape==(239460,3)
scale = 1.74/np.ptp(vs[:,2])
vs = vs[:,[1,0,2]]*[1,-1,1]
vs[:,2] -= vs[:,2].min()
vs *= 100*scale
points,ids = np.unique(vs,axis=0,return_inverse=True)
faces = ids.reshape(-1)[raw]
zmin = points[faces,2].min(axis=1)
zmax = points[faces,2].max(axis=1)
pairs = np.vstack([raw[:,[0,1]],raw[:,[1,2]],raw[:,[2,0]]])
original,counts = np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True)
seams = original[counts==1]
joined = ids.reshape(-1)[pairs]
edges,n = np.unique(np.sort(joined,axis=1),axis=0,return_counts=True)
directed = Counter(map(tuple,joined.tolist()))
uv = {l.vertex_index:tuple(m.uv_layers[0].data[l.index].uv) for l in m.loops}
cuts = defaultdict(set)
for a,b in seams:
    i,j = int(ids[a]),int(ids[b])
    if i>j:
        i,j,a,b = j,i,b,a
    cuts[(i,j)].add((uv[a],uv[b]))
groups = sorted(components(edges.tolist()),key=len,reverse=True)
summary = dict(sha256=digest,blender=bpy.app.version_string,vertices=len(vs),triangles=len(raw),
               scale=scale,index_islands=sum(1 for _ in components(original.tolist())),
               index_boundary=len(seams),uv_split_pairs=sum(len(a)==2 for a in cuts.values()),
               positions=len(points),edge_incidence=dict(Counter(map(int,n))),
               winding_conflicts=sum(directed[i,j]!=directed[j,i] for i,j in edges.tolist()),
               parts=[dict(points=len(g),lo=points[g].min(0).round(4).tolist(),
                           hi=points[g].max(0).round(4).tolist()) for g in groups],
               degenerate=sum(f.area<1e-12 for f in m.polygons),
               materials=len(m.materials),uv=len(m.uv_layers),
               maps={i.name.split("_")[0]:[list(i.size),i.colorspace_settings.name,bool(i.packed_file)]
                     for i in bpy.data.images if i.type=="IMAGE"})
print("TOPOLOGY",json.dumps(summary),flush=True)
levels = [1,8.8,30,51.2,55.7,60,66,70,75,77.6,79,80,81,82,83,84,85,86,87,88,89,90,91.6,92.4,
          95,100,105,107,110,113.8,116.3,120,123.5,125,128,132,138.2,142.5,145.3,146.8,148.2,151.5,155.9]
summary["sections_xy_cm"] = {str(z):section(z) for z in levels}
(WORK/"full.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
for z in levels:
    print(z,summary["sections_xy_cm"][str(z)])
print("TA10 FULL PASS")
