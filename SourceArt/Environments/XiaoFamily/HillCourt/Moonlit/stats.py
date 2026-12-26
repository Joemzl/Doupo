"""Trim 180 startup frames from the independent /Game/Probe sample."""
from pathlib import Path
import sys,numpy as np,csv,json
root=Path(__file__).resolve().parents[5]
stage=root/'Saved'/(sys.argv[1] if len(sys.argv)>1 else 'Studio')
path=max((stage/'Saved/Profiling/CSV').glob('Profile*.csv'),key=lambda p:p.stat().st_mtime)
with path.open(encoding='utf-8-sig') as stream:
    reader=csv.reader(stream)
    header=next(reader)
    names=['FrameTime','GPUTime','GameThreadTime','RenderThreadTime','RHI/DrawCalls','RHI/PrimitivesDrawn']
    cols=[header.index(n) for n in names]
    rows=[]
    for row in reader:
        try:rows.append([float(row[i]) for i in cols])
        except (IndexError,ValueError):continue
sample=np.array(rows[180:840])
assert len(sample)>=600 and np.median(sample[:,-1])>100000, 'Check map and camera before reporting'
result={'map':'/Game/Probe','mode':'UnrealEditor-Cmd -game -RenderOffscreen -benchmark','resolution':[1600,900],'run':path.name,'warmup':180,'count':len(sample)}
for n,x in zip(names,sample.T):
    result[n]=dict(mean=round(float(x.mean()),4),p95=round(float(np.percentile(x,95)),4),p99=round(float(np.percentile(x,99)),4))
print(result)
(stage/'perf.json').write_text(json.dumps(result,indent=2))
