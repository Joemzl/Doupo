"""UE 5.8 commandlet. Based on 709ebc1 VFX02 R2 and R7, isolated preview only."""
import unreal as u
from pathlib import Path

assert Path(u.Paths.get_project_file_path()).stem == 'VFX03Lab'
lib = u.EditorAssetLibrary
seed = '/Game/Doupo/VFX/VFX01/'
folder = '/Game/Doupo/FX/VFX03/'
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

def floor_wave():
    mat=plane_material('M_GroundWave')
    phase=node(mat,'ScalarParameter',-910,150)
    phase.set_editor_property('parameter_name','Phase')
    shader(mat,"""
float2 p=uv0*2.-1.;
float r=length(p);
float a=atan2(p.y,p.x+.001);
float t=saturate(alpha0);
float outer=.35+.57*(1.-pow(1.-t,2.));
float grain=sin(a*12.+.55*sin(8.*a)+t*5.)*.006;
float cap=.65+.35*sin(7.*a+.3*cos(9.*a)+t*5.);
float d=abs(r-outer+grain);
float v=(1.-smoothstep(.005,.017+.021*cap,d))*cap;
v+=.44*(1.-smoothstep(.001,.013,abs(r-.85*outer-2.*grain)))*smoothstep(-.2,.8,cos(5.*a-t*8.));
v+=.24*pow(saturate(1.-d/.13),2.);
return float3(2.3,1.04,.21)*v*(1.-smoothstep(.2,1.,t));
""",dict(uv0=node(mat,'TextureCoordinate',-910,-50),alpha0=phase),emissive)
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


def strike(key,heavy):
    mat=material('M_'+key+'Stroke',True)
    shader(mat,('float heavy=1.;' if heavy else 'float heavy=0.;')+"""
float2 p=uv0*2.-1.;
float t=saturate(1.-life.r);
float rise=1.-(1.-t)*(1.-t);
float r=length(p);
float a=atan2(p.y,p.x+.0001);
float g=saturate(1.-smoothstep(.35,1.,t));
// A negative radial velocity before release tightens the heavy strike.
float snap=smoothstep(0.,.115,t);
float open=smoothstep(.09,.65,t);
float arcR=lerp(.32+.50*rise,.43-.17*snap+.57*open,heavy);
float rip=.009*sin(7.*a+4.*rise)+.004*cos(15.*a);
float arcD=abs(r-arcR-rip);
float cut=smoothstep(-.65,.45,cos(a*2.+3.8*rise+.65));
float arc=(1.-smoothstep(.004,.017+.034*cut,arcD))*cut;
float echo=abs(r-arcR*.85+.015*sin(4.*a));
arc+=.65*(1.-smoothstep(.002,.017,echo))*smoothstep(.04,.88,cos(a*3.-rise));
arc+=heavy*(.26+.52*cut)*(1.-smoothstep(.005,.022,abs(r-arcR*1.13)));
float spokes=0.;
[unroll] for(int k=0;k<2;k++){
    float n=(k==0 ? 9.:13.);
    float j=(a+.43*k)*n/6.2831853;
    float id=floor(j+.5);
    float f=frac(sin(id*47.11+4.76*k)*431.3);
    float v=(frac(j+.5)-.5)*6.2831853/n+(.5-f)*.18;
    float dist=abs(v)*r;
    float tip=(.43+.30*f+.21*rise)*(1.-.17*k);
    float tail=(.10+.31*f+.31*rise)*(1.-.17*k);
    float h=saturate((r-tail)/max(.01,tip-tail));
    float w=(.012+.018*f)*(1.-h)*(.6+.4*heavy);
    float strand=(1.-smoothstep(.0,w+.003,dist))*smoothstep(tail-.028,tail+.025,r)*(1.-smoothstep(tip-.02,tip,r));
    spokes+=strand*(k==0?1.:.34+heavy*.55);
}
float center=1.-smoothstep(.0,.115+.055*heavy,r);
float aura=pow(saturate(1.-r/(arcR+.05)),3.);
float flares=pow(saturate(1.-r/.34),2.)*pow(abs(sin(a*3.+.64)),6.);
float3 gold=lerp(float3(2.5,1.45,.49),float3(3.4,1.12,.125),heavy);
float3 light=gold*(arc+spokes*1.44+(.27+heavy*.26)*aura+1.05*flares);
light+=float3(1.85,1.1,.54)*center*(1.-smoothstep(0.,.55,t));
return light*g*smoothstep(.036,.14,r)*(.76+.16*heavy);
""",dict(uv0=node(mat,'TextureCoordinate',-860,-250),life=node(mat,'ParticleColor',-860,0)),emissive)
    save(mat)

def accent(name):
    # Derived from the one-sprite Punch renderer. Red is the existing 1 -> 0 lifetime curve.
    mat=material('M_'+name+'Stroke',True)
    palm="""
float r=length(p);
float a=atan2(p.y,p.x+.00001);
float d=abs(r-(.78-.47*t+.03*sin(3.*a+t*2.)));
float cut=smoothstep(-.08,.84,cos(a*2.+.8+t*.58));
float rim=1.-smoothstep(.01,.078,d);
return float3(.16,1.43,.92)*cut*(rim+.2*(1.-smoothstep(.01,.19,d)))*fade;
"""
    foot="""
// Low broken dust wisps. The contact stays fixed, with air above the sole.
float2 q=float2(p.x,p.y*4.);
float r=length(q);
float a=atan2(q.y,q.x+.00001);
float d=abs(r-(.37+.50*t+.061*sin(a*5.+t)));
float cut=smoothstep(-.3,.86,cos(3.*a+.7*t)+.4*sin(7.*a));
return float3(.37,.49,.54)*cut*(1.-smoothstep(.03,.18,d))*fade*(1.-smoothstep(.90,1.,r));
"""
    shader(mat,"""
float2 p=uv0*2.-1.;
float t=saturate(1.-life.r);
float fade=1.-smoothstep(.08,1.,t);
"""+(palm if name=='Palm' else foot),
           dict(uv0=node(mat,'TextureCoordinate',-860,-250),life=node(mat,'ParticleColor',-860,0)),emissive)
    save(mat)

def duplicate(old,new):
    path=folder+new
    if lib.does_asset_exist(path):
        return u.load_asset(path)
    obj=tools.duplicate_asset(new,folder.rstrip('/'),u.load_asset(seed+old))
    assert obj and obj.get_path_name()==path+'.'+new
    return obj

def make_system(key,life=None,size=None):
    name='NS_'+key
    sys=duplicate('NS_Punch' if life else name,name)
    emitter=u.find_object(sys,'DirectionalBurst_1')
    renderer=emitter.get_editor_property('RendererProperties')[0]
    renderer.set_editor_property('Material',u.load_asset(folder+'M_'+key+'Stroke'))
    if key=='Step':
        renderer.set_editor_property('Alignment',u.NiagaraSpriteAlignment.UNALIGNED)
    if key=='Impact':
        life,size=.210,124
    if life:
        init,=[m for m in emitter.get_editor_property('Modules')
               if m.get_class().get_name().endswith('_InitializeParticle')]
        set_struct(init,'LifetimeDistribution',scalar(life,life))
        set_struct(init,'SpriteSizeDistribution',vector((size,size),(size,size)))
    if key in ('Pull','Punch'):
        assert u.TrainingParameters.check_ports(sys,True)
    assert lib.save_loaded_asset(sys,False)

for key in ('Qi','Pull'):
    name='M_'+key+'Stroke'
    assert lib.save_loaded_asset(duplicate(name,name),False)
airflow()
floor_wave()
strike('Punch',False)
strike('Impact',True)
accent('Palm')
accent('Step')
for key in ('Qi','Pull','Punch','Impact'):
    make_system(key)
make_system('Palm',.090,51)
make_system('Step',.145,68)
# Lab-only matte swatches for the screen-space legibility test. Never publish these.
folder='/Game/Lab/'
for name,color in [('Night','0.023,.049,.102'),('Wood','.193,.079,.032'),
                   ('Wrap','.32,.202,.094'),('Cloth','.015,.085,.088'),
                   ('Palm','.51,.30,.18'),('Stone','.088,.117,.162')]:
    mat=material('M_'+name,False)
    shader(mat,'return float3('+color+')*(.56+.44*saturate(dot(n0,float3(.5,.3,.8))));',
           dict(n0=node(mat,'PixelNormalWS',-860,0)),emissive)
    save(mat)
u.log('VFX03 candidate authored')
