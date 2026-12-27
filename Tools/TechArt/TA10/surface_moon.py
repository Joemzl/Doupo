"""Transient UE08 moonlit A/B. Vertex data, textures, camera and lighting stay fixed."""
import unreal as u
def apply(mat,label,version):
    edit=u.MaterialEditingLibrary
    props=u.MaterialProperty
    if label=="Detail":return
    color=edit.get_material_property_input_node(mat,props.MP_BASE_COLOR)
    if isinstance(color,u.MaterialExpressionCustom):
        color,=[n for n in edit.get_inputs_for_material_expression(mat,color) if isinstance(n,u.MaterialExpressionTextureSample)]
    assert isinstance(color,u.MaterialExpressionTextureSample)
    def expr(body,pins,y):
        node=edit.create_material_expression(mat,u.MaterialExpressionCustom,-430,y)
        args=[]
        for name,_,_ in pins:
            item=u.CustomInput()
            item.set_editor_property("input_name",name)
            args.append(item)
        node.set_editor_property("inputs",args)
        node.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
        node.set_editor_property("code",body)
        for name,source,pin in pins:assert edit.connect_material_expressions(source,pin,node,name)
        return node
    low=version=="MoonA"
    face=edit.create_material_expression(mat,u.MaterialExpressionPixelNormalWS,-1080,1120)
    cam=edit.create_material_expression(mat,u.MaterialExpressionCameraVectorWS,-1080,1300)
    mask=edit.create_material_expression(mat,u.MaterialExpressionVertexColor,-1080,1490)
    base=[("Raw",color,""),("TailR",mask,"R"),("TailG",mask,"G")]
    # Use a narrow chroma range. White trim, gold, neutral shadows, skin and sclera stay unchanged.
    common="""
float3 c=max(Raw.rgb,0);
float hi=max(c.b,c.g);
float sat=saturate((hi-c.r)/(hi+.001));
float dark=1-smoothstep(.155,.43,hi);
float cool=smoothstep(.20,.56,sat)*dark*smoothstep(.0004,.004,hi);
"""
    if label=="Cloth":
        common+="""
cool*=1-saturate(TailR-TailG);
float3 balanced=float3(c.r*1.10,c.g*1.075,c.b*.92);
float3 tint=float3(.0022,.0082,.0102);
"""
    else:
        common+="""
cool*=smoothstep(.001,.021,c.b-c.g*.68);
float3 balanced=lerp(c,float3(c.b*.22,c.b*.43,c.b*.55),.36);
float3 tint=float3(.0011,.0029,.0055);
"""
    adj=expr(common+"return lerp(c,balanced,cool);",base,0)
    assert edit.connect_material_property(adj,"",props.MP_BASE_COLOR)
    # Transient shadow lift on the selected dark blue fibers only. No global exposure or normal edit.
    body=common+"""
float edge=pow(1.0-saturate(abs(dot(ViewDir,SurfN))),3.5);
float shade=1-smoothstep(-.45,.50,dot(SurfN,normalize(float3(-.4,-.6,.7))));
float folds=saturate(pow(hi,.5)*3.4);
return cool*tint*(.38+.62*folds)*(.1+.9*shade)*(.80+.55*edge)*GAIN;
"""
    add=expr(body.replace("GAIN","1.0" if low else "2.1"),base+[("ViewDir",cam,""),("SurfN",face,"")],1630)
    assert edit.connect_material_property(add,"",props.MP_EMISSIVE_COLOR)
    edit.recompile_material(mat)
