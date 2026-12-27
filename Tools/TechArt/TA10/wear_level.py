"""UE08 temporary texture level comparisons. Keep test materials unchanged on disk."""
import unreal as u
from pathlib import Path
import os

def select(mesh):
    edit=u.MaterialEditingLibrary
    level=os.environ["TA10_LEVEL"]
    count=0
    for slot in mesh.materials:
        mat=slot.get_editor_property("material_interface")
        if "M_QY_Bake03_" not in mat.get_name():continue
        count+=1
        for key in ("BASE_COLOR","NORMAL","ROUGHNESS"):
            node=edit.get_material_property_input_node(mat,getattr(u.MaterialProperty,"MP_"+key))
            assert isinstance(node,u.MaterialExpressionTextureSample)
            tex=node.get_editor_property("texture")
            assert tex.get_name().startswith("T_QY_B03_")
            u.log("ZONE_TEXTURE "+str((tex.get_name(),tex.blueprint_get_built_texture_size(),tex.blueprint_get_memory_size())))
            if level=="Auto":continue
            node.set_editor_property("mip_value_mode",u.TextureMipValueMode.TMVM_MIP_LEVEL)
            node.set_editor_property("const_mip_value",int(level))
            assert node.get_editor_property("const_mip_value")==int(level)
        if level!="Auto":edit.recompile_material(mat)
    assert count==2
    u.SystemLibrary.execute_console_command(None,"ListTextures")
