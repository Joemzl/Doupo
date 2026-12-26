"""UE 5.8 editor Python. Run in QiLab only."""
import unreal as u
from pathlib import Path

assert Path(u.Paths.get_project_file_path()).stem == 'QiLab'
lib = u.EditorAssetLibrary
folder = '/Game/Doupo/VFX/VFX01/'
template = '/Niagara/DefaultAssets/Templates/Systems/DirectionalBurstLightweight'

def set_struct(obj, key, fields):
    value = obj.get_editor_property(key)
    value.import_text('('+fields+')')
    obj.set_editor_property(key, value)

def scalar(lo, hi):
    return f'Mode=UniformRange,Min={lo},Max={hi},ChannelConstantsAndRanges=({lo},{hi})'

def vector(lo, hi):
    def vec(v):
        return '('+','.join(f'{k}={a}' for k,a in zip('XYZ',v))+')'
    return f'Mode=NonUniformRange,Min={vec(lo)},Max={vec(hi)},ChannelConstantsAndRanges=('+','.join(map(str,lo+hi))+')'

def make(name, times, count, life, size, color, velocity):
    path = folder+'NS_'+name
    system = lib.load_asset(path) if lib.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().duplicate_asset('NS_'+name,folder.rstrip('/'),u.load_asset(template))
    assert system and system.get_path_name().startswith(path+'.')
    e = u.find_object(system,'DirectionalBurst_1')
    assert e
    e.set_editor_property('bDeterministic',True)
    e.set_editor_property('FixedBounds',u.Box(min=u.Vector(-550,-550,-550),max=u.Vector(550,550,550)))
    bursts=[]
    for t in times:
        b=e.get_editor_property('SpawnInfos')[0]
        b.import_text(f'(Type=Burst,SpawnTime={t},Amount=(Mode=UniformConstant,Min={count},Max={count}),bEnabled=True)')
        bursts.append(b)
    e.set_editor_property('SpawnInfos',bursts)
    for m in e.get_editor_property('Modules'):
        key=m.get_class().get_name().split('_')[-1]
        if key in ('GravityForce','Drag','ScaleSpriteSizeBySpeed'):
            m.set_editor_property('bModuleEnabled',False)
        if key=='InitializeParticle':
            set_struct(m,'LifetimeDistribution',scalar(*life))
            set_struct(m,'SpriteSizeDistribution',vector(*size))
            c='('+','.join(f'{k}={v}' for k,v in zip('RGBA',color))+')'
            set_struct(m,'ColorDistribution',f'Mode=NonUniformConstant,Values=({c},{c}),ChannelConstantsAndRanges=('+','.join(map(str,color))+')')
        if key=='AddVelocity':
            m.set_editor_property('ConeAngle',velocity[0])
            m.set_editor_property('InnerCone',0.)
            set_struct(m,'ConeVelocityDistribution',scalar(*velocity[1:]))
    assert lib.save_loaded_asset(system,False)
    u.log(f'VFX01 {name} saved {len(bursts)*count} particles')

make('Qi',[0,.04,.08],10,(.07,.10),((3,6),(6,18)),(1.1,3.8,2.7,.72),(205,130,280))
make('Pull',[0,.005,.010],9,(.080,.093),((1.5,30),(4,85)),(.35,2.2,1.9,.64),(8,4100,4350))
make('Impact',[0],48,(.10,.21),((2,10),(6,36)),(7,2.7,.52,.94),(360,280,820))

# Private unlit filament on a unit cylinder, separate from Niagara streaks.
if not lib.does_asset_exist(folder+'M_PullThread'):
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_PullThread',folder.rstrip('/'),u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
    edit=u.MaterialEditingLibrary
    rgb=edit.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-300,0)
    rgb.set_editor_property('constant',u.LinearColor(.12,2.6,2.1,1))
    assert edit.connect_material_property(rgb,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
