"""Offline seam inspection of immutable UE03 GLBs and actual captured pixels. No engine or device."""
import json,struct,sys
version='UE06' if '--ue06' in sys.argv else 'UE05' if '--ue05' in sys.argv else 'UE04' if '--ue04' in sys.argv else 'UE03'
geometry_only="--geometry-only" in sys.argv
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
src=ROOT/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit'/version
shots=ROOT/'Handoff/ENV03'/('UE06/Pass6D' if version=='UE06' else version)/'Shots'
if geometry_only:shots=ROOT/'Handoff/ENV03'/('UE05' if version=='UE06' else 'UE03')/'Shots'
eyes={v['name']:v for v in json.loads((shots/'eyes.json').read_text())}
f=960/np.tan(np.radians(34))

def mesh(name):
    blob=(src/('SM_'+name+'.glb')).read_bytes()
    n=struct.unpack_from('<I',blob,12)[0]
    gl=json.loads(blob[20:20+n])
    def array(i,width):
        off=gl['bufferViews'][i]['byteOffset']
        length=gl['accessors'][i]['count']*width
        return np.frombuffer(blob,dtype='<f4',offset=28+n+off,count=length).reshape(-1,3,width).astype(float)
    return array(0,3)[:,:,[0,2,1]],array(3,2)

def screen(name,p):
    pose=eyes[name]
    f=960/np.tan(np.radians(pose.get('hfov',68)*.5))
    pitch,yaw=np.radians([pose['pitch'],pose['yaw']])
    d=p-np.array(pose['eye'])*.01
    h=d[...,0]*np.cos(yaw)+d[...,1]*np.sin(yaw)
    x=d[...,1]*np.cos(yaw)-d[...,0]*np.sin(yaw)
    z=d[...,2]*np.cos(pitch)-h*np.sin(pitch)
    depth=h*np.cos(pitch)+d[...,2]*np.sin(pitch)
    return np.stack([960+f*x/depth,540-f*z/depth,depth],-1)

def sample(p,uv,x,y,view='Orbit180'):
    s=screen(view,p)
    sel=(s[:,:,2].min(1)>0)&(s[:,:,0].min(1)<=x)&(s[:,:,0].max(1)>=x)&(s[:,:,1].min(1)<=y)&(s[:,:,1].max(1)>=y)
    results=[]
    for i in np.where(sel)[0]:
        m=s[i].copy()
        m[:,2]=1
        b=np.linalg.solve(m.T,[x,y,1])
        if min(b)<-1e-6:continue
        w=b/s[i,:,2]
        results.append((1/w.sum(),w@uv[i]/w.sum(),int(i)))
    return sorted(results,key=lambda t:t[0])

sky,suv=mesh('Stars')
hills,huv=mesh('Ridges')
tex=np.asarray(Image.open(src/'T_Sky.png'),dtype=float)
rtex=np.asarray(Image.open(src/'T_Summits.png'),dtype=np.uint8)
print('Geometry at y=125, azimuth +Y. Orbit180, left/right of suspected seam.')
for x in [946,950,952,953,955,959]:
    depth,(u,v),face=sample(sky,suv,x,125)[0]
    tx=int(u*tex.shape[1])%tex.shape[1]
    ty=int(v*tex.shape[0])
    assert not sample(hills,huv,x,125)
    print(x,round(depth,2),tx,ty,tex[ty,tx].astype(int).tolist())
print('Sky boundary across columns (native / offline box filter proxy, not cooked mips).')
# Candidate for future procedural generation. Suppress discontinuous low-frequency noise near wrap.
# In production apply the window to the haze term alone, before adding stars.
def edge_test(img):
    vals=[]
    for n in [1,2,4,8,16,32]:
        band=img[883:980]
        delta=np.abs(band[:,:n].mean(1)-band[:,-n:].mean(1))
        vals.append(round(float(np.percentile(delta.mean(1),90)),3))
    return vals
print('source p90 RGB delta widths 1,2,4,8,16,32',edge_test(tex))
window=np.sin(np.linspace(0,np.pi/2,97))**2
trial=tex[:,np.r_[0:97,-97:0],:].copy()
avg=(trial[:,:97]+trial[:,-1:-98:-1])*.5
trial[:,:97]=avg+(trial[:,:97]-avg)*window[None,:,None]
trial[:,-1:-98:-1]=avg+(trial[:,-1:-98:-1]-avg)*window[None,:,None]
print('96px paired border trial in RAM (no file)',edge_test(trial))
for name in [] if geometry_only else ['Orbit150','Orbit180','Orbit210']+[k for k in eyes if k.startswith('Seam')]:
    img=np.asarray(Image.open(shots/(name+'.png')).convert('RGB'),dtype=float)
    a=screen(name,np.array([[0,105.345,11.76]]))[0]
    x=int(round(a[0]))
    s=img[80:158]@[.2126,.7152,.0722]
    step=np.median(abs(np.diff(s,axis=1)),axis=0)
    peak=x-10+np.argmax(step[x-10:x+10])
    print(name,'predicted wrap x',round(a[0],2),'local strongest column',peak,
          'median adjacent delta',round(step[peak],3),'12px side means',
          np.mean(s[:,x-13:x-1]).round(2),np.mean(s[:,x+1:x+13]).round(2))
print('Projected mid-crest top and texture source comparison 3 pixels across (RGB order).')
# Check contour discontinuities between different physical layers. Do not count foliage as a ridge.
for x in [185,244,350,430,470,488,1170,1230,1290,1360,1390]:
    mid=screen('Orbit180',hills[17280:34560:10,0])
    keep=np.where(mid[:,2]>0)[0]
    p=mid[keep[np.argmin(abs(mid[keep,0]-x))]]
    y=int(round(p[1]))
    pairs=[]
    for v in [y-3,y+3]:
        hits=sample(hills,huv,x,v)
        if not hits:continue
        d,(u,w),face=hits[0]
        rgb=rtex[int(w*rtex.shape[0]),int(u*8192)%8192]
        pairs.append((face//17280+1,round(float(w),3),rgb.tolist()))
    print('x,y',x,y,'layer v rgb',pairs)
if not geometry_only:
    print('Top-down edge: radial median luma, Plan pixels by distance from centre')
    plan=np.asarray(Image.open(shots/'Plan.png').convert('RGB'),dtype=float)@[.2126,.7152,.0722]
    phi=np.linspace(0,2*np.pi,720,endpoint=False)
    for r in range(550,651,10):
        radius=f*r/1800
        x=np.rint(960+radius*np.cos(phi)).astype(int)
        y=np.rint(540+radius*np.sin(phi)).astype(int)
        sample_y=plan[y,x]
        print('r',r,'median',round(float(np.median(sample_y)),2),'p25,p75',np.percentile(sample_y,[25,75]).round(2).tolist())
print('Comparison at original UE03 paired azimuths')
for u in [.21,.36,.76,.87]:
    a=(u-.5)*120
    b=360*((1.25-u)/1.5 if u>.5 else (-.25-u)/1.5)
    front=rtex[280:830,int((a/360+.5)*8192),:].ravel()
    back=rtex[280:830,int((b/360+.5)*8192),:].ravel()
    print('azimuths',round(a,1),round(b,1),'channel correlation',round(float(np.corrcoef(front,back)[0,1]),4),
          'red-only correlation',round(float(np.corrcoef(front[::3],back[::3])[0,1]),4))

print('Mid crest higher than distant crest in overlapping projected columns (skyline only, no foliage occlusion).')
for view in [name for name in eyes if name not in ('Up','Plan','Down','EdgeLow')]:
    bounds=[]
    for layer in np.split(hills,3)[1:]:
        s=screen(view,layer[::10,0])
        p=s[s[:,2]>4]
        p=p[np.argsort(p[:,0])]
        bounds.append(np.interp(np.arange(1920),p[:,0],p[:,1]))
    delta=bounds[1]-bounds[0]
    hit=np.where(delta>1)[0]
    parts=np.split(hit,np.where(np.diff(hit)>1)[0]+1)
    print(view,[(int(t[0]),int(t[-1]),round(float(delta[t].max()),1)) for t in parts if len(t)>4])
if geometry_only:sys.exit(0)
# Sample foreground-adjacent high contrast lines at projected layer transitions.
for name in ['A','B220','B170','A_lock','B220_lock','B170_lock','Orbit180']:
    s=np.asarray(Image.open(shots/(name+'.png')).convert('RGB'),dtype=float)@[.2126,.7152,.0722]
    print(name,'median and P95 across projected middle edge')
    mid=screen(name,hills[17280:34560:10,0])
    p=mid[mid[:,2]>4]
    p=p[np.argsort(p[:,0])]
    for a,b in [(390,740),(915,1135),(1160,1420)]:
        x=np.arange(a,b)
        y=np.rint(np.interp(x,p[:,0],p[:,1])).astype(int)
        ok=(y>3)&(y<1076)
        x,y=x[ok],y[ok]
        if len(x):print(a,b,np.percentile(abs(s[y-3,x]-s[y+3,x]),[50,95]).round(2).tolist())
