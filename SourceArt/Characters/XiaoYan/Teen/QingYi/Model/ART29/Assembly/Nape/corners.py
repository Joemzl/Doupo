"""Extract only reference-space head corners. Blender 5.3 --background --factory-startup --offline-mode --disable-autoexec."""
from pathlib import Path
from hashlib import sha256
import bpy,numpy as np,sys
blend,layout,out=map(Path,sys.argv[sys.argv.index("--")+1:])
assert sha256(blend.read_bytes()).hexdigest()=="a737080005dde19c9d0ef04a88374634dce47403f0dca74bbeb21e040d48b143"
assets=np.load(layout)
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(blend)) as (lib,dst):dst.collections=["ART29_Bake05"]
name="QY_Head_H35"
m=dst.collections[0].objects[name].data
uv=np.empty((len(m.loops),2),'f')
m.uv_layers["Atlas05"].data.foreach_get("uv",uv.ravel())
assert np.array_equal(uv*2048,assets[name])
vertices=np.empty((len(m.vertices),3),'f')
m.vertices.foreach_get("co",vertices.ravel())
loops=np.empty(len(m.loops),'i')
m.loops.foreach_get("vertex_index",loops)
xyz=vertices[loops]*1000.
assert xyz.shape==(239310,3) and np.isfinite(xyz).all()
np.save(out,xyz)
print("head corner mm",xyz.shape)
