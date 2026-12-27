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
    # Extend ART27 over the rear with a reverse, broad low-contrast shoulder, not three repetitions.
    # Blend both joins on the flank, keeping the original centre scale and unbent snow lines.
    a=np.linspace(-.5,.5,8192)
    u=np.where(abs(a)<=1/6,.5+3*a,np.where(a>0,1.25-1.5*a,-.25-1.5*a))
    scan=cv2.resize(ridge,(2172,1024),interpolation=cv2.INTER_CUBIC)
    atlas=scan[:,np.rint(u*2171).astype(int)]
    lum=atlas.mean(axis=2,keepdims=True)
    rear=np.clip((abs(a)-.115)*10,0,1)[None,:,None].astype('f')
    haze=np.array([75,115,164],dtype='f')
    atlas=(atlas*.83+lum*.17)*(.75-.25*rear)+haze*(.25+.25*rear)
    atlas[:,0]=atlas[:,-1]
    save('Summits',atlas)
    save("Bark",201+bark*1.12)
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
    save('Stone',(stone[:,:,None]*np.array([.96,.98,1]))+rock*1.10)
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
    grain=cv2.remap(sand,(x*3.5*n).astype('f'),(y*3.5*n).astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    edge=np.clip((rr-.406+.013*f(33,35)+.007*f(77,84))/.073,0,1)
    soil=earth[:,:,None]*np.array([.98,.98,1])+grain*1.04
    save('Loam',soil*(1-edge[:,:,None]*[.18,.09,.095]))
    w,h=4096,2048
    y,x=np.mgrid[:h,:w].astype('f')
    alt=(.5-y/h)*np.pi
    horizon=np.exp(-np.maximum(alt+.035,0)*5.4)
    halo=np.hypot(x/w-.5-np.arctan2(16.8,54)/(2*np.pi),(.5-y/h-.041)*.5)
    stars=np.zeros_like(horizon)
    for i in range(6900):
        u,v=rng.integers(w),rng.integers(95,980)
        cv2.circle(stars,(int(u),int(v)),int(rng.choice([0,0,0,0,1])),float(rng.uniform(25,152)))
    stars=cv2.GaussianBlur(stars,(5,5),.65)
    haze=noise(64,62,(w,h))*2+noise(112,230,(w,h))*1.5
    sky=np.stack([6+63*horizon,15+97*horizon,43+134*horizon],2)
    sky+=(haze+stars)[:,:,None]+(np.exp(-halo*98)*111)[:,:,None]*np.array([.63,.83,1])
    sky[:,-1]=sky[:,0]
    save('Sky',sky)
