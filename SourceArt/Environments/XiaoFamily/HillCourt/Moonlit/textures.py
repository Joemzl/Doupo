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
    grain=a*3.6+b*3.1+(a>2)*6-(a<-2)*7
    # faint twin runner marks, broken by dust
    grain-=np.clip((.028-abs(abs(x+.008*b)-.155))*1600,0,36)*((y>-2.3)&(y<1.4)&(a<1))
    arr=np.array([139,147,156])+grain[:,:,None]-m[:,:,None]*[74,62,47]
    for u,v,rx,ry in [(-2.65,-3.3,1.04,.74),(-.6,-4.3,1.21,.98),(2.45,-3.8,1.05,1.03)]:
        arr*=1-.37*np.clip(1.4-np.hypot((x-u)/rx,(y-v)/ry),0,1)[:,:,None]
    # Wind-scoured patches of fine pale gravel.
    edge=np.clip((r-2.6+.16*a+.16*b)/2,0,1)
    crust=(noise(w,w,32,64)+noise(w,w,128,256)*.4+b*.19)
    arr+=np.clip(crust-.39,-1,1)[:,:,None]*edge[:,:,None]*[14,11,6]
    arr-=np.maximum(.2,edge)[:,:,None]*(crust>1.2)[:,:,None]*[9,8,7]
    # dark, cool damp margins, pebbles and scuffs
    arr*=1-(np.clip((r+.15*b-3.5)/2.5,0,1)[:,:,None]*[.34,.24,.08])
    # Wind-worn ochre dust through the cooler shale margin, varied by runoff.
    run=np.clip((np.abs(x-.32*np.sin(y*.89)+a*.092)-1.03)/2.35,0,1)
    arr-=run[:,:,None]*[13,8,2]
    fines=np.clip((b/3+.6)*run,0,1)
    arr+=fines[:,:,None]*[10,6,0]
    for i in range(4600):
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
    facet=171+sum(noise(n,n,2**i,2**i)*.85**(i-3)*6.2 for i in range(3,11))
    save('Crag',np.repeat(facet[:,:,None],3,axis=2))
def paint():
    # Irregular wood grain and lichen scales for mature bark.
    n=1024
    y,x=np.indices((n,n),dtype='f')
    wide=noise(n,n,8,4)*17+noise(n,n,16,8)*9+noise(n,n,32,16)*3
    fine=noise(n,n,256,128)*.82+noise(n,n,512,512)*.37
    scale=noise(n,n,64,32)
    u=x+wide+fine*1.8+scale*3
    vein=np.zeros_like(x)
    fleck=noise(n,n,64,64)+noise(n,n,128,128)*.74+fine*.52
    for k,width in enumerate((53,97,37)):
        band=(u+noise(n,n,16,8)*5+k*14)%width
        vein+=np.exp(-np.abs(band-width*.48)/2.1)*24
        vein-=np.exp(-np.abs(band-width*.36)/1.3)*12
    bark=181+scale*5+fleck*3+noise(n,n,16,8)*13+np.sin(u*.048)*11-vein
    moss=np.clip(noise(n,n,8,8)+fleck*.24-1.03,0,1)
    save('Bark',bark[:,:,None]+moss[:,:,None]*np.array([2,24,-7]))
    # Tiled painted sprays. Multiple leaf sizes, midribs and broken silver-blue tips.
    field=np.zeros((n,n,3),'f')+[167,178,192]
    cloud=noise(n,n,16,16)*8+noise(n,n,32,32)*5
    for _ in range(930):
        x0,y0=rng.uniform(0,n,2)
        phi=rng.uniform(-2.8,-.3)
        length=rng.uniform(38,94)
        base=rng.uniform(157,194)
        for j in range(7):
            a=phi+(-1 if j%2 else 1)*rng.uniform(.43,1.01)
            pos=np.array([x0,y0])+np.array([math.cos(phi),math.sin(phi)])*length*j/9
            d=np.array([math.cos(a),math.sin(a)])*rng.uniform(18,42)
            w=np.array([-d[1],d[0]])*rng.uniform(.14,.33)
            points=np.array([pos,pos+.3*d+w,pos+.63*d+.9*w,pos+d,pos+.65*d-.83*w,pos+.27*d-.95*w])
            ink=base+j*3+rng.uniform(-13,13)
            for ix in ([0,n] if pos[0]<52 else [0,-n] if pos[0]>n-52 else [0]):
                for iy in ([0,n] if pos[1]<52 else [0,-n] if pos[1]>n-52 else [0]):
                    shape=(points+[ix,iy]).astype('i')
                    cv2.fillConvexPoly(field,shape,(ink*.97,ink,ink+7))
                    cv2.fillConvexPoly(field,shape[:4],(ink+10,ink+12,ink+14))
    save('Crown',field+cloud[:,:,None])
def spray():
    # Alpha-tested outer twigs. Broad, grouped brush silhouettes around the solid boughs.
    n=1024
    arr=np.zeros((n,n,4),'uint8')
    arr[:,:,:3]=[40,80,101]
    def stem(base,end,r,tone):
        cv2.line(arr,tuple(np.int32(base)),tuple(np.int32(end)),tuple(map(int,tone))+(255,),r)
    def paint_leaf(p,d,f):
        w=np.array([-d[1],d[0]])*rng.uniform(.23,.38)
        tip=p+d
        ctrl=p+d*.49
        c=np.array([64,116,142])*f
        a=np.int32([p,p+d*.14+w*.71,ctrl+w,p+d*.78+w*.57,tip,p+d*.64-w*.91,p+d*.28-w*.75])
        cv2.fillConvexPoly(arr,a,tuple(map(int,c*.78))+(255,))
        cv2.fillConvexPoly(arr,a[:5],tuple(map(int,c))+(255,))
        stem(p,p+d*.76,2,c*.94)
    base=np.array([512,985])
    for k in range(7):
        a=(k-3)*.34
        v=np.array([math.sin(a),-math.cos(a)])
        r=np.array([-v[1],v[0]])
        h=705-118*abs(k-3)
        start=base+np.array([0,-140 if abs(k-3)>1 else -16])
        tip=start+v*h
        stem(base,start,15,[35,53,61])
        stem(start,tip,9,[37,70,80])
        for j in range(11):
            p=start+v*h*(.16+j*.079)
            d=(v*rng.uniform(.4,.71)+r*((j%2)*2-1)*rng.uniform(.45,.83))*rng.uniform(115,208)
            if min((p+d)[0],(p+d)[1],n-(p+d)[0])<46:continue
            paint_leaf(p,d,rng.uniform(.71,1.13)*(.72+j*.032))
        paint_leaf(tip-v*22,v*rng.uniform(105,155),1.04)
    save('Spray',arr)
if __name__=='__main__':
    sky()
    soil()
    paint()
    spray()
