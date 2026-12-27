"""Isolated FitA preview materials. No production content access."""
import unreal as u


def prepare(mesh,ref,root,dest,reload):
    lib = u.EditorAssetLibrary
    tools = u.AssetToolsHelpers.get_asset_tools()
    edit = u.MaterialEditingLibrary
    materials = {}
    for part in ("Head","Cloth","Detail"):
        name = "M_FitA_"+part
        if reload:
            mat = lib.load_asset(dest+name)
            assert mat
        else:
            mat = tools.create_asset(name,dest.rstrip("/"),u.Material,u.MaterialFactoryNew())
            mat.set_editor_property("two_sided",True)
            edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_SKELETAL_MESH)
            edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_MORPH_TARGETS)
            if part=="Detail":
                color = edit.create_material_expression(mat,u.MaterialExpressionVertexColor,-420,0)
            else:
                task = u.AssetImportTask()
                task.automated,task.save = True,True
                task.filename = str(root/ref["textures"][part])
                task.destination_path = dest.rstrip("/")
                tools.import_asset_tasks([task])
                tex, = [o for o in task.get_objects() if isinstance(o,u.Texture2D)]
                assert tex.get_name()=="T_FitA_"+part
                color = edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-420,0)
                color.set_editor_property("texture",tex)
            rough = edit.create_material_expression(mat,u.MaterialExpressionConstant,-400,300)
            rough.set_editor_property("r",.78)
            assert edit.connect_material_property(color,"",u.MaterialProperty.MP_BASE_COLOR)
            assert edit.connect_material_property(rough,"",u.MaterialProperty.MP_ROUGHNESS)
            edit.recompile_material(mat)
            assert lib.save_loaded_asset(mat,only_if_is_dirty=False)
        if part!="Detail":
            assert lib.does_asset_exist(dest+"T_FitA_"+part)
        materials["Slot_"+part] = mat
    slots = list(mesh.materials)
    for slot in slots:
        n = str(slot.get_editor_property("material_slot_name"))
        assert n in materials,n
        if reload:
            assert slot.get_editor_property("material_interface")==materials[n]
        else:
            slot.set_editor_property("material_interface",materials[n])
    if not reload:
        mesh.set_editor_property("materials",slots)
    assert len(slots)==3
