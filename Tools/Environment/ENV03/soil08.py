"""Small, matte, painted stone and clipped blade groups confined to the fringe."""
from pathlib import Path
from PIL import Image
import numpy as np, cv2
root=Path(__file__).resolve().parents[3]
stage=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE08'
im=np.array(Image.open(root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE07/T_Loam.png').convert('RGB')).copy()
n=len(im)
rng=np.random.default_rng(81)
def pt(a):
    return tuple(np.rint(a).astype(int))
def path(poly,color,alpha,width=1):
    p=pt(np.mean(poly,axis=0))
    base=im[p[1],p[0]].astype(float)
    tone=tuple((base*(1-alpha)+np.array(color)*alpha).astype(int).tolist())
    for a,b in zip(poly,poly[1:]):
        cv2.line(im,pt(a),pt(b),tone,width,cv2.LINE_AA)
# Six pockets, each with a different rotation and footprint. Keep the near left calm.
for deg,rad,phi,stones,blades,scuffs in [
    (36,4.88,-.94,13,0,1),(66,4.45,.44,11,2,0),(120,4.62,-.13,5,2,0),
    (167,5.02,1.18,0,3,2),(230,4.67,-.51,16,1,2),(337,4.9,.72,8,3,0)]:
    rot=np.array([[np.cos(phi),-np.sin(phi)],[np.sin(phi),np.cos(phi)]])
    ang=np.radians(deg)
    center=(.5+rad*np.array([np.cos(ang),np.sin(ang)])/12)*n
    for j in range(stones):
        p=center+rot@rng.normal(0,[39,22])
        if np.linalg.norm(p-n/2)>5.27*n/12:continue
        r=rng.uniform(1.7,7.5)
        a=np.arange(6)*np.pi/3+rng.random(6)*.3
        turn=rng.uniform(-1.5,1.5)
        rim=np.stack([np.cos(a),np.sin(a)*rng.uniform(.53,.91)],1)*r
        rim=rim@np.array([[np.cos(turn),np.sin(turn)],[-np.sin(turn),np.cos(turn)]])
        cv2.fillConvexPoly(im,np.rint(p+rim+[0,1.6]).astype('int32'),(88,93,93),lineType=cv2.LINE_AA)
        cv2.fillConvexPoly(im,np.rint(p+rim).astype('int32'),(149,155,163),lineType=cv2.LINE_AA)
        cv2.fillConvexPoly(im,np.rint(p+rim[[0,3,4,5]]).astype('int32'),(206,208,213),lineType=cv2.LINE_AA)
    for j in range(blades):
        org=center+rot@rng.normal(0,[38,21])
        for ray in range(6):
            a=rng.uniform(-2.8,-.25)
            v=np.array([np.cos(a),np.sin(a)])*rng.uniform(4,16)
            path([org,org+.5*v+[0,-1],org+v],[93,114,69],.78,2)
            path([org+.5*v,org+v],[177,181,103],.63)
    for j in range(scuffs):
        o=center+rng.normal(0,[49,28])
        theta=phi+rng.uniform(-.26,.26)
        points=[o]
        for step in range(7):
            o=o+rng.uniform(2,13)*np.array([np.cos(theta),np.sin(theta)])+rng.normal(0,1,2)
            points.append(o)
        path(points,[125,102,73],.43,int(rng.integers(1,4)))
        path(np.array(points)+[0,2],[239,216,176],.22)
before=np.asarray(Image.open(root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE07/T_Loam.png'))
y,x=np.mgrid[:n,:n]
r=np.hypot(x-n/2,y-n/2)*12/n
fade=np.clip((5.46-r)/.21,0,1)*np.clip((r-3.81)/.31,0,1)
mix=np.rint(before+fade[:,:,None]*(im.astype(float)-before)).astype('uint8')
assert not (mix[r>5.46]!=before[r>5.46]).any()
print('changed texel percentage',100*np.mean(np.any(mix!=before,axis=2)))
Image.fromarray(mix).save(stage/'T_Loam.png')
