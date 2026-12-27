"""Only the new preview material, never run the VFX03 baseline generator."""
from pathlib import Path
import unreal as u

assert Path(u.Paths.get_project_file_path()).stem == 'VFX03Lab'
source=Path(__file__).resolve().parents[1]/'build.py'
# Reuse the lab's authoring helpers up to the first baseline shader.
exec(compile(source.read_text(encoding='utf8').split('def floor_wave():')[0],str(source),'exec'))
m=plane_material('M_BurstPalm')
def scalar(name,default,y):
    x=node(m,'ScalarParameter',-850,y)
    x.set_editor_property('parameter_name',name)
    x.set_editor_property('default_value',default)
    return x
shader(m,"""
// Local +X is the strike axis. Two broken tapered cuts, not a travelling beam.
float t=saturate(PhaseIn);
float u=PosIn.x*.01+.5, y=PosIn.y*.01;
float2 x=(u-float2(.022,.29)-t*float2(.36,.28))/(float2(.56,.63)*(1.-.44*t));
float2 a=saturate(x);
float2 taper=smoothstep(0.,.72,a)*(1.-smoothstep(.80,1.,a));
float2 bow=float2(-.146,.164)*(1.-a*.60)+float2(-.032,.019)*(4.*a*(1.-a));
float2 width=(.018+.034*taper);
float2 d=abs(y-bow)/width;
float2 ink=(1.-smoothstep(.10,1.,d))+.19*(1.-smoothstep(.35,2.65,d));
float2 feather=smoothstep(0.,.25,a)*(1.-smoothstep(.84,1.,a));
float2 brush=ink*feather*(.33+.67*taper);
float k=dot(brush,float2(1.,.74))*saturate(GainIn)*(1.-smoothstep(.08,.98,t));
return float3(2.9,1.52,.44)*k;
""",dict(PosIn=node(m,'LocalPosition',-850,-90),PhaseIn=scalar('Phase',0.,160),
         GainIn=scalar('Gain',1.,340)),emissive)
save(m)
assert set(map(str,edit.get_scalar_parameter_names(m)))=={'Phase','Gain'}
u.log('VFX03 B4 material ready '+m.get_path_name())
