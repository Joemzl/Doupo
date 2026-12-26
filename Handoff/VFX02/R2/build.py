"""Author the four compatible entries and private sprite materials in R2Lab."""
import unreal as u
from pathlib import Path

assert Path(u.Paths.get_project_file_path()).stem == 'R2Lab'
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
# Analytic strokes occupy one camera-facing sprite. Start fully drawn, expand then decay.
def burst(key,heavy):
    mat=material('M_'+key+'Stroke',True)
    shader(mat,('float heavy=1.;' if heavy else 'float heavy=0.;')+"""
float2 p=uv0*2.-1.;
float t=saturate(1.-life.r);
float rise=1.-(1.-t)*(1.-t);
float r=length(p);
float a=atan2(p.y,p.x+.0001);
float g=saturate(1.-smoothstep(.35,1.,t));
float arcR=.32+.50*rise;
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
float3 light=gold*(arc+spokes*1.44+(.62+heavy*.7)*aura+1.8*flares);
light+=float3(4.8,3.,1.4)*center*(1.-smoothstep(0.,.55,t));
return light*g;
""",dict(uv0=node(mat,'TextureCoordinate',-860,-250),life=node(mat,'ParticleColor',-860,0)),emissive)
    save(mat)
    path=folder+'NS_'+key
    system=u.load_asset(path) if lib.does_asset_exist(path) else tools.duplicate_asset('NS_'+key,folder.rstrip('/'),u.load_asset(folder+'NS_Impact'))
    e=u.find_object(system,'DirectionalBurst_1')
    e.get_editor_property('RendererProperties')[0].set_editor_property('Material',mat)
    b=e.get_editor_property('SpawnInfos')[0]
    b.import_text('(Type=Burst,SpawnTime=0,Amount=(Mode=UniformConstant,Min=1,Max=1),bEnabled=True)')
    e.set_editor_property('SpawnInfos',[b])
    for m in e.get_editor_property('Modules'):
        kind=m.get_class().get_name().split('_')[-1]
        if kind=='ScaleColor':
            m.set_editor_property('bModuleEnabled',True)
            set_struct(m,'ScaleDistribution','Values=((R=1,G=1,B=1,A=1),(R=0,G=1,B=1,A=1)),ValuesTimeRange=(X=0,Y=1),Mode=NonUniformCurve,ChannelCurves=((Keys=((InterpMode=RCIM_Linear,Value=1),(Time=1,Value=0))),(Keys=((Value=1))),(Keys=((Value=1))),(Keys=((Value=1))))')
        if kind=='InitializeParticle':
            set_struct(m,'ColorDistribution','Mode=NonUniformConstant,Values=((R=1,G=1,B=1,A=1),(R=1,G=1,B=1,A=1)),ChannelConstantsAndRanges=(1,1,1,1)')
            life=.21 if heavy else .125
            size=172 if heavy else 87
            set_struct(m,'LifetimeDistribution',scalar(life,life))
            set_struct(m,'SpriteSizeDistribution',vector((size,size),(size,size)))
        elif kind=='AddVelocity':
            m.set_editor_property('ConeAngle',0.)
            set_struct(m,'ConeVelocityDistribution',scalar(.1,.1))
    assert lib.save_loaded_asset(system,False)
    u.log('VFX02 R2 saved '+key)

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
return float3(3.5,1.32,.24)*v*(1.-smoothstep(.2,1.,t));
""",dict(uv0=node(mat,'TextureCoordinate',-910,-50),alpha0=phase),emissive)
    save(mat)

def helix():
    mat=plane_material('M_PullThread')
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


burst('Impact',True)
burst('Punch',False)
floor_wave()
helix()
