import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from post03 import *
# Optional lookup offset. Only move the animation sample, never the capsule or decision.
if __name__=='__main__':
    corrected=[]
    angles=[]
    for i in (1,2,3):
        k='Punch'+str(i)
        for d in range(66,109):
            pts,side=shape(k,near=d+1)
            value=gap(pts,d,ue3)
            follow=[]
            if d in (66,82,95,108):
                for step in range(-6,7):
                    q,_=shape(k,step/120,d+1)
                    follow.append(gap(q,d,ue3))
            corrected.append([i,d,value,follow,*band(pts)])
        for d in (66,82,95,108):
            pts,_=shape(k,near=d)
            for angle in range(-15,16):
                a=math.radians(angle)
                x=d*math.cos(a)
                y=d*math.sin(a)
                angles.append([i,d,angle,gap(pts,x,ue3,-y*.01),gap(pts,x,ue2,-y*.01)])
    print('offset',min(x[2] for x in corrected),max(x[2] for x in corrected),min(v for x in corrected for v in x[3]))
    print('near angle differences',sum(r[-1]!=r[-2] for r in angles))
    (here/'limits.json').write_text(json.dumps(dict(offset1=corrected,nearAngles=angles),indent=2)+'\n')
