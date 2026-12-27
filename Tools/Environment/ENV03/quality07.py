"""UE07 verification of unchanged contacts, sky geometry and foreground material edges."""
import numpy as np, json,hashlib
from pathlib import Path
from PIL import Image
from a01 import ROOT,OUT
before=OUT.parent/'UE06'
old=ROOT/'Handoff/ENV03/UE06/Pass6D/Shots'
new=ROOT/'Handoff/ENV03/UE07/Shots'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
for file in sorted(OUT.glob('*.glb')):
    if file.stem not in ('SM_Crown','SM_Ancient','SM_Verge'):
        assert sha(file)==sha(before/file.name)
        print('identical',file.stem,sha(file))
def read(path):
    return np.asarray(Image.open(path).convert('RGB'))
for file in ['T_Summits.png','T_Stone.png']:
    assert sha(OUT/file)==sha(before/file)
for file in ['T_Loam.png','T_Cedar.png']:
    a,b=read(before/file),read(OUT/file)
    if file.startswith('T_Cedar'):
        assert np.array_equal(a[1024:,:1024],b[1024:,:1024])
        print('cloth quarter unchanged')
    else:
        y,x=np.mgrid[:2048,:2048]/2048
        distance=np.hypot(x-.5,y-.5)*1200
        delta=abs(a.astype(int)-b.astype(int))
        rim=delta[abs(distance-600)<=1]
        print('R599..601 texture channel delta p50,90,99,max',np.percentile(rim,[50,90,99,100]).tolist())
        # Both meshes use the same texels. Verify actual shared edges, not an
        # assumption that all formerly painted RGB values outside R570 are fixed.
        assert np.array_equal(b[0],b[-1]) and np.array_equal(b[:,0],b[:,-1])
        assert np.array_equal(a[distance>=615],b[distance>=615])
def poses(folder):
    return {r['name']:r for r in json.loads((folder/'eyes.json').read_text())}
a,b=poses(old),poses(new)
assert len(b)==30 and len(b.keys()&a.keys())==27
for k in b.keys()&a.keys():assert a[k]==b[k]
hashes={}
for k in b:
    path=new/(k+'.png')
    im=read(path)
    assert im.shape==(1080,1920,3) and im.std()>12
    hashes[k]=sha(path)
assert len(set(hashes.values()))==30
(new.parent/'pixels.json').write_text(json.dumps(hashes,indent=2)+'\n')
print('All poses matched 27 + 3 local details.')
for name in ['A','Short','ProposedB170','ProposedB220','Orbit180']:
    for folder in [old,new]:
        im=read(folder/(name+'.png'))
        centre=im[715:945,570:1350]
        print(name,folder.parent.name,'median ground RGB',np.median(centre,axis=(0,1)).tolist())
def project(pose,pt):
    pitch,yaw=np.radians([pose['pitch'],pose['yaw']])
    x,y,z=pt-np.array(pose['eye'])
    f=960/np.tan(np.radians(pose.get('hfov',68)*.5))
    h=x*np.cos(yaw)+y*np.sin(yaw)
    d=h*np.cos(pitch)+z*np.sin(pitch)
    return np.array([960+f*(y*np.cos(yaw)-x*np.sin(yaw))/d,540-f*(z*np.cos(pitch)-h*np.sin(pitch))/d])
moon=np.mean(json.loads((OUT/'manifest.json').read_text())['meshes']['SM_Crescent']['bounds'],axis=0)*100
print('Real crescent centre in UE cm',moon.round(3).tolist())
for key in ['A','Short','ProposedA','ProposedA_lock','JumpUp']:
    point=project(b[key],moon)
    # Compare angular light balance in annulus just outside real crescent.
    y,x=np.mgrid[0:1080,0:1920]
    r=np.hypot(x-point[0],y-point[1])
    zone=(r>32)&(r<61)
    for folder in [old,new]:
        rgb=read(folder/(key+'.png'))
        val=rgb[zone]@[.2126,.7152,.0722]
        local=np.clip(val-65,0,120)
        offset=np.average(np.stack([x[zone],y[zone]],1)-point,weights=local+.001,axis=0)
        print(key,folder.parent.name,'moon xy, annulus luma offset (px)',point.round(1).tolist(),offset.round(2).tolist())

import cv2
# Reuse the true plan projection. This remains a composite screen measure, not a collision test.
for folder in [old,new]:
    y=read(folder/'Plan.png')@np.array([.2126,.7152,.0722],'f')
    a=np.arange(3600,dtype='f')*(np.pi/1800)
    r=np.array([599,601],dtype='f')[:,None]*960/1800/np.tan(np.deg2rad(34.))
    values=cv2.remap(y,(959.5+r*np.sin(a)).astype('f'),(539.5-r*np.cos(a)).astype('f'),cv2.INTER_LINEAR)
    print(folder.parent.name,'Plan R599 vs 601 P50/90/99',np.percentile(abs(values[1]-values[0]),[50,90,99]).round(2).tolist())
assert abs(np.median(abs(values[1]-values[0])))<3
content=ROOT/'Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
pin=json.loads((new.parent/'frozen.json').read_text())
assert len(pin)==26 and all(sha(content/name)==digest for name,digest in pin.items())
assert sha(content/'SM_TrainingTarget.uasset')=='12f3bddf4727c7d170ff870f76679044f795698f89cfb65a5eae78956733299e'
assert sha(content/'SM_Crags.uasset')=='d0187b0b5496a7a0f91ad70306c1b5a13dd30e720d2eb361bb0840ac3c7edbea'
manifest=json.loads((OUT/'manifest.json').read_text())['meshes']
print('packages, bytes, triangles',len(list(content.glob('*.u*'))),sum(p.stat().st_size for p in content.glob('*.u*')),sum(i['triangles'] for i in manifest.values()))
for item in sorted(content.glob('*.u*')):
    if item.name not in pin:print(item.name,sha(item))
