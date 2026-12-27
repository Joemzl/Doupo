"""Per-corner trial data. Keep the source normal, UV, albedo and morph streams untouched."""
from mathutils import Vector

def apply(o,mesh,attr,slots,stats):
    if o.name not in ("QY_Tail_L","QY_Tunic","QY_Neck"):return
    count=0
    ids=set()
    if o.name=="QY_Neck":mesh.calc_tangents(uvmap="UVMap")
    for p in mesh.polygons:
        slot=slots[p.index]
        if o.name=="QY_Tail_L":
            assert slot==1
            for i in p.loop_indices:attr.data[i].color=(1.,0.,0.,1.)
            count+=1
        elif o.name=="QY_Tunic":
            if slot!=2 or not mesh.materials[p.material_index].name.lower().startswith("qy_skin"):continue
            x,y,z=p.center*1000
            if abs(x)>45 or y>-18 or not 1350<z<1425:continue
            for i in p.loop_indices:
                data=attr.data[i]
                data.color_srgb=(*data.color_srgb[:3],0.)
            count+=1
            ids.add(p.index)
        else:
            assert slot==0
            for i in p.loop_indices:
                loop=mesh.loops[i]
                x,y,z=mesh.vertices[loop.vertex_index].co*1000
                t=max(0.,min(1.,(14-abs(x-26))/7,(18-abs(y+36))/9,(16-abs(z-1391))/8))
                if not t:continue
                target=Vector((x*.74,-46.,11.)).normalized()
                basis=(loop.tangent,loop.bitangent,mesh.corner_normals[i].vector)
                attr.data[i].color_srgb=(*(.5+.5*axis.dot(target) for axis in basis),1.-t)
                count+=1
                ids.add(p.index)
    if o.name=="QY_Neck":
        mesh.free_tangents()
        assert {2301,2304,2170,2139}<=ids
    if o.name=="QY_Tunic":assert {12408,12409,12410,12477,12478}<=ids
    if o.name=="QY_Tail_L":assert count==7945
    stats[o.name]=count
