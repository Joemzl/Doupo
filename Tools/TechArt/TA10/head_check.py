"""Blender 5.3 offline check of an isolated, hash-pinned ART-28 Head_v01 GLB."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector

BASE = Path(__file__).resolve().parents[3]
OUT = BASE/"Saved/TA10/Head"
path = OUT/"original.glb"
blob = path.read_bytes()
assert __debug__ and sha256(blob).hexdigest()=="5d6b25463af93828fc2fefe2e3af64d5722064eaa321debd6b197f66c25e8516"
spec = json.loads(blob[20:20+struct.unpack_from("<I",blob,12)[0]])
assert all("uri" not in item for item in spec["buffers"]+spec["images"])
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=False)=={'FINISHED'}
obj, = bpy.context.scene.objects
mesh = obj.data
verts = [obj.matrix_world @ v.co for v in mesh.vertices]
faces = [tuple(p.vertices) for p in mesh.polygons]
assert (len(verts),len(faces))==(46521,79770) and all(len(p)==3 for p in faces)
lo,hi = [Vector([fn(v[i] for v in verts) for i in range(3)]) for fn in (min,max)]
center = (lo+hi)/2
images = {im.name.split("_")[0]:[list(im.size),im.colorspace_settings.name,bool(im.packed_file)]
          for im in bpy.data.images if im.type=="IMAGE"}
assert len(mesh.materials)==len(mesh.uv_layers)==1 and len(images)==3
info = dict(file_sha256=sha256(blob).hexdigest(),vertices=len(verts),triangles=len(faces),
            materials=1,images=images,low=list(lo),high=list(hi),size=list(hi-lo),
            morphs=bool(mesh.shape_keys),groups=len(obj.vertex_groups),
            zero_area=sum(f.area<=1e-12 for f in mesh.polygons))
unique = {}
remap = [unique.setdefault(tuple(v),i) for i,v in enumerate(verts)]
sources = defaultdict(list)
for a,b,c in faces:
    for i,j in ((a,b),(b,c),(c,a)):
        sources[tuple(sorted((i,j)))].append((i,j))
uv = mesh.uv_layers.active.data
coords = {l.vertex_index:tuple(uv[l.index].uv) for l in mesh.loops}
edges = defaultdict(list)
for rows in sources.values():
    for i,j in rows:
        edges[tuple(sorted((remap[i],remap[j])))].append((i,j))
seam = different_uv = same_winding = 0
for rows in edges.values():
    if len(rows)!=2:
        continue
    (i,j),(k,l) = rows
    if remap[i]!=remap[l]:
        same_winding += 1
        k,l = l,k
    if (i,j)!=(l,k):
        seam += 1
        different_uv += int(coords[i]!=coords[l] or coords[j]!=coords[k])
graph = defaultdict(set)
for a,b in edges:
    graph[a].add(b)
    graph[b].add(a)
sizes = []
while graph:
    stack = [next(iter(graph))]
    count = 0
    while stack:
        n = stack.pop()
        if n in graph:
            stack.extend(graph.pop(n))
            count += 1
    sizes.append(count)
info.update(unique_xyz=len(unique),index_edges=dict(Counter(map(len,sources.values()))),
            geometric_edges=dict(Counter(map(len,edges.values()))),split_pairs=seam,uv_pairs=different_uv,
            bad_winding=same_winding,component_sizes=sorted(sizes,reverse=True))
# +X is forward in this readback. Isolate the chin from the nape/cut.
chin = min((v for v in verts if v.x>center.x+.215),key=lambda v:v.z)
cut = [v for v in verts if v.z-lo.z<.003]
origin = Vector([(min(v[i] for v in cut)+max(v[i] for v in cut))/2 for i in range(3)])
scale = .272/(hi.z-chin.z)
def z_cm(z):
    return 174-(hi.z-z)*scale*100


# Only probe a rigid follower in RAM. No .blend or mesh output.
def rigid():
    import runpy
    from mathutils import Matrix
    rig = runpy.run_path(str(Path(__file__).with_name("trial.py")))["load_rig"]()
    pivot = rig.data.bones["head"].head_local.copy()
    mapping = (Matrix.Translation((pivot.x,pivot.y,1.74)) @ Matrix.Rotation(-math.pi/2,4,'Z')
               @ Matrix.Scale(scale,4) @ Matrix.Translation((-origin.x,-origin.y,-hi.z)))
    obj.data.transform(mapping @ obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    obj.vertex_groups.new(name="head").add(list(range(len(verts))),1.0,'REPLACE')
    obj.modifiers.new("RigidProbe","ARMATURE").object = rig
    p = rig.pose.bones["head"]
    neutral = [mapping @ v for v in verts]
    neck = [i for i,v in enumerate(verts) if v.z-lo.z<.003]
    tip = min((i for i,v in enumerate(verts) if v.x<origin.x-.135),key=lambda i:verts[i].z)
    jaw = min(range(len(verts)),key=lambda i:(verts[i]-chin).length_squared)
    rows = {}
    for yaw,pitch in [(0,0),(-45,0),(45,0),(0,20),(0,-20),(-45,20),(45,-20),(0,0)]:
        m = (Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(yaw),4,'Z')
             @ Matrix.Rotation(math.radians(pitch),4,'X') @ Matrix.Translation(-pivot))
        p.matrix = m @ p.bone.matrix_local
        bpy.context.view_layer.update()
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        vs = [v.co.copy() for v in evaluated.data.vertices]
        err = max((a-m@b).length for a,b in zip(vs,neutral))
        assert len(vs)==len(verts) and err<1e-5
        rows[f"{yaw},{pitch}" if yaw or pitch or not rows else "reset"] = {
            "max_rigid_error_mm":round(1000*err,6),
            "cut_displacement_cm":round(max((vs[i]-neutral[i]).length for i in neck)*100,4),
            "jaw_z_cm":round(vs[jaw].z*100,3),"rear_tip_z_cm":round(vs[tip].z*100,3)}
    return rows


info.update(chin=list(chin),cut_center=list(origin),cut_count=len(cut),scale_for_27_2=scale,
            whole_height_cm=(hi.z-lo.z)*100*scale,cut_z_cm=z_cm(lo.z),
            eye_line_cm=z_cm(center.z+(300-360)*1.12/600),
            ear_range_cm=[z_cm(center.z+(300-y)*1.12/600) for y in (438,325)])
if "--views" in sys.argv:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 2
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x = scene.render.resolution_y = 600
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("Neutral")
    scene.world.color = (.6,.6,.6)
    mat = mesh.materials[0]
    nodes = mat.node_tree.nodes
    albedo, = [n for n in nodes if n.type=='TEX_IMAGE' and n.image.name.startswith("Color")]
    emit = nodes.new("ShaderNodeEmission")
    mat.node_tree.links.new(albedo.outputs[0],emit.inputs[0])
    mat.node_tree.links.new(emit.outputs[0],next(n for n in nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.12
    for degrees in [0,90,-90,180,52,128]:
        angle = math.radians(degrees)
        cam.location = center+3*Vector((math.sin(angle),-math.cos(angle),0))
        cam.rotation_euler = (center-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath = str(OUT/f"view_{degrees}.png")
        bpy.ops.render.render(write_still=True)
info["rigid_yaw_pitch_deg"] = rigid()
print("HEAD",json.dumps(info),flush=True)
(OUT/"head.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf8")
