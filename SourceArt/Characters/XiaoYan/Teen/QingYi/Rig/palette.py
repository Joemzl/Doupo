"""Build M_QY_Palette in the R2 scratch copy only. No changes to the rig or skeleton."""
from pathlib import Path
import unreal as u

here = Path(__file__).resolve().parent
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert project == here.parents[5] / 'Saved' / 'MaterialR2'
mat = u.load_asset('/Game/Doupo/Characters/XiaoYan/Teen/QingYi/M_QY_Palette')
ed = u.MaterialEditingLibrary
ed.delete_all_material_expressions(mat)
prop = u.MaterialProperty


def node(kind,x,y):
    return ed.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)


def connect(src,dst,port):
    assert ed.connect_material_expressions(src,"",dst,port),port


def output(src,attr):
    assert ed.connect_material_property(src,"",attr)


def constant(val,x,y):
    expr=node("Constant",x,y)
    expr.set_editor_property("r",val)
    return expr


p=node("PreSkinnedPosition",-1120,-220)
it=node("VertexInterpolator",-865,-220)
connect(p,it,"")
inputs=dict(P=it, C0=node("VertexColor",-810,-60),
            Nrm=node("PixelNormalWS",-810,120), Eye=node("CameraVectorWS",-810,235))
custom=node("Custom",-475,-100)
custom.set_editor_property("description","QY painted folds and moon facets")
custom.set_editor_property("code",(here/"QY.ush").read_text(encoding="utf8"))
custom.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
ports=[]
for name in inputs:
    port=u.CustomInput()
    port.set_editor_property("input_name",name)
    ports.append(port)
custom.set_editor_property("inputs",ports)
for k,v in inputs.items():
    connect(v,custom,k)
# A soft cool bounce for the unlit side of the moonlit set, without boosting the key.
fill=node("Custom",-254,310)
fill.set_editor_property("description","Moon shadow fill")
fill.set_editor_property("output_type",u.CustomMaterialOutputType.CMOT_FLOAT3)
bounce=[]
for name in ("Paint","Nor","Pigment"):
    port=u.CustomInput()
    port.set_editor_property("input_name",name)
    bounce.append(port)
fill.set_editor_property("inputs",bounce)
fill.set_editor_property("code","""
float shade=1-smoothstep(-.34,.76,dot(normalize(Nor),float3(.39,-.576,.72)));
float bright=smoothstep(.34,.76,Pigment.r);
float3 reflectance=lerp(float3(.73,.89,1),float3(1,.95,.94),bright);
float k=lerp(.053,.156,bright)+shade*lerp(.171,.166,bright);
return Paint*reflectance*k;
""")
connect(custom,fill,"Paint")
connect(inputs["Nrm"],fill,"Nor")
connect(inputs["C0"],fill,"Pigment")
output(fill,prop.MP_EMISSIVE_COLOR)
output(custom,prop.MP_BASE_COLOR)
output(constant(.82,-240,100),prop.MP_ROUGHNESS)
output(constant(.09,-240,200),prop.MP_SPECULAR)
ed.recompile_material(mat)
assert u.EditorAssetLibrary.save_loaded_asset(mat,only_if_is_dirty=False)
u.log("QY PALETTE SAVED")
