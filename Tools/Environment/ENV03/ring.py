"""Screen-space seam probes. Luma is in 8-bit display values including foreground occlusion."""
import json,cv2
import numpy as np
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[3]/'Handoff/ENV03'
def read(name,ver='UE06/Pass6D'):
    return np.asarray(Image.open(root/ver/'Shots'/(name+'.png')).convert('RGB'))@np.array([.2126,.7152,.0722],'f')
poses={row['name']:row for row in json.loads((root/'UE06/Pass6D/Shots/eyes.json').read_text())}
for ver in ['UE05','UE06/Pass6D']:
    plan=read('Plan',ver)
    a=np.arange(3600,dtype='f')*(np.pi/1800)
    r=np.array([599,601],dtype='f')[:,None]*960/1800/np.tan(np.deg2rad(34.))
    v=cv2.remap(plan,(959.5+r*np.sin(a)).astype('f'),(539.5-r*np.cos(a)).astype('f'),cv2.INTER_LINEAR)
    print(ver,'Plan at Z0, R599 vs 601, 3600 azimuths incl. grass. Median luma at each radius, absolute delta P50/90/99',
          np.median(v.astype(float),axis=1).round(2).tolist(),np.percentile(abs(v[1]-v[0]),[50,90,99]).round(2).tolist())
print('Turn and Join. Largest adjacent column median over rows 152:345 near bearing (x840:1050), largest adjacent row median across x300:1620 in rows 300:680.')
for name,p in poses.items():
    if not name.startswith(('Turn','Join')):continue
    y=read(name)
    v=np.median(abs(np.diff(y[152:345,840:1050],axis=1)),axis=0)
    h=np.median(abs(np.diff(y[300:680,300:1620],axis=0)),axis=1)
    print(name,round(p['az'],2),'deg',round(float(v.max()),2),'at x',840+v.argmax(),round(float(h.max()),2),'at y',300+h.argmax())
for name,p in poses.items():
    if name.startswith('Rock'):
        print(name,'boom cm',round(p['arm'],1),'probe center to hull cm',round(p['hull_clearance'],3))
