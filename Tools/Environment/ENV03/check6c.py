"""Same-eye diagnostics for PM-28. Use original, unscaled 1920x1080 images."""
import numpy as np
import hashlib
from pathlib import Path
if hashlib.sha256((Path(__file__).resolve().parents[3]/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE06/SM_Ridges.glb').read_bytes()).hexdigest()!='5bf9ad8c69aeb33ab9510de6b3ff228bf23d30f30b128ff2c98d5ea24b4ee976':
    raise SystemExit('Historical Pass6B analysis requires the 2910b74 sources. For Pass6D run final06.py.')
import hashlib,json
from PIL import Image
import probe06 as cam
from panorama import profiles
base=cam.root/'Handoff/ENV03/UE06'
study=cam.root/'Saved/ENV03/Pass6C'
def poses(path):
    return {p['name']:p for p in json.loads((path/'eyes.json').read_text())}
a=poses(base/'Shots')
b=poses(base/'StudyC')
assert len(b)==14 and all(a[k]==v for k,v in b.items())
print('14 matching camera poses. Frame SHA-256')
for name in b:
    file=base/'StudyC'/(name+'.png')
    assert Image.open(file).size==(1920,1080)
    print(name,hashlib.sha256(file.read_bytes()).hexdigest())
cam.eyes=a
for mode in ['B','C']:
    if mode=='C':
        cam.src=study/'Source'
        cam.ridge,cam.uv=cam.glb('Ridges')
    print('Pass6'+mode)
    for name in ('Orbit180','Turn180'):
        m=cam.project(name,cam.ridge[17280:34560:10,0])
        m=m[m[:,2]>5]
        m=m[m[:,0].argsort()]
        meridian=cam.project(name,np.array([[0.,47.,0.]]))[0]
        x=int(round(meridian[0]))
        row=np.interp([x-35,x,x+35],m[:,0],m[:,1])
        print(name,'mid crest at x',x,'left35 / center / right35',row.round(2).tolist())
    y,x=np.mgrid[210:351,420:1761]+.5
    d,l,t=cam.backproject('Orbit180',x,y)
    pitch=np.radians(a['Orbit180']['pitch'])
    z=d*(np.sin(pitch)+(540-y)*np.tan(np.radians(34))*np.cos(pitch)/960)+a['Orbit180']['eye'][2]*.01
    angle=(360*(t[:,:,0]-.5))%360
    start,end,xx,h,g=profiles[1]
    top=np.interp((angle-start)/(end-start)*1080,xx,h)
    woods=np.interp((angle-start)/(end-start)*1080,xx,g)
    cut=top+(.62 if mode=='B' else .53)*(woods-top)
    print('Estimated world-height source coverage (before filtering), % zero direction-paint weight. No other occluders counted.')
    for k in (2,1):
        lo,hi=(top,cut) if k==2 else (cut,woods-6)
        if mode=='B':
            sy=lo+([.65,1.85,4.85][k]-z)*[14,11,10][k]
            margin=5
        else:
            sy=[268,205,184][k]+.36*(lo-[233,174,146][k])-z*[17,11,8.25][k]
            margin=2
        for left,right in [(420,910),(1010,1260),(1680,1760)]:
            mask=(l==k)&(x>=left)&(x<right+1)&(y>=235)&(y<321)
            if mask.any():
                gap=(sy<=lo-margin)|(sy>=hi)
                print('layer',k,left,right,int(mask.sum()),round(float(100*gap[mask].mean()),2))
    for name in ('Orbit150','Orbit180','Orbit210','Turn165','Turn180','Turn195'):
        image=np.asarray(Image.open(base/('Shots' if mode=='B' else 'StudyC')/(name+'.png')).convert('RGB'),dtype='f')
        print(name,'ridge luma P10/50/90',np.percentile(image[190:355,340:1580]@np.array([.2126,.7152,.0722],'f'),[10,50,90]).round(2).tolist())
