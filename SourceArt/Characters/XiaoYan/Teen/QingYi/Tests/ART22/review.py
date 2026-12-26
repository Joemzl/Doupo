"""Blender 5.3, background. Inspect the archived workshop GLB and render a review."""
import bpy, bmesh, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

base = Path(__file__).resolve().parent
stem = 'XiaoYan_Teen_QingYi_Ring_H35_v01'
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.import_scene.gltf(filepath=str(base/(stem+'.glb'))) == {'FINISHED'}
sc = bpy.context.scene
sc.view_layers[0].update()
obs = [o for o in sc.objects if o.type == 'MESH']
assert obs
verts, polys, stats = [], [], []
for ob in obs:
    me = ob.data
    me.calc_loop_triangles()
    bm = bmesh.new()
    bm.from_mesh(me)
    # Split UV seams can duplicate vertices. Inspect a welded analysis copy only.
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=max(ob.dimensions)*1e-6)
    stats.append(dict(vertices=len(me.vertices), triangles=len(me.loop_triangles),
                      uv=len(me.uv_layers), nonmanifold_after_weld=sum(not e.is_manifold for e in bm.edges),
                      euler_after_weld=len(bm.verts)-len(bm.edges)+len(bm.faces)))
    bm.free()
    offset=len(verts)
    verts.extend([tuple(ob.matrix_world @ v.co) for v in me.vertices])
    polys.extend([tuple(i+offset for i in f.vertices) for f in me.loop_triangles])
tree=BVHTree.FromPolygons(verts,polys,all_triangles=True)
v=np.array(verts)
_,axes=np.linalg.eigh(np.cov(v.T))
coords=v @ axes
dims=np.ptp(coords,axis=0)
center=axes @ ((coords.min(axis=0)+coords.max(axis=0))/2)
depth=float(dims.max())
axis,across,up=axes.T
# Project rays along the shortest principal axis. Check 16 radii, not just the midpoint.
def hit(p):
    return tree.ray_cast(Vector(p-axis*depth),Vector(axis),2*depth)[0] is not None
radii=[]
for a in np.linspace(0,2*np.pi,16,endpoint=False):
    direction=across*np.cos(a)+up*np.sin(a)
    radii.append(next((i for i in range(101) if hit(center+direction*depth*i/200)),None))
report=dict(meshes=stats,images=[list(im.size) for im in bpy.data.images],
            materials=len(bpy.data.materials),dimensions=sorted(dims.tolist()),
            center_open=not hit(center),first_hit_pct_of_outer_radius=radii)
print('RING REPORT',json.dumps(report))
(base/'geometry.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

def place(data,vec):
    ob=bpy.data.objects.new(data.name,data)
    sc.collection.objects.link(ob)
    ob.location=Vector(center+depth*vec)
    ob.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler()
    return ob

sc.render.engine='CYCLES'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.render.resolution_percentage=100
sc.render.resolution_x=900
sc.render.resolution_y=820
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.world=bpy.data.worlds.new('Review')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.62,.64,.69,1)
cam=bpy.data.cameras.new('Ring')
cam.type='ORTHO'
cam.ortho_scale=depth*1.36
cam.clip_start=depth*.01
cam.clip_end=depth*20
sc.camera=place(cam,axis*2.7+across*1.38+up*.4)
for i,vec in enumerate([axis-across+up,axis*.9+across-up*.45,-axis*.5+up]):
    lamp=bpy.data.lights.new('Softbox','AREA')
    lamp.size=depth*.95
    lamp.energy=depth**2*[24,12,16][i]
    place(lamp,vec)
sc.render.filepath=str(base/(stem+'_Review.png'))
bpy.ops.render.render(write_still=True)
