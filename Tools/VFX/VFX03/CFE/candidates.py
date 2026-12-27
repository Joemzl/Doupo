"""Offline-prepared variants for one isolated UE 5.8 comparison, never a release step."""
from pathlib import Path
import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert root.name == 'Preview' and root.parent.name == 'VFX03'
assert Path(u.Paths.get_project_file_path()).stem == 'VFX03Lab'
src = '/Game/Doupo/FX/VFX03/'
dst = '/Game/VFX03AB/CFE/'
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary
names = ['NS_PunchFacing', 'NS_PunchSplit', 'NS_StepDust', 'M_PunchSplit', 'M_StepDust']
if any(lib.does_asset_exist(dst+n) for n in names):
    raise RuntimeError('Existing trial. Use a fresh lab copy or a new trial directory.')

# Preserve ParticleColor.r as the 1 -> 0 lifetime driver; no texture or new renderer.
common = """
float2 p = coords*2.-1.;
float t = saturate(1.-life.r);
float x = abs(p.x);
"""
punch = common + """
// Keep the contact open. Two broken arcs clear the knuckle rather than adding a white core.
float r = length(p);
float ease = t*(2.-t);
float radius = .49 + .29*ease + .04*p.x;
float cut = smoothstep(.09,.42,abs(p.y+.22*p.x))*(1.-smoothstep(.43,.7,x));
float arc = (1.-smoothstep(.005,.065,abs(r-radius)))*cut;
float crest = (1.-smoothstep(.005,.034,abs(r-radius-.115)))*smoothstep(.26,.51,abs(p.y)-.6*x);
float side = 1.-smoothstep(.012,.04,abs(x-.27*abs(p.y)-.085));
float shard = side*smoothstep(.48,.64,r)*(1.-smoothstep(.72,.94,r));
float ink = saturate(arc+.51*crest+.68*shard)*(1.-smoothstep(.19,1.,t));
return float3(1.90,1.102,.3724)*ink;
"""
step = common + """
// Break the old thin ring into low tufts at the edges of the same 68 cm sprite.
float spread = .50+.27*t+.045*p.x;
float v = p.y+.045+.045*t;
float2 q = float2((x-spread)*3.25, (v+.046*sin(15.*p.x+2.*t))*7.8);
float air = 1.-smoothstep(.09,1.,dot(q,q));
float grit = 1.-smoothstep(.012,.034,abs(v-.015-.07*(x-spread)));
float edge = smoothstep(.29,.52,x)*(1.-smoothstep(.75,.97,x));
float density = (.45*air+.51*grit)*edge*(1.-smoothstep(.12,.96,t));
return float3(.37,.49,.54)*density;
"""

def stroke(name, code):
    mat = u.AssetToolsHelpers.get_asset_tools().create_asset(
        name, dst.rstrip('/'), u.Material, u.MaterialFactoryNew())
    assert mat and mat.get_path_name() == dst+name+'.'+name
    mat.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property('blend_mode', u.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property('two_sided', True)
    mat.set_editor_property('used_with_niagara_sprites', True)
    node = edit.create_material_expression(mat, u.MaterialExpressionCustom, -430, 0)
    node.set_editor_property('code', code)
    node.set_editor_property('output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
    pins = []
    for key in ['coords','life']:
        pin = u.CustomInput()
        pin.set_editor_property('input_name', key)
        pins.append(pin)
    node.set_editor_property('inputs', pins)
    for key, kind, y in [('coords',u.MaterialExpressionTextureCoordinate,-130),
                         ('life',u.MaterialExpressionParticleColor,120)]:
        port = edit.create_material_expression(mat, kind, -850, y)
        assert edit.connect_material_expressions(port,'',node,key)
    assert edit.connect_material_property(node,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
    return mat

def variant(source, name, material=None):
    obj = lib.duplicate_asset(src+source,dst+name)
    assert obj and obj.get_path_name() == dst+name+'.'+name
    emitter = u.find_object(obj,'DirectionalBurst_1')
    renderer, = emitter.get_editor_property('RendererProperties')
    assert renderer.get_path_name().startswith(dst+name+'.')
    if source == 'NS_Punch':
        renderer.set_editor_property('Alignment',u.NiagaraSpriteAlignment.UNALIGNED)
        renderer.set_editor_property('FacingMode',u.NiagaraSpriteFacingMode.FACE_CAMERA)
    if material:
        renderer.set_editor_property('Material',material)
    assert lib.save_loaded_asset(obj,False)

variant('NS_Punch','NS_PunchFacing')
variant('NS_Punch','NS_PunchSplit',stroke('M_PunchSplit',punch))
variant('NS_Step','NS_StepDust',stroke('M_StepDust',step))
u.log('VFX03 CFE isolated variants saved')
