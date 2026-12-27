"""Run in a fresh VFX03Lab process after build.py. Do not treat readback as a visual test."""
from pathlib import Path
import hashlib, json, re
import unreal as u

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert root.name=='Preview' and Path(u.Paths.get_project_file_path()).stem=='VFX03Lab'
prefix='/Game/Doupo/FX/VFX03/'
assets=root/'Content/Doupo/FX/VFX03'
report={}
spec={'Qi':(24,.18),'Pull':(21,.103),'Punch':(1,.125),'Impact':(1,.21),'Palm':(1,.09),'Step':(1,.145)}
names={'M_PullThread','M_GroundWave'}
for key,(count,end) in spec.items():
    name='NS_'+key
    stroke='M_'+key+'Stroke'
    names.update([name,stroke])
    s=u.load_asset(prefix+name)
    if key in ('Pull','Punch'):
        assert u.TrainingParameters.check_ports(s,False)
    e=u.find_object(s,'DirectionalBurst_1')
    assert 'LoopBehavior=Once' in e.get_editor_property('EmitterState').export_text()
    assert e.get_editor_property('bDeterministic')
    renderer,=e.get_editor_property('RendererProperties')
    assert renderer.get_editor_property('Material').get_path_name()==prefix+stroke+'.'+stroke
    bursts=[]
    for b in e.get_editor_property('SpawnInfos'):
        t=b.export_text()
        assert 'Type=Burst' in t and 'bEnabled=True' in t
        bursts.append((float(re.search('SpawnTime=([0-9.]+)',t)[1]),int(re.search('Amount=.*?Min=([0-9]+)',t)[1])))
    init,=[m for m in e.get_editor_property('Modules') if m.get_class().get_name().endswith('_InitializeParticle')]
    life=init.get_editor_property('LifetimeDistribution').export_text()
    duration=max(t for t,n in bursts)+float(re.search('Max=([0-9.]+)',life)[1])
    assert sum(n for t,n in bursts)==count and abs(duration-end)<1e-5
    report[name]=dict(bursts=bursts,end=duration)
assert names=={a.stem for a in assets.glob('*.uasset')}
registry=u.AssetRegistryHelpers.get_asset_registry()
registry.wait_for_completion()
options=u.AssetRegistryDependencyOptions(include_soft_package_references=True,include_hard_package_references=True)
hashes={}
for name in sorted(names):
    assert u.load_asset(prefix+name)
    deps=registry.get_dependencies(prefix+name,options)
    assert deps is not None
    project={str(x) for x in deps if str(x).startswith('/Game/')}
    assert project.issubset({prefix+n for n in names}),project
    if name.startswith('NS_'):
        assert prefix+'M_'+name[3:]+'Stroke' in project
    data=(assets/(name+'.uasset')).read_bytes()
    assert b'/Game/Doupo/VFX/' not in data,name
    hashes[name]=hashlib.sha256(data).hexdigest()
(root/'Saved/VFX03_checked.json').write_text(json.dumps(dict(systems=report,sha256=hashes),indent=2))
u.log('VFX03 readback passed')
