import numpy as np
from panorama import profiles
import hashlib
from pathlib import Path
if hashlib.sha256((Path(__file__).resolve().parents[3]/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE06/SM_Ridges.glb').read_bytes()).hexdigest()!='5bf9ad8c69aeb33ab9510de6b3ff228bf23d30f30b128ff2c98d5ea24b4ee976':
    raise SystemExit('Historical Pass6B analysis requires the 2910b74 sources. For Pass6D run final06.py.')
from probe06 import eyes,backproject
y,x=np.mgrid[80:391,400:1771]+.5
d,l,t=backproject('Orbit180',x,y)
pitch=np.radians(eyes['Orbit180']['pitch'])
z=d*(np.sin(pitch)+(540-y)*np.tan(np.radians(34))*np.cos(pitch)/960)+eyes['Orbit180']['eye'][2]*.01
angle=(360*(t[:,:,0]-.5))%360
a,b,xx,h,g=profiles[1]
top=np.interp((angle-a)/(b-a)*1080,xx,h)
woods=np.interp((angle-a)/(b-a)*1080,xx,g)
lo=np.where(l==0,woods-5,np.where(l==1,top+.62*(woods-top),top))
hi=np.where(l==0,woods+85,np.where(l==1,woods-6,top+.62*(woods-top)))
Y=lo+(np.choose(l.clip(0,2),[.65,1.85,4.85])-z)*np.choose(l.clip(0,2),[14,11,10])
print('x: y-start..end / layer / az / world Z m / native 04 x,y range (before blend)')
for sx in (420,560,680,775,850,910,948,1010,1110,1260,1720):
    ix=sx-400
    out=[]
    for idx in np.split(np.arange(len(l)),np.where(np.diff(l[:,ix]))[0]+1):
        i,j=idx[0],idx[-1]
        k=l[i,ix]
        if k not in (0,1,2) or len(idx)<7: continue
        az=angle[i,ix]
        out.append('%d-%d L%d %.1f Z%.1f~%.1f x%d y%d~%d'%(i+80,j+80,k,az,z[i,ix],z[j,ix],(az-110)*2172/140,Y[i,ix]*724/360,Y[j,ix]*724/360))
    print(sx,' | '.join(out))
