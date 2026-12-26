"""Author the pull comparison in R7Lab."""
import unreal as u
from pathlib import Path

assert Path(u.Paths.get_project_file_path()).stem == 'R7Lab'
lib = u.EditorAssetLibrary
folder = '/Game/Doupo/VFX/VFX01/'
edit = u.MaterialEditingLibrary
tools = u.AssetToolsHelpers.get_asset_tools()

def material(name, sprite):
    path = folder+name
    mat = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name,folder.rstrip('/'),u.Material,u.MaterialFactoryNew())
    assert mat and mat.get_path_name().startswith(path+'.')
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    if sprite:
        mat.set_editor_property('blend_mode',u.BlendMode.BLEND_ADDITIVE)
        mat.set_editor_property('two_sided',True)
        mat.set_editor_property('used_with_niagara_sprites',True)
    return mat

def node(mat,kind,x,y):
    return edit.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)

def shader(mat,code,pins,prop,y=0):
    n=node(mat,'Custom',-420,y)
    inputs=[]
    for key,src in pins.items():
        pin=u.CustomInput()
        pin.set_editor_property('input_name',key)
        inputs.append(pin)
    n.set_editor_property('inputs',inputs)
    n.set_editor_property('code',code)
    n.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    for key,src in pins.items():
        assert edit.connect_material_expressions(src,'',n,key),key
    assert edit.connect_material_property(n,'',prop)

def save(mat):
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)


emissive=u.MaterialProperty.MP_EMISSIVE_COLOR
def plane_material(name):
    mat=material(name,False)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property('two_sided',True)
    return mat

def helix():
    mat=plane_material('M_Baseline')
    interp=node(mat,'LocalPosition',-875,0)
    shader(mat,"""
float s=saturate(pos0.z*.01+.5);
float2 xy=pos0.xy*.02;
float a=atan2(xy.y,xy.x+.00001);
float theta=a-16.*s-clock0*24.;
float ends=smoothstep(.0,.065,s)*(1.-smoothstep(.94,1.,s));
float thickness=.035+.045*s;
float strand=1.-smoothstep(.002,thickness,1.-cos(theta));
float strandB=1.-smoothstep(.002,.045,1.+cos(theta+.33));
float glow=.16*pow(saturate(cos(theta)),4.)+.045;
return float3(.12,2.25,1.48)*(strand+.56*strandB+glow)*ends;
""",dict(pos0=interp,clock0=node(mat,'Time',-870,260)),emissive)
    save(mat)

def airflow():
    mat=plane_material('M_PullThread')
    interp=node(mat,'LocalPosition',-875,0)
    # At 0.36 XY scale the cylinder radius is 18 cm. Keep caps planar.
    shader(mat,"""
float s=saturate(pos0.z*.01+.5);
return (norm0-axis0*dot(norm0,axis0))*(-14.5*(1.-s));
""",dict(pos0=interp,norm0=node(mat,'VertexNormalWS',-875,510),
         axis0=node(mat,'ObjectOrientation',-875,690)),u.MaterialProperty.MP_WORLD_POSITION_OFFSET,480)
    shader(mat,"""
float s=saturate(pos0.z*.01+.5);
float2 v=normalize(pos0.xy+float2(.0001,0));
float ends=smoothstep(.0,.045,s)*(1.-smoothstep(.85,1.,s));
float bend=.92*sin(4.2*s+.52*sin(clock0*11.))+.65*s+.22*sin(10.*s+clock0*16.);
float3 a=float3(bend,2.32-.67*sin(5.*s+.7),4.36+.81*cos(4.7*s));
float3 d=1.-(v.x*cos(a)+v.y*sin(a));
float3 core=1.-smoothstep(.001,float3(.052,.028,.019)*(1.2-.68*s),d);
float3 glow=1.-smoothstep(.01,.52,d);
// Increasing time moves each sharp leading edge toward s=0. Trails point back to the target.
float3 h=frac(s*float3(.89,1.19,1.45)+clock0*float3(4.8,6.9,7.4)+float3(0,.38,.73));
float3 streak=smoothstep(0.,.045,h)*(1.-smoothstep(.047,float3(.63,.45,.29),h));
float3 energy=float3(.63,.32,.18)+streak*float3(.53,.57,.78);
float ink=dot(energy,core+.095*glow);
float3 tint=lerp(float3(.26,1.75,1.32),float3(.04,1.05,.87),s);
return ends*(ink*tint+float3(.009,.075,.052)*pow(1.-s,6.));
""",dict(pos0=interp,clock0=node(mat,'Time',-870,260)),emissive)
    save(mat)

helix()
airflow()
u.log('VFX02 airflow built')
