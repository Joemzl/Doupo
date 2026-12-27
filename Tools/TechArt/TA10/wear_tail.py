"""Isolated left-tail directional response sweep, no emissive input or level edits."""
import unreal as u
import os

def sweep(mesh,shot):
    slot,=[s for s in mesh.materials if str(s.get_editor_property("material_slot_name"))=="Slot_Arms"]
    mat=slot.get_editor_property("material_interface")
    assert mat.get_name()=="M_QY_Bake03_Arms"
    edit=u.MaterialEditingLibrary
    props=u.MaterialProperty
    assert not edit.get_material_property_input_node(mat,props.MP_EMISSIVE_COLOR)
    norm=edit.get_material_property_input_node(mat,props.MP_NORMAL)
    base=edit.get_material_property_input_node(mat,props.MP_BASE_COLOR)
    mask=edit.create_material_expression(mat,u.MaterialExpressionVertexColor,-940,1280)
    sign=edit.create_material_expression(mat,u.MaterialExpressionTwoSidedSign,-940,1510)
    def custom(code,inputs,y):
        node=edit.create_material_expression(mat,u.MaterialExpressionCustom,-450,y)
        pins=[]
        for k,_,_ in inputs:
            item=u.CustomInput()
            item.set_editor_property("input_name",k)
            pins.append(item)
        node.set_editor_property("inputs",pins)
        node.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
        node.set_editor_property("code",code)
        for k,obj,pin in inputs:assert edit.connect_material_expressions(obj,pin,node,k)
        return node
    feeds=[("TailR",mask,"R"),("TailG",mask,"G"),("FaceDir",sign,"")]
    split=custom("return TailR-TailG>.5 ? (FaceDir>0?float3(.6,0,0):float3(0,.6,0)):float3(0,0,0);",feeds,1570)
    assert edit.connect_material_property(split,"",props.MP_BASE_COLOR)
    edit.recompile_material(mat)
    shot("Sign",True,"SCS_BASE_COLOR")
    assert edit.connect_material_property(base,"",props.MP_BASE_COLOR)
    # Feed a limited fraction of the cloth's up-facing normal to the dark panel.
    # Keep a continuous directional response for both sides and preserve texture detail.
    node=custom("return TexN;",feeds+[("TexN",norm,"")],1250)
    assert edit.connect_material_property(node,"",props.MP_NORMAL)
    curve=os.getenv("TA10_CURVE")=="1"
    for strength in ((.42,.5,.58) if curve else (.46,.52,.58,.64,.70)):
        code="""
float3 up=TransformWorldVectorToTangent(Parameters.TangentToWorld,float3(0,0,1))*FaceDir;
float factor=saturate(TailR-TailG)*(1-smoothstep(0.0,0.5,dot(up,TexN)));
return normalize(TexN+factor*STRENGTH*up);
"""
        if curve:
            code=code.replace("factor*STRENGTH","factor*max(0.0,STRENGTH-0.84*dot(up,TexN))")
        node.set_editor_property("code",code.replace("STRENGTH",str(strength)))
        edit.recompile_material(mat)
        label=str(round(strength*100))
        shot("Tail"+label,True)
        shot("Base"+label)
        shot("Front"+label,True)
        shot("Normals"+label,True,"SCS_NORMAL")
        if curve and strength==.5:
            for mip in (3,4,0):
                for sample in (base,norm,edit.get_material_property_input_node(mat,props.MP_ROUGHNESS)):
                    sample.set_editor_property("const_mip_value",mip)
                edit.recompile_material(mat)
                shot("PlayerMip"+str(mip))
                shot("BackMip"+str(mip),True)
    assert edit.connect_material_property(norm,"",props.MP_NORMAL)
    edit.recompile_material(mat)
    shot("Restored",True)
