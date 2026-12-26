"""Analyze the last eighteen UE CSV profiles and compare fixed camera pairs without altering captures."""
from pathlib import Path
import csv,json,math,statistics
from PIL import Image
import numpy as np

root=Path(__file__).resolve().parent
report={}
def frame(prefix):
    path,=list((root/'Shots').glob(prefix+'_*.png'))
    return np.asarray(Image.open(path).convert('RGB'),dtype=np.int16)

for a,b in [('09','10'),('11','20'),('11','17'),('12','19'),('10','21')]:
    x,y=frame(a),frame(b)
    assert x.shape==y.shape==(540,960,3)
    diff=np.max(np.abs(x-y),axis=2)
    report[a+'-'+b]=dict(changed_over_16=int((diff>16).sum()),
        percent=round(100*float((diff>16).mean()),4),peak=int(diff.max()),
        all_channels_over_240=int(((x.min(axis=2)>240)&(diff>16)).sum()))
    if b in ('10','20'):
        assert 0<report[a+'-'+b]['percent']<2
    else:
        assert report[a+'-'+b]['percent']<.02
profiles=sorted((root/'Saved/Profiling/CSV').glob('Profile*.csv'),key=lambda p:p.stat().st_mtime)[-18:]
assert len(profiles)==18
times=json.loads((root/'timings.json').read_text())
assert len(times)==19 and not times[0]['after_2s_active']
rows=[]
for i,path in enumerate(profiles):
    run=times[i+1]
    assert run['active']==run['visible']==([run['key']] if i%2 else [])
    with path.open(encoding='utf-8-sig') as f:
        data=[r for r in csv.DictReader(f) if r.get('GPUTime') and r.get('RHIThreadTime') and (r.get('FrameTime') or '').replace('.','',1).isdigit()]
    assert len(data)>=170
    stat=dict(run=run['run'],key=run['key'],enabled=run['enabled'],frames=len(data))
    for k in ['FrameTime','GameThreadTime','RenderThreadTime','RHIThreadTime','GPUTime']:
        a=sorted(float(row[k]) for row in data)
        stat[k]=[round(statistics.mean(a),3),round(a[math.ceil(.95*len(a))-1],3)]
    rows.append(stat)
import cv2
for pair in range(3):
    off,on=[cv2.imread(str(root/'Saved'/f'capture{n}.hdr'),-1) for n in (2*pair,2*pair+1)]
    assert off.shape==on.shape==(540,960,3)
    changed=int((np.abs(off-on).max(2)>.1).sum())
    assert changed>0
    report['HDR_'+rows[pair*2]['key']]=changed
print(report)
(root/'metrics.json').write_text(json.dumps(dict(pixel_pairs=report,mean_and_p95_ms=rows),indent=2)+'\n')
