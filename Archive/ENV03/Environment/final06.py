"""Read-only three-layer camera review. Use full-res files, not thumbnails."""
import json,hashlib
import numpy as np
from PIL import Image
import probe06 as cam
base=cam.root/'Handoff/ENV03/UE06'
def poses(directory):
    return {r['name']:r for r in json.loads((directory/'eyes.json').read_text())}
final=base/'Pass6D/Shots'
a=poses(base/'Shots')
b=poses(base/'StudyC')
c=poses(final)
cam.eyes=c
assert a==c and len(c)==106 and all(c[name]==row for name,row in b.items())
print('106 B and 14 C poses match D (all fields).')
def raster(path):
    return np.asarray(Image.open(path).convert('RGB'),dtype='f')@np.array([.2126,.7152,.0722],'f')
for name in ('Orbit180','Orbit270'):
    for label,folder in [('C',base/'StudyC'),('D',final)]:
        lum=raster(folder/(name+'.png'))
        if name=='Orbit180':
            # Vertical streak energy, detrend on same row.
            patch=lum[110:156,826:876]
            print(label,name,'horizontal 1px rms difference in 826:876/110:156',round(float(np.sqrt(np.mean(np.diff(patch,axis=1)**2))),3))
        else:
            # Sample either side of the actual grain seam on each visible ridge.
            y,x=np.mgrid[210:351,1650:1751]+.5
            _,layer,t=cam.backproject(name,x,y)
            delta=(t[:,:,0]-.5)*360+60
            crossing=(delta[:,:-1]<0)&(delta[:,1:]>=0)&(layer[:,:-1]==layer[:,1:])&(layer[:,1:]<3)&(layer[:,1:]>=0)
            row,col=np.where(crossing)
            i,j=row+210,col+1650
            good=(j>=1680)&(j<=1720)
            i,j=i[good],j[good]
            print(label,name,'-60 deg seam rows, x range, abs 4px difference p50/p90',len(i),j.min(),j.max(),np.percentile(abs(lum[i,j+2]-lum[i,j-2]),[50,90]).round(3).tolist())
for name in ('Orbit180','Turn180'):
    m=cam.project(name,cam.ridge[17280:34560:10,0])
    m=m[m[:,2]>5]
    m=m[m[:,0].argsort()]
    x=round(cam.project(name,np.array([[0.,47.,0.]]))[0,0])
    print(name,'ridge projection x',x,'y at -35/0/+35 pixels',np.interp([x-35,x,x+35],m[:,0],m[:,1]).round(2).tolist())
path=cam.root/'Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit'
for name in ['SM_Ridges','SM_Grove','T_Summits']:
    item=path/(name+'.uasset')
    print(item.name,hashlib.sha256(item.read_bytes()).hexdigest())
