"""Trial-only cool grazing response and a masked fill for the gold sash."""
import unreal as u

def make(A,B,label):
    name="M_QY_Dusk_"+label
    lib=u.EditorAssetLibrary
    if lib.does_asset_exist(B+name):
        return lib.load_asset(B+name)
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset(name,B.rstrip("/"),u.Material,u.MaterialFactoryNew())
    mat.set_editor_property("two_sided",True)
    edit=u.MaterialEditingLibrary
    for use in (u.MaterialUsage.MATUSAGE_SKELETAL_MESH,u.MaterialUsage.MATUSAGE_MORPH_TARGETS):
        edit.set_material_usage(mat,use)
    def node(kind,x,y,**options):
        obj=edit.create_material_expression(mat,getattr(u,"MaterialExpression"+kind),x,y)
        for k,v in options.items():obj.set_editor_property(k,v)
        return obj
    def connect(a,b,key,output=""):
        assert edit.connect_material_expressions(a,output,b,key)
    def prop(a,k):
        assert edit.connect_material_property(a,"",getattr(u.MaterialProperty,"MP_"+k))
    color=node("TextureSample",-1400,0,texture=lib.load_asset(A+"T_FitA_"+label))
    if label=="Cloth":
        bright=node("Multiply",-800,0)
        connect(color,bright,"A")
        connect(node("Constant3Vector",-1130,-420,constant=u.LinearColor(1.07,1.16,1.19,1)),bright,"B")
        prop(bright,"BASE_COLOR")
    else:
        prop(color,"BASE_COLOR")
    prop(node("Constant",-250,240,r=.81),"ROUGHNESS")
    prop(node("Constant",-250,130,r=.22),"SPECULAR")
    edge=node("Fresnel",-1200,780,exponent=3.5,base_reflect_fraction=0.)
    rim=node("Multiply",-810,770)
    connect(edge,rim,"A")
    connect(node("Constant3Vector",-1170,1040,constant=u.LinearColor(.038,.098,.17,1)),rim,"B")
    result=rim
    if label=="Cloth":
        # Warm contribution scales with R-G, so the white hem and skin details do not glow.
        diff=node("Subtract",-1080,250)
        connect(color,diff,"A","R")
        connect(color,diff,"B","G")
        mask=node("Saturate",-850,250)
        connect(diff,mask,"")
        gold=node("Multiply",-610,270)
        connect(mask,gold,"A")
        connect(node("Constant3Vector",-850,440,constant=u.LinearColor(.34,.132,.009,1)),gold,"B")
        low=node("Multiply",-820,-230)
        connect(color,low,"A")
        connect(node("Constant3Vector",-1170,-260,constant=u.LinearColor(.16,.24,.26,1)),low,"B")
        add=node("Add",-400,550)
        connect(gold,add,"A")
        connect(low,add,"B")
        result=node("Add",-180,660)
        connect(rim,result,"A")
        connect(add,result,"B")
    prop(result,"EMISSIVE_COLOR")
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,only_if_is_dirty=False)
    return mat
