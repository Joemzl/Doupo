"""Offline dependency and provenance checks, no Unreal import or GPU."""
from pathlib import Path
import hashlib, json, re

tools = Path(__file__).resolve().parent
root = tools.parents[2]
lab = root/'Handoff/VFX03/Preview'
seed = lab/'Content/Doupo/VFX/VFX01'
source = json.loads((lab.parent/'sources.json').read_text())
assert json.loads((root/'Doupo.uproject').read_text())['EngineAssociation']=='5.8'
assert json.loads((lab/'VFX03Lab.uproject').read_text())['EngineAssociation']=='5.8'
assert len(source['sha256'])==10
assert set(source['sha256'])=={p.name for p in seed.glob('*.uasset')}
for name,digest in source['sha256'].items():
    f=seed/name
    data=f.read_bytes()
    assert data[:4]==bytes.fromhex('c1832a9e') and hashlib.sha256(data).hexdigest()==digest,name
    packages={s.decode() for s in re.findall(rb'/Game/[A-Za-z0-9_/.]+',data)}
    expected={f.stem}
    if name.startswith('NS_'):
        assert b'DirectionalBurst_1' in data
        expected.add('M_'+f.stem[3:]+'Stroke')
    assert packages=={'/Game/Doupo/VFX/VFX01/'+x for x in expected},(name,packages)
for f in tools.glob('*.py'):
    compile(f.read_text(encoding='utf8'),str(f),'exec')
print('10/10 package signatures, source hashes and plain-text /Game references verified')
published=root/'Content/Doupo/FX/VFX03'
manifest=lab.parent/'verification.json'
if manifest.exists():
    expected=json.loads(manifest.read_text())['sha256']
    assert len(expected)==14 and set(expected)=={a.stem for a in published.glob('*.uasset')}
    for name,digest in expected.items():
        data=(published/(name+'.uasset')).read_bytes()
        assert digest==hashlib.sha256(data).hexdigest()
        assert b'/Game/Doupo/VFX/' not in data
        assert b'/Game/Lab/' not in data
    print('14/14 published assets match independent UE readback')
