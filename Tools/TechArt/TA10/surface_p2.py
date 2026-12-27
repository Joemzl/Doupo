"""CL05 P2. Only edit the copied Cloth package in the offline render fixture."""
from pathlib import Path
from hashlib import sha256
import json,os
import unreal as u
def apply(mat,origin):
    root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    work=Path(__file__).resolve().parents[3]/"Saved/TA10"
    assert __debug__ and root==work/"BWear/Wear/QYTest"
    name="M_QY_05_Cloth"
    assert origin=="/Game/Doupo/Characters/XiaoYan/Teen/QingYi/" and mat.get_path_name()==origin+name+"."+name
    disk=root/"Content"/origin[6:]/(name+".uasset")
    old=json.loads((work/"CL05/CL05.json").read_bytes())["surface_packages"][name]
    edit=u.MaterialEditingLibrary
    props=u.MaterialProperty
    graph=edit.get_material_property_input_node(mat,props.MP_NORMAL)
    assert isinstance(graph,u.MaterialExpressionCustom)
    assert not edit.get_material_property_input_node(mat,props.MP_EMISSIVE_COLOR)
    code="""
// TA10 P2. Vertex interpolator gives undeformed local centimetres.
float3 up=TransformWorldVectorToTangent(Parameters.TangentToWorld,float3(0,0,1))*FaceDir;
float nz=dot(up,TexN);
float tail=saturate(TailR-TailG);
float baseline=tail*(1-smoothstep(0.0,0.5,nz))*max(0.0,0.50-0.84*nz);
float3 ref=normalize(TexN+baseline*up);
float gold=smoothstep(.025,.16,Dye.r-Dye.b)*(1-smoothstep(.20,.55,Dye.b));
float ribbon=tail*gold*(1-smoothstep(.46,.66,dot(ref,up)));
float rear=smoothstep(1.,6.,-Rest.x)*(1.-smoothstep(14.,21.,abs(Rest.y)));
float fold=rear*smoothstep(99.,106.,Rest.z)*(1.-smoothstep(116.,125.,Rest.z));
float blue=smoothstep(.25,.65,(Dye.g-Dye.r)/(Dye.g+.001))*(1.-smoothstep(.13,.34,Dye.g));
float waist=(1.-tail)*blue*fold*(1.-smoothstep(-.16,.13,nz));
return normalize(TexN+(baseline+.19*ribbon+.098*waist)*up);
"""
    if "TA10 P2" not in graph.get_editor_property("code"):
        assert os.getenv("TA10_P2_WRITE")=="1" and sha256(disk.read_bytes()).hexdigest()==old
        rest=edit.create_material_expression(mat,u.MaterialExpressionPreSkinnedPosition,-1620,860)
        interp=edit.create_material_expression(mat,u.MaterialExpressionVertexInterpolator,-1150,860)
        assert edit.connect_material_expressions(rest,"",interp,"")
        dye=edit.get_material_property_input_node(mat,props.MP_BASE_COLOR)
        assert isinstance(dye,u.MaterialExpressionTextureSample)
        args=list(graph.get_editor_property("inputs"))
        assert len(args)==4
        for key in ("Rest","Dye"):
            pin=u.CustomInput()
            pin.set_editor_property("input_name",key)
            args.append(pin)
        graph.set_editor_property("inputs",args)
        graph.set_editor_property("code",code)
        for key,node in (("Rest",interp),("Dye",dye)):
            assert edit.connect_material_expressions(node,"",graph,key)
        edit.recompile_material(mat)
        assert u.EditorAssetLibrary.save_loaded_asset(mat,only_if_is_dirty=False)
    assert code.strip()==graph.get_editor_property("code").strip()
    assert len(graph.get_editor_property("inputs"))==6
    if os.getenv("TA10_P2_WRITE")!="1":
        registry=u.AssetRegistryHelpers.get_asset_registry()
        deps=set(map(str,registry.get_dependencies(origin+name,u.AssetRegistryDependencyOptions(include_hard_package_references=True))))
        assert {p for p in deps if p.startswith("/Game/")}=={origin+"T_QY_05_Arms_"+k for k in ("BaseColor","Normal","ORM")}
    u.log("P2 CLOTH "+sha256(disk.read_bytes()).hexdigest())
