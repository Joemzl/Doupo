"""UE06 input QA. Compare frozen UE05 geometry and inspect generated data; no image rendering."""
from pathlib import Path
import numpy as np
from PIL import Image
import struct,json,hashlib
from banks import forest_coords, fog_planes, blend_zones
root=Path(__file__).resolve().parents[3]
moon=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit'
prev=moon/'UE05'
now=moon/'UE06'
sha=lambda p:hashlib.sha256(p.read_bytes()).digest()
def read(folder,key):
    b=(folder/('SM_'+key+'.glb')).read_bytes()
    size=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+size])
    def attr(i,w):
        return np.frombuffer(b,'<f4',w*doc['accessors'][i]['count'],28+size+doc['bufferViews'][i]['byteOffset']).reshape(-1,3,w)
    return attr(0,3)[:,:,[0,2,1]],attr(2,3),attr(3,2)
a=np.linspace(-np.pi,np.pi,8192)
weights=blend_zones(a)
assert np.allclose(weights.sum(1),1) and weights.min()>=-1e-9 and weights.max()<=1+1e-9
assert np.allclose(weights[0],weights[-1])
print('Weights at 0,50,54.7,59.4,110,117.5,125,180,235,242.5,250,300.6,305.3,310')
print(blend_zones(np.radians([0,50,54.7,59.4,110,117.5,125,180,235,242.5,250,300.6,305.3,310])).round(3))
keys=['TrainingTarget','Court','Crags','Stars','Crescent','Windows','Village','Crown','Ancient','Verge']
for key in keys:
    path='SM_'+key+'.glb'
    assert sha(now/path)==sha(prev/path),key
print('Byte-identical GLBs',keys)
for tex in ('Bark','Cedar','Sky','Stone'):
    path='T_'+tex+'.png'
    assert sha(now/path)==sha(prev/path),tex
p,c,uv=read(now,'Ridges')
old=read(prev,'Ridges')
assert np.array_equal(p[:,:,:2],old[0][:,:,:2]) and np.array_equal(c,old[1])
front=abs(uv[:,:,0]-.5)*360<50
delta=abs(p-old[0])
assert delta[front].max()<1e-4 and delta[abs(uv[:,:,0]-.5)*360<48].max()==0
print('front +/-50 degrees max xyz delta mm',float(delta[front].max())*1000)
assert np.array_equal(uv[34560:][front[34560:]],old[2][34560:][front[34560:]])
print('A01 mountain XY/colors and 48 degree frontal profile unchanged')
grove=read(now,'Grove')[0]
assert np.array_equal(grove[:,:,:2],read(prev,'Grove')[0][:,:,:2])
assert (grove[:,1,2]>grove[:,0,2]).all()
for k,layer in enumerate(np.split(p,3)):
    height=1024 if k==2 else 512
    _,y=forest_coords(np.linspace(0,1,height,dtype='f')[:,None],a[None,:].astype('f'),k)
    low=float(y.min());high=float(y.max())
    dy=float(np.diff(y,axis=0).min())
    assert low>=0 and high<=244 and dy>0
    fog=[-1.52,-1.05,-.35][k]+.56*np.sin(a*4+2*k)+.39*np.cos(a*8-1.7*k)
    crest=np.interp(a,np.linspace(-np.pi,np.pi,1729),np.r_[layer[::10,0,2],layer[0,0,2]])
    side=np.abs(a)>=np.pi/3
    print('layer',k,'front residual min/max ART27 Y',round(low+438,4),round(high+438,4),'min step',round(dy,5),
          'fog min/max m',np.round([fog.min(),fog.max()],3).tolist(),
          'lateral nominal fog vs world peak corr',round(float(np.corrcoef(fog[side],crest[side])[0,1]),4))
    if k<2:
        atlas=uv[17280*k:17280*(k+1),:,1]
        error=abs(atlas-(.50+.25*k+.25*(5.7-layer[:,:,2])/21)).max()
        print('max linear height to V residual',float(error))
        assert error<1e-6

def edge(key):
    p,c,uv=read(now,key)
    choose=(np.abs(np.linalg.norm(p[:,:,:2],axis=2)-6)<1e-5)&(np.abs(p[:,:,2])<1e-7)
    rows=np.column_stack([p[choose],c[choose],uv[choose]])
    # Court has a vertical wall with separate colours. Compare the upper soil only.
    if key=='Court':
        choose&=np.max(abs(p[:,:,2]),axis=1)[:,None]<1e-7
        rows=np.column_stack([p[choose],c[choose],uv[choose]])
    _,idx=np.unique(rows[:,:3].round(5),axis=0,return_index=True)
    return rows[idx]
c,e=edge('Court'),edge('Apron')
assert c.shape==e.shape==(220,8)
print('R600 shared upper rim count, max errors xyz, RGB, UV',len(c),abs(c-e).max(0).tolist())
assert np.allclose(c,e,atol=1e-6)
apron=read(now,'Apron')[0]
assert (apron[:,:,2]<=0).all()
assert np.linalg.norm(apron[:,:,:2],axis=2).min()>=5.99999
assert (np.cross(apron[:,1]-apron[:,0],apron[:,2]-apron[:,0])[:,2]<0).all()
for name in ['Sky','Summits','Loam']:
    img=np.asarray(Image.open(now/('T_'+name+'.png')))
    assert np.array_equal(img[:,0],img[:,-1])
    if name=='Loam':
        assert np.array_equal(img[0],img[-1])
        assert np.array_equal(img[28:-28,28:-28],np.asarray(Image.open(prev/'T_Loam.png'))[28:-28,28:-28])
    if name=='Summits':
        ref=np.asarray(Image.open(prev/'T_Summits.png'))
        assert np.array_equal(img[:1024,3100:5092],ref[:1024,3100:5092])
print('Periodic edge checks and unchanged interior soil and original far-front samples PASS')
