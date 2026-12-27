"""Paint original tiling modulation and a UV sky on the A01 night vault."""
from a01 import ROOT, OUT, np
from hashlib import sha256

def reference(name,sha):
    rel='SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/ART27/Materials/HillCourt_Moonlit_'+name+'_ART27_v01.png'
    path=ROOT/rel
    if not path.exists():path=ROOT.parent/'ART-27'/rel
    assert sha256(path.read_bytes()).hexdigest().startswith(sha),name
    return np.asarray(Image.open(path).convert('RGB'),dtype='f')

def repeat(src,width=28):
    # Match opposite texels in the small border band; vertical grain stays vertical.
    tile=src.copy()
    for a in (tile,tile.swapaxes(0,1)):
        m=(a[0]+a[-1])*.5
        for i in range(width):
            t=(1-i/width)**2
            a[i]=a[i]*(1-t)+m*t
            a[-i-1]=a[-i-1]*(1-t)+m*t
    return tile

def detail(src,n=1024):
    tile=cv2.resize(src,(n,n),interpolation=cv2.INTER_CUBIC)
    return repeat(tile-tile.mean((0,1)))
from banks import forest_coords, fog_planes, blend_zones
import cv2
from PIL import Image

def paint():
    rng=np.random.default_rng(803)
    def noise(x,y,size):
        src=rng.standard_normal((y,x)).astype('float32')
        return cv2.resize(src,size,interpolation=cv2.INTER_CUBIC)
    def save(key,data):
        Image.fromarray(np.clip(data,0,255).astype('uint8')).save(OUT/('T_'+key+'.png'))
    surfaces=reference("Surfaces","dd8597c88313")
    rock=detail(surfaces[627:,:627])
    bark=detail(surfaces[627:,627:])
    cedar=detail(surfaces[:627,627:])
    rope=detail(surfaces[:72,:627])
    ridge=reference("Ridges","ad5fd13b9d24")
    # Half-height reserved for ART27 front and A01 rear. No flipped panorama.
    def cyclic(w,h,W,H,seed):
        f=np.random.default_rng(seed).standard_normal((h,w)).astype('f')
        arr=cv2.resize(np.pad(f,((0,0),(2,2)),mode='wrap'),((w+4)*(W//w),H),interpolation=cv2.INTER_CUBIC)
        return arr[:,2*(W//w):-2*(W//w)]
    a=np.linspace(-.5,.5,8192)
    u=np.clip(.5+3*a,0,1)
    scan=cv2.resize(ridge,(2172,1024),interpolation=cv2.INTER_CUBIC)
    atlas=scan[:,np.rint(u*2171).astype(int)]
    lum=atlas.mean(axis=2,keepdims=True)
    rear=(1-blend_zones(a*2*np.pi)[:,0])[None,:,None].astype('f')
    haze=np.array([75,115,164],dtype='f')
    atlas=(atlas*.83+lum*.17)*.75+haze*.25
    # Local relief from the insides of painted rock faces and forest slopes.
    # Valley banks are independent of the skyline. Trace positions only clip fog outside the rock.
    from mountains import traces,height_grid
    from panorama import sections,enrich
    images=sections(reference)
    def massif(k,height):
        width=8192
        y=np.linspace(0,1,height,dtype='f')[:,None]
        angle=(a*2*np.pi).astype('f')[None,:]
        crest=np.interp(a+.5,np.linspace(0,1,len(traces[k])),traces[k]).astype('f')[None,:]
        delta=y-crest
        if k!=2:
            z=5.7-y*21.
        else:
            # Front layer uses its preserved ART27 angular mapping; invert the
            # original six control rows at each azimuth for physical haze height.
            table=height_grid[k]
            z=np.empty((height,width),dtype='f')
            for xi,index in enumerate(np.linspace(0,len(table)-1,width)):
                j=min(int(index),len(table)-2)
                t=index-j
                rows=table[j]*(1-t)+table[j+1]*t
                assert np.all(np.diff(rows[:,0])>0)
                z[:,xi]=np.interp(y[:,0],rows[:,0],rows[:,1])
        # All samples are inside ART27 body material. High pass removes any existing horizon.
        forest=ridge[438:683]
        cliff=surfaces[627:,0:627].mean(2)
        forest=forest.mean(2)
        def grain(src,blur):
            residual=src-cv2.GaussianBlur(src,(0,0),blur)
            return residual/np.maximum(residual.std(),.3)
        fx=cyclic(64,9,width,height,97+k)
        fy=cyclic(32,11,width,height,271+k)
        def project(img,u,v):
            return cv2.remap(img,(u+fx*4).astype('f'),(v+fy*3).astype('f'),
                             cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        u=angle*width/(2*np.pi)
        # Tie rock shear direction and forest frequency to each depth layer.
        strata=project(grain(cliff,19),u*.77+y*275+437*k,820*y-.25*u+210*k)
        bx,by=forest_coords(y,angle,k)
        leaf_detail=grain(forest,12)
        margin=np.sin(np.linspace(0,np.pi/2,59))**2
        ends=(leaf_detail[:,:59]+leaf_detail[:,-1:-60:-1])*.5
        for border in (leaf_detail[:,:59],leaf_detail[:,-1:-60:-1]):
            border[:]=ends+(border-ends)*margin
        # U wraps periodically. V stays in range and is strictly increasing even at the joins.
        brush=cv2.remap(leaf_detail,np.broadcast_to(bx,by.shape).copy(),by,
                        cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
        deep=cyclic(32,5,width,height,889+k)
        plane=np.clip(.38+.32*np.sin(angle*7+1.32*k)+.23*deep+.14*fy,0,1)
        face=(strata*13+fx*4)*plane+brush*(1-plane)*10
        lights=13*np.sin(12*angle+k+3*y)+5*deep
        base=np.array([[29,64,103],[42,84,131],[58,102,155]],dtype='f')[k]
        col=base+(face+lights)[:,:,None]*np.array([.72,.93,1.],dtype='f')
        # Remove elongated residuals from the flanks. Keep upright brush at a
        # common aspect ratio, using the lateral forest as the shoulder underpaint.
        weight=(1-blend_zones(a*2*np.pi)[:,0]).astype('f')[None,:]
        height_row=304-z*[13,9,7][k]+6*np.sin(angle*6)
        h=np.clip(height_row,262,356)
        src=images[1]
        ux=np.broadcast_to((a+.5)*3.0*(src.shape[1]-1),delta.shape).astype('f')
        uy=(h*(src.shape[0]-1)/360).astype('f')
        low=cv2.remap(src,ux,uy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
        # Only low-contrast granular interior detail. No copied skyline or directional tips.
        small=low.mean(2)
        detail_band=small-cv2.GaussianBlur(small,(0,0),6)
        # Never repeat the row of a pine at a high peak. Taper contrast in
        # the valid rows before hitting either limit. At the +/-60 degree
        # wrap of the grain, also leave a quiet margin wider than the filter.
        def soft(value):
            t=np.clip(value,0,1)
            return t*t*(3-2*t)
        phase=(a+.5)*3*(src.shape[1]-1)%src.shape[1]
        seam=soft((np.minimum(phase,src.shape[1]-phase)-18)/62)
        ends=soft(np.minimum(height_row-262,356-height_row)/14)
        detail_band*=ends*seam[None,:]
        assert np.all(detail_band[ends==0]==0)
        wash=np.array([[19,44,78],[29,64,101],[47,89,138]],'f')[k]
        backing=wash+(detail_band*.68+.27*lights+deep*2)[:,:,None]
        col=col*(1-weight[:,:,None])+backing*weight[:,:,None]
        col=enrich(col,k,a*2*np.pi,z,images)
        center,drift=fog_planes(angle,k)
        # Low-frequency cloud banks drift through slopes. Vary density and break
        # the veil, not its direction. A narrow ramp keeps crests clear.
        d=z-center
        depth=.83+.35*drift
        eddy=cyclic(64,45,width,height,651+k)
        vapor=cyclic(128,78,width,height,675+k)
        band=np.exp(-((d+.115*eddy)/depth)**2)
        density=np.clip(.11+.65*drift+.129*eddy+.077*vapor,0,.78)
        amount=band*density+.28*np.exp(-((d+1.35+.195*fy)/.63)**2)*(1-drift)
        amount*=np.clip(delta/(.009 if k!=2 else .019),0,1)
        # Stagger discontinuous ribbons with broad cushions in world space,
        # no vertical tie to any rock vertex.
        bank_z=[-1.52,-1.05,-.35][k]+.56*np.sin(angle*4+2*k)+.39*np.cos(angle*8-1.7*k)
        amp=np.clip(.32+.21*np.cos(angle*6+2*k)+.15*np.sin(angle*3-1.4*k)+.11*deep+.045*eddy,.06,.59)
        wisps=np.exp(-((z-bank_z+.20*eddy+.04*vapor)/[.95,1.38,1.80][k])**2)
        soft=amp*wisps+.13*np.exp(-((z-bank_z+1.7+.17*eddy)/1.43)**2)
        amount=amount*(1-weight)+weight*soft
        mist=np.array([[98,146,185],[131,178,212],[121,164,205]],dtype='f')[k]
        result=col*(1-amount[:,:,None])+mist*amount[:,:,None]
        result[:,:8]=result[:,-1:-9:-1]=(result[:,:8]+result[:,-1:-9:-1])*.5
        return result.astype('f')
    atlas=atlas*(1-rear)+massif(2,1024)*rear
    save('Summits',np.concatenate((atlas,massif(0,512),massif(1,512))))
    save("Bark",198+bark*.86)
    n=1024
    y,x=np.mgrid[:n,:n].astype('f')/n
    f=lambda a,b:noise(a,b,(n,n))
    t=x+.006*f(23,4)+.002*f(83,13)+.011*np.sin(8*y+x*5)
    wood=205+11*f(72,5)+16*f(240,19)+9*f(488,81)+7*np.sin(t*643)+10*np.sin(t*441)
    wood-=22*(np.sin(260*t+f(23,10))>.93)+10*np.abs(f(650,500))
    for cx,cy in [(.31,.58),(.61,.27),(.9,.8),(.75,.61)]:
        r=np.hypot((x-cx)*2,y-cy)
        wood+=np.exp(-730*r*r)*(48*np.sin(338*r)-32)
    end=212+13*np.sin(np.hypot(x-.57,y-.48)*228+1.2*f(8,7))+8*f(160,153)
    cord=221+20*np.cos(2*np.pi*(x*178+y*3))+8*f(950,23)+6*f(350,110)
    cloth=225+12*f(128,150)+6*f(743,400)
    atlas=np.repeat(np.block([[wood,cord],[cloth,end]])[:,:,None],3,axis=-1)
    atlas[:n,:n]+=cedar*1.06
    # Tube UV runs eight turns, 96 diagonal plies per helix length.
    strand=rope[(y*1023).astype(int),((x*12%1)*1023).astype(int)]
    atlas[:n,n:]+=strand*.76
    save('Cedar',atlas)
    stone=211+13*f(10,11)+10*f(44,35)+8*f(170,154)+6*f(720,760)
    stone-=np.clip(1-abs(f(8,8)+.14*f(38,37))/.018,0,1)*21
    shear=(x+.32*y+.008*np.sin(y*14+x*17))*n
    strata=cv2.remap(rock,shear.astype('f'),((y+.076*x)*n).astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    save('Stone',(stone[:,:,None]*np.array([.96,.98,1]))+strata*1.16)
    n=2048
    y,x=np.mgrid[:n,:n].astype('f')/n
    earth=220+6*f(12,14)+6*f(33,35)+7*f(72,97)+6*f(238,284)+7*f(750,770)+7*f(n,n)
    rr=np.hypot(x-.5,y-.5)
    earth-=np.maximum(f(75,81),0)*np.clip((rr-.29)*7,0,1)*16
    for i in range(160):
        u,v=rng.uniform(.13,.87,2)
        cv2.ellipse(earth,(int(u*n),int(v*n)),(int(rng.uniform(18,105)),int(rng.uniform(3,11))),
                    int(rng.uniform(-70,60)),90,220,int(rng.uniform(151,206)),1)
    sand=detail(reference('Sandstone','af1d241f6475'),n)
    grain=cv2.remap(sand,(x*5*n).astype('f'),(y*5*n).astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    edge=np.clip((rr-.406+.013*f(33,35)+.007*f(77,84))/.073,0,1)
    soil=earth[:,:,None]*np.array([.98,.98,1])+grain*1.04
    # Quiet mineral warmth and worn breaks. A separate seed preserves the approved sky.
    terrain=np.random.default_rng(332)
    shell=np.clip((rr-.31)*4.1,0,1)
    pore=np.zeros((n,n),dtype='f')
    patch=np.zeros_like(pore)
    for i in range(84):
        a=terrain.uniform(0,2*np.pi)
        r=terrain.uniform(.18,.49)
        loc=np.array([.5+r*np.cos(a),.5+r*np.sin(a)])*n
        for j in range(terrain.integers(8,38)):
            xx,yy=np.rint(loc+terrain.normal(0,[53,15])).astype(int)
            size=int(terrain.integers(1,6))
            cv2.ellipse(pore,(xx,yy),(size,1+size//2),float(terrain.uniform(-30,45)),0,360,-34, -1)
            cv2.line(pore,(xx-size,yy),(xx+1,yy-1),16,1)
        if i%5==0:
            p=loc.astype(int)
            axis=terrain.uniform(-3.14,3.14)
            for j in range(13):
                axis+=terrain.uniform(-.75,.75)
                q=p+(terrain.uniform(4,17)*np.array([np.cos(axis),np.sin(axis)])).astype(int)
                cv2.line(pore,tuple(p),tuple(q),-31,1+(j<5))
                if j==4:
                    cv2.line(pore,tuple(p),tuple(p+[16,19]),-24,1)
                p=q
    for j in range(114):
        a=terrain.uniform(0,2*np.pi)
        radius=terrain.uniform(.355,.489)
        pt=((.5+radius*np.cos(a))*n,(.5+radius*np.sin(a))*n)
        angle=terrain.uniform(0,2*np.pi)
        e=np.array([np.cos(angle),np.sin(angle)])
        b=e[::-1]*[1,-1]
        coords=np.rint(pt+terrain.uniform(5,12)*np.array([-e,b*.38,e*1.31,-b*.49])).astype('int32')
        cv2.fillConvexPoly(patch,coords,float(terrain.uniform(.3,.87)))
    wear=cv2.GaussianBlur(pore,(3,3),.55)
    soil+=wear[:,:,None]*(.69+shell*.31)[:,:,None]
    soil=soil*(1-patch[:,:,None])+patch[:,:,None]*np.array([146,158,101])
    loam=soil*(1-edge[:,:,None]*[.146,.078,.086])
    # Match a narrow border at the cardinal points where the apron exceeds one UV tile.
    for arr in (loam,loam.swapaxes(0,1)):
        ends=(arr[:28]+arr[:-29:-1])*.5
        ramp=np.sin(np.linspace(0,np.pi/2,28))[:,None,None]**2
        for part in [arr[:28],arr[:-29:-1]]:
            part[:]=ends+(part-ends)*ramp
    save('Loam',loam)

    w,h=4096,2048
    y,x=np.mgrid[:h,:w].astype('f')
    alt=(.5-y/h)*np.pi
    horizon=np.exp(-np.maximum(alt+.035,0)*5.4)
    halo=np.hypot(x/w-.5-np.arctan2(16.8,54)/(2*np.pi),(.5-y/h-.041)*.5)
    stars=np.zeros_like(horizon)
    for i in range(6900):
        u,v=rng.integers(w),rng.integers(95,980)
        r=int(rng.choice([0,0,0,0,1]))
        value=float(rng.uniform(23,126))
        cv2.circle(stars,(int(u),int(v)),r,value)
        if u<r or u>=w-r:cv2.circle(stars,(int(u+w if u<r else u-w),int(v)),r,value)
    # Wrap the actual star stamps and filter horizontally across the seam.
    # Keep seeded cloud noise in the central field. Blend the border before adding stars.
    stars=cv2.GaussianBlur(np.pad(stars,((0,0),(5,5)),mode='wrap'),(5,5),.84)[:,5:-5]
    haze=noise(64,62,(w,h))*2+noise(112,230,(w,h))*1.5
    window=np.sin(np.linspace(0,np.pi/2,97))**2
    mean=(haze[:,:97]+haze[:,-1:-98:-1])*.5
    for edge in (haze[:,:97],haze[:,-1:-98:-1]):
        edge[:]=mean+(edge-mean)*window
    for edge in (haze[:,:36],haze[:,-1:-37:-1]):
        edge[:]*=np.sin(np.linspace(0,np.pi/2,36))**2
    sky=np.stack([6+63*horizon,15+97*horizon,43+134*horizon],2)
    sky+=(haze+stars)[:,:,None]+(np.exp(-halo*98)*111)[:,:,None]*np.array([.63,.83,1])
    sky[:,-1]=sky[:,0]
    save('Sky',sky)
