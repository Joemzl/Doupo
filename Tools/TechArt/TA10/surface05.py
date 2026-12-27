"""TA10 isolated UV05 material graph. Never author anything in a live game root."""
from pathlib import Path
from hashlib import sha256
import os,json,unreal as u
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
work=Path(__file__).resolve().parents[3]/"Saved/TA10"
cl05=os.getenv("TA10_CL05")=="1"
assert __debug__ and root==work/("CL05/QYTest" if cl05 else "BWear/Wear/QYTest")
trial="/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v03/"
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
props=u.MaterialProperty
def digest(path):return sha256(path.read_bytes()).hexdigest()
def build(mat,label,images,mode):
    """The empty images variant is an explicit untextured probe, never a fallback."""
    mat.set_editor_property("two_sided",True)
    for usage in ("MATUSAGE_SKELETAL_MESH","MATUSAGE_MORPH_TARGETS"):
        edit.set_base_material_usage(mat,getattr(u.MaterialUsage,usage))
    def node(kind,x,y,**attrs):
        e=edit.create_material_expression(mat,getattr(u,"MaterialExpression"+kind),x,y)
        for k,v in attrs.items():e.set_editor_property(k,v)
        return e
    def wire(n,k,src=""):
        assert edit.connect_material_property(n,src,getattr(props,"MP_"+k)),(label,k)
    def vec(x,y,z):return u.LinearColor(x,y,z,1.)
    vertex=node("VertexColor",-1220,-280)
    side=node("TwoSidedSign",-1220,-570)
    if label=="Detail":
        wire(vertex,"BASE_COLOR")
        wire(node("Constant",-410,420,r=.71),"ROUGHNESS")
    elif images:
        for name,sampler,y in (("BaseColor","COLOR",0),("Normal","NORMAL",330),("ORM","MASKS",660)):
            tex=node("TextureSample",-1300,y,texture=images[name],sampler_type=getattr(u.MaterialSamplerType,"SAMPLERTYPE_"+sampler))
            if name=="BaseColor":wire(tex,"BASE_COLOR")
            if name=="Normal":normal=tex
            if name=="ORM":
                for pin,key in zip("RGB",("AMBIENT_OCCLUSION","ROUGHNESS","METALLIC")):wire(tex,key,pin)
    else:
        assert mode.startswith("Probe")
        albedo=vec(1.,.37,.14) if label=="Head" else vec(.055,.12,.17)
        wire(node("Constant3Vector",-840,0,constant=albedo),"BASE_COLOR")
        wire(node("Constant",-420,550,r=.68 if label=="Head" else .82),"ROUGHNESS")
        normal=node("Constant3Vector",-1280,320,constant=vec(0,0,1))
    if label=="Detail" and mode!="ProbeOff":
        # Only selected skin-colored tunic polygons. Preserve RGB and front face.
        code="return float3(0,0,(MaskA<0.5 && FaceDir<0.0)?-1.0:1.0);"
        feeds=[("MaskA",vertex,"A"),("FaceDir",side,"")]
    elif label=="Head" and mode in ("ProbeBoth","Both"):
        code="""
float3 v=Field.rgb*2.0-1.0;
float w=saturate(1.0-MaskA);
return normalize(lerp(TexN,normalize(v+float3(0,0,0.0001)),.87*w));
"""
        feeds=[("MaskA",vertex,"A"),("Field",vertex,""),("TexN",normal,"")]
    elif label=="Cloth":
        code="""
float3 up=TransformWorldVectorToTangent(Parameters.TangentToWorld,float3(0,0,1))*FaceDir;
float factor=saturate(TailR-TailG)*(1-smoothstep(0.0,0.5,dot(up,TexN)));
return normalize(TexN+factor*max(0.0,0.50-0.84*dot(up,TexN))*up);
"""
        feeds=[("TailR",vertex,"R"),("TailG",vertex,"G"),("FaceDir",side,""),("TexN",normal,"")]
    else:
        if label=="Head":wire(normal,"NORMAL")
        code=None
    if code:
        ins=[]
        for k,_,_ in feeds:
            pin=u.CustomInput()
            pin.set_editor_property("input_name",k)
            ins.append(pin)
        graph=node("Custom",-490,40,inputs=ins,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,code=code)
        for k,source,pin in feeds:assert edit.connect_material_expressions(source,pin,graph,k)
        wire(graph,"NORMAL")
    assert not edit.get_material_property_input_node(mat,props.MP_EMISSIVE_COLOR)
    edit.recompile_material(mat)

def probe(comp,mode):
    assert mode in ("ProbeOff","ProbeBack","ProbeBoth")
    for i,label in enumerate(("Head","Cloth","Detail")):
        path=trial+"SurfaceDiagnostics"
        name="M_QY_"+mode+"_"+label
        assert not lib.does_asset_exist(path+"/"+name)
        mat=tools.create_asset(name,path,u.Material,u.MaterialFactoryNew())
        build(mat,label,None,mode)
        comp.set_material(i,mat)
    u.log("SURFACE PROBE "+mode)

folder=trial.split("Trials/")[0] if cl05 else trial+"Surface05/"
mapsdir=work/"BWear/Bake05"
def setup():
    manifest=json.loads((mapsdir/"read.json").read_bytes())["sha"]
    record=root/"SurfaceMaterials.json"
    cold=record.exists()
    settings={}
    loaded={}
    for label,atlas in (("Head","Portrait"),("Cloth","Arms"),("Detail",None)):
        images={}
        if atlas:
            for kind,typ,group in (("BaseColor","TC_DEFAULT","CHARACTER"),("Normal","TC_NORMALMAP","CHARACTER_NORMAL_MAP"),("ORM","TC_MASKS","CHARACTER_SPECULAR")):
                stem=atlas+"_"+kind
                name="T_QY_05_"+stem
                path=mapsdir/(name+".png")
                sha=manifest["Maps/"+stem+".png"]
                assert digest(path)==sha
                typ=getattr(u.TextureCompressionSettings,typ)
                group=getattr(u.TextureGroup,"TEXTUREGROUP_"+group)
                if not lib.does_asset_exist(folder+name):
                    assert not cold
                    task=u.AssetImportTask()
                    task.automated=True
                    task.save=False
                    task.filename=str(path)
                    task.destination_path=folder.rstrip("/")
                    tools.import_asset_tasks([task])
                    tex,=[o for o in task.get_objects() if isinstance(o,u.Texture2D)]
                    for k,v in (("compression_settings",typ),("srgb",kind=="BaseColor"),("flip_green_channel",kind=="Normal"),("lod_group",group),("never_stream",False),("lod_bias",0)):
                        tex.set_editor_property(k,v)
                    assert lib.save_loaded_asset(tex,only_if_is_dirty=False)
                else:
                    tex=lib.load_asset(folder+name)
                assert tex.get_name()==name
                assert tex.get_editor_property("compression_settings")==typ and tex.get_editor_property("lod_group")==group
                assert tex.get_editor_property("srgb")== (kind=="BaseColor") and tex.get_editor_property("flip_green_channel")== (kind=="Normal")
                assert not tex.get_editor_property("never_stream") and tex.get_editor_property("lod_bias")==0
                images[kind]=tex
                settings[name]=dict(sha=sha,group=str(group),compression=str(typ),srgb=kind=="BaseColor",green=kind=="Normal",mips=str(tex.get_editor_property("mip_gen_settings")))
        name="M_QY_05_"+label
        if not lib.does_asset_exist(folder+name):
            assert not cold
            mat=tools.create_asset(name,folder.rstrip("/"),u.Material,u.MaterialFactoryNew())
            build(mat,label,images,"Back")
            assert lib.save_loaded_asset(mat,only_if_is_dirty=False)
        else:mat=lib.load_asset(folder+name)
        assert mat.get_editor_property("two_sided")
        assert not edit.get_material_property_input_node(mat,props.MP_EMISSIVE_COLOR)
        base=edit.get_material_property_input_node(mat,props.MP_BASE_COLOR)
        if label=="Detail":assert isinstance(base,u.MaterialExpressionVertexColor)
        else:
            assert base.get_editor_property("texture")==images["BaseColor"]
            for prop in (props.MP_METALLIC,props.MP_ROUGHNESS,props.MP_AMBIENT_OCCLUSION):
                assert edit.get_material_property_input_node(mat,prop).get_editor_property("texture")==images["ORM"]
            if cold:
                registry=u.AssetRegistryHelpers.get_asset_registry()
                deps=set(map(str,registry.get_dependencies(folder+name,u.AssetRegistryDependencyOptions(include_hard_package_references=True))))
                assert {folder+t.get_name() for t in images.values()}=={p for p in deps if p.startswith("/Game/")},deps
        loaded[name]=mat.get_path_name()
    packages={p.stem:digest(p) for p in (root/"Content"/folder[6:]).glob("*.uasset") if p.stem.startswith(("T_QY_05_","M_QY_05_"))}
    assert set(packages)==set(settings)|set(loaded)
    data=dict(materials=loaded,textures=settings,packages=packages)
    if cold:assert json.loads(record.read_bytes())==data
    else:record.write_text(json.dumps(data,indent=2))
    u.log("MATERIALS PASS cold="+str(cold))

def apply(comp,version):
    assert version in ("MoonRef","MoonA","MoonB","MoonP2","MoonCold","Auto","Full","Warm","Mip0","Mip3","Mip4","Raw","Both")
    for i,label in enumerate(("Head","Cloth","Detail")):
        origin=trial.split("Trials/")[0] if version.startswith("Moon") else folder
        src=lib.load_asset(origin+"M_QY_05_"+label)
        assert src
        if (version=="Raw" and label=="Detail") or (version=="Both" and label=="Head"):
            tmp=trial+"SurfaceDiagnostics/M_QY_05_"+version
            cached=u.find_object(None,tmp+".M_QY_05_"+version)
            if cached:
                comp.set_material(i,cached)
                continue
            mat=tools.create_asset("M_QY_05_"+version,trial+"SurfaceDiagnostics",u.Material,u.MaterialFactoryNew())
            if label=="Detail":build(mat,label,None,"ProbeOff")
            else:
                images={k:lib.load_asset(folder+"T_QY_05_Portrait_"+k) for k in ("BaseColor","Normal","ORM")}
                build(mat,label,images,"Both")
        else:mat=src
        if label!="Detail":
            for k in ("BaseColor","Normal","ORM"):
                tex=lib.load_asset(origin+"T_QY_05_"+("Portrait" if i==0 else "Arms")+"_"+k)
                sample=edit.get_material_property_input_node(mat,{"BaseColor":props.MP_BASE_COLOR,"Normal":props.MP_NORMAL,"ORM":props.MP_ROUGHNESS}[k])
                if not isinstance(sample,u.MaterialExpressionTextureSample):
                    sample,=[x for x in edit.get_inputs_for_material_expression(mat,sample) if isinstance(x,u.MaterialExpressionTextureSample) and x.get_editor_property("texture")==tex]
                assert sample.get_editor_property("texture")==tex
                if version.startswith("Mip"):
                    level=int(version[-1])
                    sample.set_editor_property("mip_value_mode",u.TextureMipValueMode.TMVM_MIP_LEVEL)
                    sample.set_editor_property("const_mip_value",level)
                    assert sample.get_editor_property("const_mip_value")==level
                else:assert sample.get_editor_property("mip_value_mode")!=u.TextureMipValueMode.TMVM_MIP_LEVEL
            if version.startswith("Mip"):edit.recompile_material(mat)
        if version in ("MoonP2","MoonCold") and label=="Cloth":
            import runpy
            runpy.run_path(str(Path(__file__).with_name("surface_p2.py")))["apply"](mat,origin)
        if version in ("MoonA","MoonB"):
            import runpy
            runpy.run_path(str(Path(__file__).with_name("surface_moon.py")))["apply"](mat,label,version)
        if version=="Warm" and label!="Cloth":
            color=edit.get_material_property_input_node(mat,props.MP_BASE_COLOR)
            live=edit.get_material_property_input_node(mat,props.MP_EMISSIVE_COLOR)
            if not live:
                glow=edit.create_material_expression(mat,u.MaterialExpressionCustom,-400,1040)
                facing=edit.create_material_expression(mat,u.MaterialExpressionPixelNormalWS,-880,1210)
                pins=[]
                for key in ("Rgb","SurfN"):
                    pin=u.CustomInput()
                    pin.set_editor_property("input_name",key)
                    pins.append(pin)
                glow.set_editor_property("inputs",pins)
                glow.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
                body="""
float3 c=Rgb.rgb;
float skin=smoothstep(.19,.52,c.r)*smoothstep(.045,.18,c.r-c.g)*smoothstep(.02,.11,c.g-c.b);
float side=1-smoothstep(-.35,.62,dot(SurfN,normalize(float3(-.4,-.6,.7))));
float3 tint=skin*float3(.023,.009,.003)*(.14+.86*side);
"""
                # Exact white only occurs on Glint and Spark inside Slot_Detail.
                if label=="Detail":body+="tint+=step(.999,min(c.r,min(c.g,c.b)))*float3(.11,.15,.18);"
                glow.set_editor_property("code",body+"return tint;")
                assert edit.connect_material_expressions(color,"",glow,"Rgb")
                assert edit.connect_material_expressions(facing,"",glow,"SurfN")
                assert edit.connect_material_property(glow,"",props.MP_EMISSIVE_COLOR)
                edit.recompile_material(mat)
        comp.set_material(i,mat)
        assert comp.get_material(i)==mat
if __name__=="__main__":setup()
