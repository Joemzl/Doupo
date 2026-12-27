"""Assemble the released FitA measurement copy for isolated UE migration tests."""
from pathlib import Path
import bpy
import json
from hashlib import sha256

BASE = Path(__file__).resolve().parents[3]
FILE = BASE/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/QY_01_FitA_TA10_v01.blend"
SHA = "5460c55826e2fed8b8fc3a00e29da56f4bc3389e67e54d80884fb94ff922159d"
DEST = "Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01"


def assemble(stage,wear=False,study=None,body04=False,atlas=None):
    if not wear:
        assert sha256(FILE.read_bytes()).hexdigest()==SHA
        bpy.ops.wm.open_mainfile(filepath=str(FILE),load_ui=False,use_scripts=False)
    rig = bpy.data.objects["Armature"]
    bones = set(rig.data.bones.keys())
    head = bpy.data.objects["QY_Head_H35"]
    bpy.ops.object.select_all(action="DESELECT")
    import os,runpy
    surface=os.getenv("TA10_SURFACE")=="1"
    if surface:
        assert atlas is not None and os.getenv("TA10_UV05")=="1"
        mark=runpy.run_path(str(Path(__file__).with_name("surface_mask.py")))["apply"]
        masks={}
    probes = {}
    slots = ["Head","Cloth","Detail"]
    if study and len(study)>2:
        slots+=["Portrait","Arms"]
    mats = [bpy.data.materials.new("Slot_"+slot) for slot in slots]
    images = {}
    for image in bpy.data.images:
        if not image.name.startswith("Color_"):
            continue
        part = "Head" if "5def688b" in image.name else "Cloth"
        image.filepath_raw = str(stage/("T_FitA_"+part+".png"))
        image.file_format = "PNG"
        image.save()
        images[part] = Path(image.filepath_raw).name
    assert set(images)==set(slots[:2])
    for o in list(bpy.context.scene.objects):
        if o.type!="MESH":
            continue
        o.select_set(True)
        o.modifiers.clear()
        if study:
            study[0](o)
        mesh = o.data
        if mesh.shape_keys:
            mesh.shape_keys.animation_data_clear()
        for g in list(o.vertex_groups):
            if g.name not in bones:
                o.vertex_groups.remove(g)
        side = o.name[-1].lower()
        hand = o.name.startswith(("Digit_","QY_Palm_"))
        if hand or o.name.startswith("QY_Boot_"):
            tag = ("hand_" if hand else "sole_")+side
            target = mesh.shape_keys.key_blocks["Fist_"+side.upper()] if mesh.shape_keys else None
            for v in mesh.vertices:
                if not hand and v.co.z>.038:
                    continue
                delta = list(target.data[v.index].co-v.co) if target else [0,0,0]
                probes.setdefault(tag,[]).append([list(v.co),delta,{o.vertex_groups[g.group].name:g.weight for g in v.groups}])
        if mesh.uv_layers:
            mesh.uv_layers.active.name = "UVMap"
        iris = mesh.color_attributes.get("IrisColor")
        attr = mesh.color_attributes.new(name="FitColor",type="BYTE_COLOR",domain="CORNER")
        index = []
        for p in mesh.polygons:
            mat = mesh.materials[p.material_index]
            slot = (0 if "5def688b" in mat.name else 1) if mat.name.startswith("tripo_") else 2
            if study and len(study)>2:
                slot=study[2].get(o.name,{}).get(p.index,slot)
            if atlas is not None:slot=int(atlas[o.name][p.index])
            index.append(slot)
            if slot==4 and o.name=="QY_Tail_L":
                for i in p.loop_indices:attr.data[i].color=(1.,0.,0.,1.)
            if slot==2:
                for i in p.loop_indices:
                    attr.data[i].color = iris.data[i if iris.domain=="CORNER" else mesh.loops[i].vertex_index].color if iris else mat.diffuse_color
                    if study:
                        study[1](o,p,i,mat,attr)
        if surface:mark(o,mesh,attr,index,masks)
        if iris:
            mesh.color_attributes.remove(iris)
        mesh.color_attributes.active_color = mesh.color_attributes["FitColor"]
        mesh.materials.clear()
        for m in mats:
            mesh.materials.append(m)
        for p,k in zip(mesh.polygons,index):
            p.material_index = k
    (stage/"fit_points.json").write_text(json.dumps(probes))
    bpy.context.view_layer.objects.active = head
    bpy.ops.object.join()
    head.modifiers.new("QY_01","ARMATURE").object = rig
    head.name = "FitA"
    assert len(head.data.materials)==len(slots) and len(head.data.vertices)==(155148 if body04 else 156468 if wear else 155012)
    data = head.data.shape_keys.key_blocks
    keys = [k.name for k in list(data)[1:]]
    assert wear or len(keys)==11
    for k in keys:
        data[k].value = 0
    info = dict(vertices=len(head.data.vertices),triangles=len(head.data.loops)-2*len(head.data.polygons),height=174.,
                morphs=keys,textures=images,destination=DEST)
    if surface:
        assert set(masks)=={"QY_Tail_L","QY_Tunic","QY_Neck"}
        info["masks"]=masks
    return rig,head,info
