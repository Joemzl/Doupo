import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armtest import *
api.s=s
api.rig=rig
api.obs=obs
from film import camera

def lerpn(a,b,w,lower=False):
    def mix(n):
        x,v=a[n]
        y,t=b[n]
        if x.dot(y)<0:y=-y
        return (x*(1-w)+y*w).normalized(),v.lerp(t,w)
    return {n:mix(n) if not lower or n.startswith(('thigh','calf','foot','ball')) else b[n] for n in a}

s.render.resolution_x,s.render.resolution_y=1064,476
with (out/('wrist12.csv' if angle==12 else 'wristframes.csv')).open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n').writerow
    w(['fps','frame30','elapsed','L','armL','R','armR','lx','ly','lz','rx','ry','rz','gap','details'])
    for hz in [30,60]:
        for j in range(round(hz*.9)):
            age=(j+1)/hz
            stop=j/hz-19/30
            p=dual(age)
            if j==0:p=get('Idle',.15)
            if stop>=-1e-6:
                p=lerpn(dual(19/30),get('RunStopHem04',max(0.,stop)),ease(stop/.075))
            v=values(p,age if stop<0 else stop+1.1)
            w([hz,65+j*30/hz,round(age,5),*v])
            if hz==30:
                camera(3.72,-27,119,.86,.93)
                s.render.filepath=str(Path('Saved/Anim03/Arc').resolve()/f'hemwear{angle}_{j:03}.png')
                bpy.ops.render.render(write_still=True)
