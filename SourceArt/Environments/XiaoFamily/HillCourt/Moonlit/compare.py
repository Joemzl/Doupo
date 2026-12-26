"""Numerical checks on unmodified UE screenshots, not a substitute for playtesting."""
from pathlib import Path
import json,struct
from PIL import Image
import numpy as np
studio=Path(__file__).resolve().parents[5]/'Saved'/'Studio'
shots=studio/'Shots'
before=Path(__file__).resolve().parent/'Review'/'Baseline'
def read(path):
    pixels=np.asarray(Image.open(path).convert('RGB'),dtype='f')
    assert pixels.shape==(720,1280,3)
    return pixels
def ground(path):
    # R2 frame 87. Bottom left crop spans lit loam and cast shadow, clear of feet.
    tile=read(path)[500:680,90:399]
    values=tile@np.array([.2126,.7152,.0722])
    return dict(meanRGB=np.round(tile.mean((0,1)).astype(float),1).tolist(),p90_p10=round(float(np.diff(np.percentile(values,[10,90]))[0]),2))
data={'ground_x90_399_y500_680':{'before':ground(before/'Punch.png'),'after':ground(shots/'Punch.png')}}
rim=read(shots/'Punch.png')-read(shots/'RimOff.png')
data['rim_delta']={}
for label,x,y,w,h in [('hair',445,251,43,37),('back',447,318,35,44),('sleeve',488,314,27,36),('hand',540,310,44,19)]:
    crop=rim[y:y+h,x:x+w]
    data['rim_delta'][label]=dict(region=[x,y,w,h],meanRGB=np.round(crop.mean((0,1)).astype(float),2).tolist(),p95Blue=float(np.percentile(crop[:,:,2],95)))
wind=np.abs(read(shots/'BreezeA.png')-read(shots/'BreezeB.png')).max(2)
data['wind_abs_gt_25']=int((wind>25).sum())
# World-space swept bounds of the eight small leaves. WPO uses one phase per face.
blob=(studio/'Input'/'SM_Breeze.glb').read_bytes()
offset=28+struct.unpack_from('<I',blob,12)[0]
leaves=np.frombuffer(blob,dtype='<f4',count=8*4*3,offset=offset).reshape(8,4,3)[:,:,[0,2,1]]
phase=np.arange(360)*np.pi/180
displacements=(np.outer(np.sin(phase),[19,-11,13])+np.outer(np.cos(phase),[6,9,18]))/100
centers=leaves.mean(1)
radius=np.linalg.norm(leaves-centers[:,None,:],axis=2).max()
clearance=np.linalg.norm((centers[:,None,:]+displacements)[:,:,:2],axis=2).min()-radius-.005
assert clearance>6
data['leaf_radius_lower_bound_m']=round(float(clearance),3)
(studio/'comparison.json').write_text(json.dumps(data,indent=2))
print(data)
