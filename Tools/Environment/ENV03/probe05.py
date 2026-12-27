"""UE05 read-only offline diagnostics. No rendering, asset writes or network."""
from pathlib import Path
import json,struct
import cv2
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[3]
src=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE05'
shots=root/'Handoff/ENV03/UE05/Shots'
eyes={v['name']:v for v in json.loads((shots/'eyes.json').read_text())}
def glb(name):
    data=(src/('SM_'+name+'.glb')).read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    info=json.loads(data[20:20+n])
    def arr(k,w):
        return np.frombuffer(data,'<f4',w*info['accessors'][k]['count'],28+n+info['bufferViews'][k]['byteOffset']).reshape(-1,3,w).astype(float)
    return arr(0,3)[:,:,[0,2,1]],arr(3,2)

ridge,uv=glb('Ridges')
def project(name,p):
    shot=eyes[name]
    pitch,yaw=np.radians([shot['pitch'],shot['yaw']])
    f=960/np.tan(np.radians(shot.get('hfov',68)*.5))
    x,y,z=np.moveaxis(p-.01*np.array(shot['eye']),-1,0)
    h=x*np.cos(yaw)+y*np.sin(yaw)
    d=h*np.cos(pitch)+z*np.sin(pitch)
    return np.stack([960+f*(y*np.cos(yaw)-x*np.sin(yaw))/d,540-f*(z*np.cos(pitch)-h*np.sin(pitch))/d,d],-1)

def backproject(name,x,y):
    """Perspective-correct depth, source face and texture coordinates at arbitrary pixel centres."""
    hits=np.full(x.shape,np.inf)
    ids=np.full(x.shape,-1)
    tex=np.zeros((*x.shape,2))
    for key in ('Ridges','Grove','Verge','Hill','Ancient','Crown','Village'):
        p,t=(ridge,uv) if key=='Ridges' else glb(key)
        s=project(name,p)
        lo=s.min(1);hi=s.max(1)
        keep=(lo[:,2]>0)&(lo[:,0]<x.max())&(hi[:,0]>x.min())&(lo[:,1]<y.max())&(hi[:,1]>y.min())
        for i in np.where(keep)[0]:
            left,right=np.searchsorted(x[0],[lo[i,0],hi[i,0]])
            bottom,top=np.searchsorted(y[:,0],[lo[i,1],hi[i,1]])
            if left>=right or bottom>=top:continue
            sl=np.s_[bottom:top,left:right]
            m=s[i].copy()
            m[:,2]=1
            if abs(np.linalg.det(m))<1e-9:continue
            b=np.stack([x[sl],y[sl],np.ones_like(x[sl])],-1)@np.linalg.inv(m)
            w=b/s[i,:,2]
            z=1/w.sum(-1)
            use=(b.min(-1)>=0)&(z<hits[sl])
            hits[sl][use]=z[use]
            ids[sl][use]=i//17280 if key=='Ridges' else (3 if key=='Grove' else 4)
            tex[sl][use]=(w[use]@t[i])*z[use,None]
    return hits,ids,tex

def fy_field(layer,h):
    # Identical cyclic field to the vertical remap of the ART27 forest crop in paint.py.
    w=32
    field=np.random.default_rng(271+layer).standard_normal((11,w)).astype('f')
    return cv2.resize(np.pad(field,((0,0),(2,2)),mode='wrap'),((w+4)*256,h),interpolation=cv2.INTER_CUBIC)[:,512:-512]

def forest_rows(u,v,k):
    h=1024 if k==2 else 512
    local_y=(v*2 if k==2 else 4*(v-.5)-k)
    xi=np.clip((8192*u).astype(int),0,8191)
    yi=np.clip((local_y*h).astype(int),0,h-1)
    fy=fields[k][yi,xi]
    raw=510*yi/(h-1)+62*k+15*np.sin(30*np.pi*(xi/8191-.5))+3*fy
    flip=np.floor(raw/245).astype(int)%2==1
    real=438+np.where(flip,489-raw%490,raw%490)
    return raw,flip,real
fields=[fy_field(k,h) for k,h in enumerate((512,512,1024))]
def percent(q):return round(float(100*np.mean(q)),2)
yy,xx=np.mgrid[155:251,820:1111]+.5
depth,layer,coords=backproject('Orbit180',xx,yy)
u,v=coords.transpose(2,0,1)
print('Orbit180 x820..1110 y155..250; counts sky/near/mid/far/grove/other')
print([int((layer==k).sum()) for k in range(-1,5)])
far=layer==2
raw,flip,row=forest_rows(u,v,2)
print('Far depth m, pre-reflection source rows and reflected ART27 row range')
for data in [depth,raw,row]:
    print(np.percentile(data[far],[0,50,100]).round(3).tolist())
same=far[:-1]&far[1:]
dv=np.diff(v,axis=0)[same]
print('far pixels flipped %, negative GLB delta V for consecutive far pixels %',percent(flip[far]),percent(dv<0))
for x in [840,890,952,1010,1080]:
    print('x',x,'screen Y / layer / depth m / reflected ART27 row')
    print([(y,int(layer[y-155,x-820]),round(float(depth[y-155,x-820]),2),
        round(float(row[y-155,x-820]),2) if far[y-155,x-820] else None) for y in [155,175,195,215,235,250]])
print('Per view, visible far layer samples outside ART27 front core and beyond front blend, in percent')
for name in ['A','Wide','Short','Wide_lock','Short_lock']+['Orbit%03d'%a for a in range(0,360,30)]:
    y,x=np.mgrid[22:406:8,4:1920:8]+.5
    distance,k,tex=backproject(name,x,y)
    far_strip=k==2
    azi=abs(tex[...,0][far_strip]-.5)
    raw,flip,real=forest_rows(tex[...,0][far_strip],tex[...,1][far_strip],2)
    print(name,len(azi),percent(azi>.123),percent(azi>=.165),percent((azi>=.165)&flip))
print('At each layer, crest vs nominal fog centre correlation and 5-95% elevation swing in atlas rows')
for k,q in enumerate(np.split(uv,3)):
    line=q[::10,0,1]
    trace=(line*2 if k==2 else 4*(line-.5)-k)
    c=np.interp(np.linspace(0,1,8192),np.linspace(0,1,1729),np.r_[trace,trace[0]])[None,:].astype('f')
    f=cv2.GaussianBlur(np.tile(c,3),(0,1),44)[:,8192:16384]
    a=np.linspace(-np.pi,np.pi,8192)
    centre=f[0]+[.138,.129,.065][k]+.033*np.sin(a*9+k)
    use=abs(a)>.165*2*np.pi
    print(k,round(float(np.corrcoef(centre[use],c[0,use])[0,1]),3),
          np.percentile(centre[use]*fields[k].shape[0],[5,95]).round(2).tolist())
print('Atlas row change per screen pixel, same-layer consecutive pairs, p10/50/90, at Orbit180')
y,x=np.mgrid[72:410,0:1920]+.5
_,layer,t=backproject('Orbit180',x,y)
dy_tex=np.diff(t[:,:,1],axis=0)*2048
for k in range(3):
    good=(layer[:-1]==k)&(layer[1:]==k)
    print('layer',k,good.sum(),'negative percent',percent(dy_tex[good]<0),'rows/px',np.percentile(dy_tex[good],[10,50,90]).round(3).tolist())
print('All UE05 Grove tip deltas from base midpoint in cm')
trees,_=glb('Grove')
lift=100*(trees[:,1,2]-.5*(trees[:,0,2]+trees[:,2,2]))
print(len(lift),'min, max',round(float(lift.min()),3),round(float(lift.max()),3),'nonpositive',int((lift<=0).sum()))
print('Top-down radius median brightness (720 angles)')
p=np.asarray(Image.open(shots/'Plan.png').convert('RGB'),float)@[.2126,.7152,.0722]
a=np.linspace(0,np.pi*2,720,endpoint=False)
for r in [580,590,595,599,601,605,610,620,640]:
    rad=960*r/(1800*np.tan(np.radians(34)))
    b=p[np.rint(540+rad*np.sin(a)).astype(int),np.rint(960+rad*np.cos(a)).astype(int)]
    print(r,round(float(np.median(b)),2))
