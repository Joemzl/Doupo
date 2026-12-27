"""Apply reviewed UV04 data to an in-memory copy only. Keep the bound group's skinning."""
from pathlib import Path
import os,bpy,numpy as np,json
from hashlib import sha256
def prepare(study):
    folder=Path(__file__).resolve().parents[3]/"Saved/TA10/UV04"
    new=os.getenv("TA10_UV05")=="1"
    if new:folder=folder.with_name("UV05")
    atlas="Atlas05" if new else "Atlas04"
    audit=json.loads((folder/"audit.json").read_bytes())
    for name,h in audit["sha"].items():assert sha256((folder/name).read_bytes()).hexdigest()==h
    slots=dict(np.load(folder/"Slots.npz"))
    with bpy.data.libraries.load(str(folder/(folder.name+".blend"))) as (lib,dst):
        names=lib.objects[:]
        dst.objects=names[:]
    assert set(slots)==set(names)
    for im in bpy.data.images:
        if im.name.startswith("Color_") and im.name.count("."):im.name="UnusedAtlas_"+im.name
    for n,source in zip(names,dst.objects):
        o=study["obj"][n]
        m=source.data.copy()
        weight=[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices]
        materials=list(o.data.materials)
        indices=[p.material_index for p in o.data.polygons]
        o.data=m
        o.vertex_groups.clear()
        for i,row in enumerate(weight):
            for k,w in row:
                group=o.vertex_groups.get(k) or o.vertex_groups.new(name=k)
                group.add([i],w,"REPLACE")
        m.materials.clear()
        for mat in materials:m.materials.append(mat)
        for p,k in zip(m.polygons,indices):p.material_index=k
        for layer in list(m.uv_layers):
            if layer.name!=atlas:m.uv_layers.remove(layer)
        m.uv_layers[0].name="UVMap"
        m.uv_layers.active_index=0
        m.uv_layers[0].active_render=True
        m.update()
    return slots
