"""Author the four compatible entries and private sprite materials in MoonLab."""
import unreal as u
from pathlib import Path

assert Path(u.Paths.get_project_file_path()).stem == 'MoonLab'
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

def stroke(key):
    mat=material('M_'+key+'Stroke',True)
    uv=node(mat,'TextureCoordinate',-860,-250)
    age=node(mat,'ParticleRelativeTime',-860,-40)
    rgb=node(mat,'ParticleColor',-860,110)
    # Sprite UV, aligned to velocity. Different silhouettes survive desaturation.
    common="""
float2 p=uv0*2-1;
float fade=1-smoothstep(.53,1,life);
float y=p.y;
"""
    masks={
    'Qi': """
float x=p.x-0.42*(1-y*y);
float w=saturate(1-abs(y))*.52;
float core=1-smoothstep(.01,.08+w,abs(x));
float halo=saturate(1-length(p));
return ink*core*fade*smoothstep(0,.18,life)+ink*halo*.24*fade;
""",
    'Pull': """
float w=.13+.66*pow(saturate(.5-.5*y),2);
float streak=(1-smoothstep(0,w,abs(p.x)))*(1-smoothstep(.65,1,abs(y)));
return ink*streak*fade;
""",
    'Impact': """
float x=abs(p.x+.09*y*y);
float cut=1-smoothstep(.70,1,abs(y)+x*.86);
float hot=saturate(1-x*3.4);
return (ink*(.55+hot)+float3(.35,.25,.12)*hot)*cut*fade;
"""}
    shader(mat,common+masks[key],dict(uv0=uv,life=age,ink=rgb),u.MaterialProperty.MP_EMISSIVE_COLOR)
    if key=='Qi':
        direction=node(mat,'ParticleDirection',-860,400)
        shader(mat,'return velocityDir*(24*life-28*(1-life)*(1-life));',dict(velocityDir=direction,life=age),u.MaterialProperty.MP_WORLD_POSITION_OFFSET,330)
    save(mat)
    return mat

thread=material('M_PullThread',False)
shader(thread,"""
float rim=abs(dot(N,V));
return lerp(float3(.018,.32,.24),float3(.21,1.58,.91),smoothstep(.1,.98,rim));
""",dict(N=node(thread,'PixelNormalWS',-860,0),V=node(thread,'CameraVectorWS',-860,200)),u.MaterialProperty.MP_EMISSIVE_COLOR)
save(thread)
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
    system = u.load_asset(path)
    assert system and system.get_path_name().startswith(path+'.')
    e = u.find_object(system,'DirectionalBurst_1')
    assert e
    e.get_editor_property('RendererProperties')[0].set_editor_property('Material',stroke(name))
    radius={'Qi':72,'Impact':216,'Pull':550}[name]
    e.set_editor_property('bDeterministic',True)
    e.set_editor_property('FixedBounds',u.Box(min=u.Vector(-radius,-radius,-radius),max=u.Vector(radius,radius,radius)))
    bursts=[]
    for t in times:
        b=e.get_editor_property('SpawnInfos')[0]
        b.import_text(f'(Type=Burst,SpawnTime={t},Amount=(Mode=UniformConstant,Min={count},Max={count}),bEnabled=True)')
        bursts.append(b)
    e.set_editor_property('SpawnInfos',bursts)
    for m in e.get_editor_property('Modules'):
        key=m.get_class().get_name().split('_')[-1]
        if key in ('ScaleColor','GravityForce','Drag','ScaleSpriteSizeBySpeed'):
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
    u.log(f'VFX02 {name} saved {len(bursts)*count} particles')


make('Qi',[0,.03,.06],8,(.119,.12),((3,9),(8,19)),(.19,2.25,.92,1),(350,198,202))
make('Pull',[0,.005,.010],7,(.080,.093),((3,48),(6,94)),(.09,1.62,.72,1),(10,4010,4520))
make('Impact',[0,.012],17,(.119,.198),((2.0,10),(5.5,32)),(2.65,.99,.158,1),(345,260,780))
