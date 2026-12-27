"""Paint original tiling modulation and a UV sky on the A01 night vault."""
from a01 import OUT, np
import cv2
from PIL import Image

def paint():
    rng=np.random.default_rng(803)
    def noise(x,y,size):
        src=rng.standard_normal((y,x)).astype('float32')
        return cv2.resize(src,size,interpolation=cv2.INTER_CUBIC)
    def save(key,data):
        Image.fromarray(np.clip(data,0,255).astype('uint8')).save(OUT/('T_'+key+'.png'))
    n=1024
    y,x=np.mgrid[:n,:n].astype('f')/n
    f=lambda a,b:noise(a,b,(n,n))
    t=x+.006*f(23,4)+.002*f(83,13)+.011*np.sin(8*y+x*5)
    wood=205+14*f(72,5)+16*f(240,19)+9*f(488,81)+7*np.sin(t*643)+10*np.sin(t*441)
    wood-=36*(np.sin(260*t+f(23,10))>.93)+10*np.abs(f(650,500))
    for cx,cy in [(.31,.58),(.61,.27),(.9,.8),(.75,.61)]:
        r=np.hypot((x-cx)*2,y-cy)
        wood+=np.exp(-730*r*r)*(48*np.sin(338*r)-32)
    end=212+13*np.sin(np.hypot(x-.57,y-.48)*228+1.2*f(8,7))+8*f(160,153)
    cord=221+20*np.cos(2*np.pi*(x*178+y*3))+8*f(950,23)+6*f(350,110)
    cloth=225+12*f(128,150)+6*f(743,400)
    save('Cedar',np.repeat(np.block([[wood,cord],[cloth,end]])[:,:,None],3,axis=-1))
    stone=211+13*f(10,11)+10*f(44,35)+8*f(170,154)+6*f(720,760)
    stone-=np.clip(1-abs(f(8,8)+.14*f(38,37))/.018,0,1)*21
    save('Stone',stone[:,:,None]*np.array([.96,.98,1]))
    n=2048
    y,x=np.mgrid[:n,:n].astype('f')/n
    earth=220+6*f(12,14)+7*f(33,35)+9*f(72,97)+9*f(238,284)+7*f(750,770)+7*f(n,n)
    rr=np.hypot(x-.5,y-.5)
    earth-=np.maximum(f(75,81),0)*np.clip((rr-.29)*7,0,1)*16
    for i in range(160):
        u,v=rng.uniform(.13,.87,2)
        cv2.ellipse(earth,(int(u*n),int(v*n)),(int(rng.uniform(18,105)),int(rng.uniform(3,11))),
                    int(rng.uniform(-70,60)),90,220,int(rng.uniform(151,206)),1)
    save('Loam',earth[:,:,None]*np.array([.95,.97,1]))
    w,h=4096,2048
    y,x=np.mgrid[:h,:w].astype('f')
    alt=(.5-y/h)*np.pi
    horizon=np.exp(-np.maximum(alt+.035,0)*5.4)
    halo=np.hypot(x/w-.5-np.arctan2(16.8,54)/(2*np.pi),(.5-y/h-.041)*.5)
    stars=np.zeros_like(horizon)
    for i in range(4100):
        u,v=rng.integers(w),rng.integers(95,980)
        cv2.circle(stars,(int(u),int(v)),int(rng.choice([0,1,1,1,2])),float(rng.uniform(48,204)))
    stars=cv2.GaussianBlur(stars,(5,5),.65)
    haze=noise(64,62,(w,h))*2+noise(112,230,(w,h))*1.5
    sky=np.stack([8+57*horizon,16+78*horizon,44+104*horizon],2)
    sky+=(haze+stars)[:,:,None]+(np.exp(-halo*87)*63)[:,:,None]*np.array([.63,.83,1])
    save('Sky',sky)
