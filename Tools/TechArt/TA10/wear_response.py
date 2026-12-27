"""UE08 offscreen response test. Modify only loaded trial graphs, never save."""
import unreal as u

def apply(mesh,sign_only):
    edit=u.MaterialEditingLibrary
    for slot in mesh.materials:
        label=str(slot.get_editor_property("material_slot_name")).removeprefix("Slot_")
        if sign_only and label!="Cloth":continue
        mat=slot.get_editor_property("material_interface")
        assert "/Trials/FitA_v01/" in mat.get_path_name() and mat.get_editor_property("two_sided")
        color=edit.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
        face=edit.create_material_expression(mat,u.MaterialExpressionTwoSidedSign,-870,1650)
        normal=edit.create_material_expression(mat,u.MaterialExpressionPixelNormalWS,-870,1870)
        def expr(shader,prop,offset):
            n=edit.create_material_expression(mat,u.MaterialExpressionCustom,-440,offset)
            feeds=[("Rgb",color),("SideSign",face),("SurfN",normal)]
            ins=[]
            for key,_ in feeds:
                item=u.CustomInput()
                item.set_editor_property("input_name",key)
                ins.append(item)
            n.set_editor_property("inputs",ins)
            n.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
            n.set_editor_property("code",shader)
            for key,source in feeds:assert edit.connect_material_expressions(source,"",n,key)
            assert edit.connect_material_property(n,"",getattr(u.MaterialProperty,"MP_"+prop))
        if sign_only:
            expr("return SideSign>0 ? float3(0.6,0,0) : float3(0,0.6,0);","BASE_COLOR",1300)
        else:
            code="""
float3 c=Rgb.rgb;
float gold=smoothstep(.17,.43,c.r-c.g)*smoothstep(.04,.14,c.g-c.b);
float skin=smoothstep(.16,.45,c.r)*smoothstep(.015,.18,c.r-c.g)*(1-gold);
float cool=smoothstep(.009,.055,c.b-c.r)*(1-skin);
float back=1-smoothstep(-.36,.54,dot(SurfN,normalize(float3(-.4,-.6,.7))));
"""
            if label=="Cloth":
                fill="""float3 cloth=c*float3(.033,.084,.060)*cool;
float3 amber=float3(.038,.013,.0015)*gold*(SideSign<0 ? 1.0 : .37);
return (cloth+amber)*(.16+.84*back);"""
                rough="return lerp(.84,.76,gold).xxx;"
            elif label=="Head":
                fill="return float3(.023,.011,.006)*skin*(.3+.7*back);"
                rough="return lerp(.68,.62,cool).xxx;"
            else:
                fill="""float glint=smoothstep(.38,.72,c.g)*smoothstep(.47,.78,c.b)*smoothstep(.08,.29,c.b-c.r);
return float3(.02,.009,.005)*skin*(.3+.7*back)+float3(.012,.036,.069)*glint;"""
                rough="return lerp(.81,.67,skin).xxx;"
            expr(code+fill,"EMISSIVE_COLOR",1450)
            expr(code+rough,"ROUGHNESS",1940)
        edit.recompile_material(mat)
