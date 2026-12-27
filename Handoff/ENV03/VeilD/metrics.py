"""Per-view 29x9 luma medians + local pixel error vs opaque. UE08 1280x720."""
from pathlib import Path
import numpy as np, json
from PIL import Image
here=Path(__file__).resolve().parents[3]/'Saved/ENV03/VeilD_Check'
shots=here/'Lab/Shots'
f=640/np.tan(np.deg2rad(83.9329/2))
def screen(eye,pitch,yaw):
    eye=np.array(eye)
    a,b=np.deg2rad([yaw,pitch])
    x,y=np.cos(a),np.sin(a)
    c,t=np.cos(b),np.sin(b)
    R=np.array([[-y,x,0],[-t*x,-t*y,c],[c*x,c*y,t]])
    d=eye[:2]-[0,-200]
    d/=np.linalg.norm(d)
    points=np.array([[*(d*r+[0,-200]),z]for r,z in [(0,160),(20,142),(26,103),(20,54),(20,125)]])
    C=(points-eye)@R.T
    return (C[:,:2]*[f,-f]/C[:,2:]+[640,360]).astype(int)
def read(file,pts):
    Y=np.array(Image.open(file))[:,:,:3]@[.2126,.7152,.0722]
    return np.array([Y[y-4:y+5,x-14:x+15] for x,y in pts])
report={}
for label,eye,pitch,yaw in [
        ('Hold',(-241.539,37.220,244.026),-14.,-31.82),
        ('Back',(-238.022,-512.405,281.349),-19.881,52.323),
        ('Park',(-263.209,12.396,244.026),-14.,-27.3848),
        ('High',(-241.539,37.220,370.),-35.,-36.),
        ('Low',(-241.539,37.220,64.),5.,-36.),
        ('Knot',(154.,93.,214.),-19.,-117.72)]:
    pts=screen(eye,pitch,yaw)
    base=read(shots/(label+'_O.png'),pts)
    group=report[label]=dict(points=pts.tolist())
    for file in sorted(shots.glob(label+'_*.png')):
        val=read(file,pts)
        key=file.stem.split('_')[1]
        group[key]=dict(Y=np.round(np.median(val,axis=(1,2))).astype(int).tolist(),
            MAE=np.round(np.mean(abs(val-base),axis=(1,2)),1).tolist())
        print(label,key,group[key]['Y'],group[key]['MAE'])
(here/'metrics.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
