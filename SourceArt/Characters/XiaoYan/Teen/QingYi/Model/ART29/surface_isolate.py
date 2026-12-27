"""Test only the exposed collar turnover and tail lighting. No mesh is saved."""
from pathlib import Path
import bpy,runpy

ctx=runpy.run_path(str(Path(__file__).with_name('surface_views.py')))
out,sc=ctx['folder'],ctx['sc']
out.mkdir(exist_ok=False)
ctx['studio']()
views=ctx['cameras'](False)


def take(part,number):
    ctx['aim'](*views[part])
    sc.render.filepath=str(out/(part+'_'+number+'.png'))
    bpy.ops.render.render(write_still=True)


take('Tail','1Original')
for o in sc.objects:
    if o.type=='MESH':o.visible_shadow=False
take('Tail','2ShadowOff')
for o in sc.objects:
    if o.type=='MESH':o.visible_shadow=True
rear=next(o for o in sc.objects if o.type=='LIGHT' and o.location.y>0)
old=rear.location.copy(),rear.rotation_euler.copy()
from mathutils import Vector
rear.location=Vector((.28,1.75,.88))
rear.rotation_euler=(Vector((.17,-.08,.77))-rear.location).to_track_quat('-Z','Y').to_euler()
take('Tail','3LightRear')
rear.location,rear.rotation_euler=old
take('Collar','1Original')
ob=ctx['objects']['Collar']
base=ctx['fit']['original_faces_assigned']['Collar']
assert base==5788 and len(ob.data.polygons)==6664
temporary=bpy.data.materials.new('Diagnostic neutral turnover')
temporary.use_nodes=True
temporary.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.8,.8,.8,1.)
idx=len(ob.data.materials)
ob.data.materials.append(temporary)
for p in ob.data.polygons:
    if p.index>=base:p.material_index=idx
take('Collar','2Turnover')
for o in sc.objects:
    if o.type=='MESH':o.visible_shadow=False
take('Collar','3ShadowOff')
# Restore the unchanged source materials on the next clean run instead of mixing trials.
