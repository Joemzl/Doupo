"""UE06 read-only offline diagnostics. No rendering, asset writes or network."""
from pathlib import Path
import json,struct
import cv2
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[3]
src=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE06'
shots=root/'Handoff/ENV03/UE05/Shots' # geometry check before new capture
from banks import forest_coords,fog_planes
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

def forest_rows(u,v,k):
    y=v*2 if k==2 else 4*(v-.5)-k
    y=np.clip(y,0,1)
    _,raw=forest_coords(y,2*np.pi*(u-.5),k)
    return raw,(raw<=0)|(raw>=244),438+raw
def percent(q):return round(float(100*np.mean(q)),2)
if __name__=='__main__':
    yy,xx=np.mgrid[155:251,820:1111]+.5
    depth,layer,coords=backproject('Orbit180',xx,yy)
    u,v=coords.transpose(2,0,1)
    print('Orbit180 x820..1110 y155..250; counts sky/near/mid/far/grove/other')
    print([int((layer==k).sum()) for k in range(-1,5)])
    far=layer==2
    raw,flip,row=forest_rows(u,v,2)
    print('Far depth m, source rows in patch and absolute ART27 row range')
    for data in [depth,raw,row]:
        print(np.percentile(data[far],[0,50,100]).round(3).tolist())
    same=far[:-1]&far[1:]
    dv=np.diff(v,axis=0)[same]
    print('far pixels out of range %, negative GLB delta V for consecutive far pixels %',percent(flip[far]),percent(dv<0))
    for x in [840,890,952,1010,1080]:
        print('x',x,'screen Y / layer / depth m / direct ART27 row')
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
    print('Atlas row change per screen pixel, same-layer consecutive pairs, p10/50/90, at Orbit180')
    y,x=np.mgrid[72:410,0:1920]+.5
    _,layer,t=backproject('Orbit180',x,y)
    dy_tex=np.diff(t[:,:,1],axis=0)*2048
    for k in range(3):
        good=(layer[:-1]==k)&(layer[1:]==k)
        print('layer',k,good.sum(),'negative percent',percent(dy_tex[good]<0),'rows/px',np.percentile(dy_tex[good],[10,50,90]).round(3).tolist())
    print('All UE06 Grove tip deltas from base midpoint in cm')
    trees,_=glb('Grove')
    lift=100*(trees[:,1,2]-.5*(trees[:,0,2]+trees[:,2,2]))
    print(len(lift),'min, max',round(float(lift.min()),3),round(float(lift.max()),3),'nonpositive',int((lift<=0).sum()))
