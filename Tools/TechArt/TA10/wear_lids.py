"""Offline first hit classification on Wear2, before joining UE material sections."""
from pathlib import Path
import bpy,runpy,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter
import numpy as np
env=runpy.run_path(str(Path(__file__).with_name("fit_wear.py")),run_name="ray")
obj=env["obj"]
for name in env["b"]["pieces"]:
    for key in obj[name].data.shape_keys.key_blocks:key.value=0
work=env["work"]
def trace(tag):
    out={}
    for blink in (0.,.5,1.):
        env["fit"]["set_face"](blink,0,0,0,0)
        bpy.context.view_layer.update()
        dep=bpy.context.evaluated_depsgraph_get()
        pts,tri,ids=[],[],[]
        for o in obj:
            if o.type!="MESH":continue
            mesh=o.evaluated_get(dep).data
            if o.name in env["b"]["pieces"]:
                print(o.name,max(v.co.z for v in mesh.vertices),flush=True)
                continue
            if max(v.co.z for v in mesh.vertices)<1.47:continue
            offset=len(pts)
            pts.extend([v.co[:] for v in mesh.vertices])
            for p in mesh.polygons:
                tri.append(tuple(offset+i for i in p.vertices))
                ids.append(o.name)
        tree=BVHTree.FromPolygons(pts,tri)
        for angle in (0,38,-38):
            a=math.radians(angle)
            view=Vector((math.sin(a),-math.cos(a),.05)).normalized()
            across=Vector((math.cos(a),math.sin(a),0))
            up=across.cross(-view)
            counts=Counter()
            for ix in range(-180,181):
                start=Vector((0,-.081,1.558))+across*(ix*.00045)+view
                for iz in range(-85,86):
                    at,normal,index,dist=tree.ray_cast(start+up*(iz*.00045),-view)
                    if index is not None:counts[ids[index]]+=1
            out[f"{angle}/{blink}"]=dict(counts)
            print(tag,angle,blink,[(k,v) for k,v in counts.items() if k.startswith(("Lid","Sclera","Iris","Orbital"))],flush=True)
    (work/(tag+".json")).write_text(json.dumps(out,indent=1))
if __name__=="__main__":trace("Lids")
