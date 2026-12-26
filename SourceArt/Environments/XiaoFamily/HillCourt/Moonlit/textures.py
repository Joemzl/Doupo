"""ENV-02. Original procedural albedo and wrapped matte. Run with Python 3.12."""
from pathlib import Path
import numpy as np, cv2, math
from PIL import Image
out=Path(__file__).resolve().parents[5]/'Saved'/'Studio'/'Input'
out.mkdir(exist_ok=True,parents=True)
rng=np.random.default_rng(231227)
def noise(w,h,x,y):
    a=rng.normal(size=(max(2,int(y)),int(x)+4)).astype('f')
    a[:,:4]=a[:,-4:]
    return cv2.resize(a,(w+4*(w//x),h),interpolation=cv2.INTER_CUBIC)[:,2*(w//x):2*(w//x)+w]
def save(name,a):
    Image.fromarray(np.clip(a,0,255).astype('uint8')).save(out/('T_'+name+'.png'))
def sky():
    w,h=8192,2048
    x=np.arange(w,dtype='f')[None,:]
    y=np.arange(h,dtype='f')[:,None]
    t=(x/w-.5)*math.tau
    # top and bottom slopes +/- pi/4
    pic=np.zeros((h,w,3),'f')
    for j,colors in enumerate(zip([4,10,33],[8,27,72],[22,61,131],[99,161,221],[60,103,166],[12,32,65],[6,15,36])):
        pic[:,:,j]=np.interp(y[:,0],[0,540,912,1100,1230,1470,2047],colors)[:,None]
    a=sum(noise(w,h,2**i,2**(i-1))*0.68**(i-4) for i in range(4,12))
    mist=sum(noise(w,h,2**i,2**i)*.62**(i-5) for i in range(5,12))
    pic+=np.clip(a*.5+mist*.24-.36,0,2)[:,:,None]*[6,11,19]
    for i in range(5900):
        sx,sy=int(rng.uniform(0,w)),int(rng.uniform(0,996))
        size=rng.random()**6
        cv2.circle(pic,(sx,sy),int(1.15*size),tuple(v*(.4+.6*size) for v in (181,216,255)),-1)
        if size>.96:
            cv2.line(pic,(sx-2,sy),(sx+2,sy),(103,155,210))
            cv2.line(pic,(sx,sy-3),(sx,sy+3),(125,173,215))
    for k in range(6):
        line=1052+k*75+np.sin(t*(10+k)+k)*25
        if k==0:
            line-=np.maximum(0,136-abs(x-4810)*.82)+np.maximum(0,58-abs(x-4345)*.56)
        for i in range(5,13):
            line+=noise(w,1,2**i,1)*27*.57**(i-5)
        if k<3:
            line+=noise(w,1,128,1)*9+noise(w,1,2048,1)*2.4
        else:
            line+=np.minimum(0,noise(w,1,4096,1))*4
        dy=y-line
        # directional ridges below the skyline
        face=np.clip((np.roll(line,-7,axis=1)-np.roll(line,7,axis=1))*.055, -1,1)
        relief=(face*11+mist*4+a*6)*np.exp(-np.maximum(0,dy)/81)
        if k<2:
            # layered, oblique narrow ridges break up the smooth noise
            ridge=np.zeros((h,w),'f')
            for sl in (1,-1):
                row=noise(w,1,512,1)[0]*11+noise(w,1,1536,1)[0]*5
                ridge+=row[((x+sl*y*.6).astype('i')%w)]*np.clip(face*sl+.22,0,1)
            relief+=ridge*np.exp(-np.maximum(0,dy)/46)
        if k==0: relief+=np.maximum(0,1-np.abs(dy+mist*6)/21)*np.clip(1090-line,0,90)
        fog=np.clip((dy+mist*21+a*10-25)/83,0,1)
        for j,(base,light) in enumerate(zip([37,80,143],[126,173,229])):
            val=base*(1-.143*k)+relief*(.59+j*.18)+fog*(light-base)*(.79-.142*k)
            pic[:,:,j]=np.where(dy>=0,val,pic[:,:,j])
    # Bake the approved ART-25 plate into the cylindrical UV range, in linear light.
    root=Path(__file__).resolve().parents[5]
    rel=Path('SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/ART25/Matte/HillCourt_Moonlit_Ridges_120_v01.png')
    plate=root/rel
    if not plate.is_file():plate=root.parent/'ART-25'/rel
    assert plate.is_file(),plate
    import hashlib
    (out/'matte.sha256').write_text(hashlib.sha256(plate.read_bytes()).hexdigest())
    rgb=np.array(Image.open(plate).convert('RGB'),dtype='f')/255
    def linear(a):return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
    def srgb(a):return np.where(a<.0031308,a*12.92,1.055*a**(1/2.4)-.055)
    def blend(axis,edge):
        f=np.clip(np.minimum(axis,axis[::-1])/edge,0,1)
        return f*f*(3-2*f)
    sub=pic[747:1387,2526:5256]
    weight=(blend(np.arange(640,dtype='f'),100)[:,None]*blend(np.arange(2730,dtype='f'),200)[None,:])[:,:,None]
    sub[:]=srgb(linear(np.clip(sub/255,0,1))*(1-weight)+cv2.resize(linear(rgb),(2730,640))*weight)*255
    for i in range(390):
        sx,sy=int(rng.uniform(2710,5000)),int(rng.uniform(818,992))
        if max(pic[sy,sx])<156:
            v=rng.uniform(.5,1)
            cv2.circle(pic,(sx,sy),int(v>.96),tuple(c*v for c in (173,213,255)),-1)
    r=np.hypot(x-w/2-422,y-948)
    q=np.hypot(x-w/2-408,y-936)
    pic+=(np.exp(-r/72)*.53+np.exp(-np.abs(r-38)/9)*.052)[:,:,None]*[100,172,247]
    pic[(r<39)&(q>42)]=[240,255,255]

    # same values and slope at wrap
    for i in range(28):
        avg=(pic[:,i]+pic[:,-i-1])*.5
        for j in [i,-i-1]:pic[:,j]=avg+(pic[:,j]-avg)*(i/28)
    pic[:100]=[4,10,33]
    pic[-220:]=[6,15,36]
    save('Overlook',pic)
def soil():
    w=2048
    y,x=np.indices((w,w),dtype='f')/w*12-6
    r=np.hypot(x,y)
    a=sum(noise(w,w,2**i,2**i)*.84**(i-3) for i in range(3,12))
    b=sum(noise(w,w,2**i,2**i)*.87**(i-5) for i in range(5,12))
    m=np.clip((r+.13*a-3.25)*.42,0,1)
    grain=a*5+b*4+(a>2)*6-(a<-2)*7
    # faint twin runner marks, broken by dust
    grain-=np.clip((.028-abs(abs(x+.008*b)-.155))*1600,0,36)*((y>-2.3)&(y<1.4)&(a<1))
    arr=np.array([180,167,162])+grain[:,:,None]-m[:,:,None]*[106,81,55]
    for u,v,rx,ry in [(-2.65,-3.3,1.04,.74),(-.6,-4.3,1.21,.98),(2.45,-3.8,1.05,1.03)]:
        arr*=1-.53*np.clip(1.4-np.hypot((x-u)/rx,(y-v)/ry),0,1)[:,:,None]
    # dark, cool damp margins, pebbles and scuffs
    arr*=1-(np.clip((r+.15*b-3.5)/2.5,0,1)[:,:,None]*[.34,.24,.08])
    for i in range(3200):
        u,v=rng.integers(4,w-5,2)
        if r[v,u]<2.7 and i%3:continue
        s=int(rng.random()**4*4)+1
        color=arr[v,u]
        cv2.ellipse(arr,(u,v),(s*2,s),-12,0,360,tuple(color*.81),-1)
        cv2.ellipse(arr,(u,v-1),(s,s),-12,0,360,tuple(color*1.22),-1)
    save('Loam',arr)
    n=1024
    y,x=np.indices((n,n),dtype='f')
    warp=noise(n,n,8,6)*5+noise(n,n,16,10)*2
    wood=171+np.sin((x+warp)*.24)*19+noise(n,n,120,6)*26+noise(n,n,512,30)*12+noise(n,n,1024,1024)*6
    save('Grain',np.repeat(wood[:,:,None],3,axis=2))
    facet=157+sum(noise(n,n,2**i,2**i)*.85**(i-3)*16 for i in range(3,11))
    save('Crag',np.repeat(facet[:,:,None],3,axis=2))
if __name__=='__main__':
    sky()
    soil()

