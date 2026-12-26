"""Read back the saved UE assets and compare the standard GD-06 cue sheet."""
import unreal as u
from pathlib import Path
import json, re, hashlib

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
assert root.name=='R2'
folder='/Game/Doupo/VFX/VFX01/'
assert u.load_asset(folder+'M_PullThread')
assert u.load_asset(folder+'M_GroundWave')
report={}
for name,expected,end in [('Qi',24,.18),('Pull',21,.103),('Impact',1,.21),('Punch',1,.125)]:
    s=u.load_asset(folder+'NS_'+name)
    e=u.find_object(s,'DirectionalBurst_1')
    assert 'LoopBehavior=Once' in e.get_editor_property('EmitterState').export_text()
    assert len(e.get_editor_property('RendererProperties'))==1
    renderer=e.get_editor_property('RendererProperties')[0]
    assert renderer.get_editor_property('Material').get_name()=='M_'+name+'Stroke'
    assert e.get_editor_property('bDeterministic')
    bursts=[]
    for b in e.get_editor_property('SpawnInfos'):
        t=b.export_text()
        assert 'Type=Burst' in t and 'bEnabled=True' in t
        when=float(re.search('SpawnTime=([0-9.]+)',t)[1])
        n=int(re.search('Amount=.*?Min=([0-9]+)',t)[1])
        bursts.append([when,n])
    m=e.get_editor_property('Modules')[0]
    life=m.get_editor_property('LifetimeDistribution').export_text()
    limit=float(re.search('Max=([0-9.]+)',life)[1])
    duration=round(max(t for t,n in bursts)+limit,6)
    assert sum(n for t,n in bursts)==expected and abs(duration-end)<1e-5
    report[name]=dict(bursts=bursts,spawn_total=expected,last_particle_upper_s=duration)
pull=.18
arrive=pull+(550-220)/3200
second=arrive+.10
hit=second+.28
assert abs(hit-.663125)<1e-6 and pull+report['Pull']['last_particle_upper_s']<=arrive
report['B4_theory_s']=[round(t,6) for t in [pull,arrive,second,hit]]
report['sha256']={a.name:hashlib.sha256(a.read_bytes()).hexdigest() for a in sorted((root/'Content/Doupo/VFX/VFX01').glob('*.uasset'))}
assert len(report['sha256'])==10
(root/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
u.log('VFX02 readback passed')
