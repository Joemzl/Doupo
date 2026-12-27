import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from strike import *
def airsample(i,start,d):
    k='AirPunch'+str(i)
    pts,side=shape(k,begin=start)
    height=jump(start+hit(i))*100
    pts=pts.astype(float)*100
    pts[:,2]+=height
    zmin,zmax=band(pts*.01)[2:4]
    g=gap(pts*.01,d,ue3)
    n,part=surface(i,pts,d,0)
    nearest=min(ue3[0].find_nearest(Vec(q))[3] for q in (pts+[0,d,0])*.01)*100
    return [i,start,round(start+hit(i),6),d,round(height,3),zmin,zmax,round(float(-pts[:,1].min()),3),g,round(nearest,4),int(n>0),part]
if __name__=='__main__':
    rows=[]
    for i in (1,2,3):
        for start in (.055,.28):
            for d in (95,100,101,102,103,104,108,112):
                rows.append(airsample(i,start,d))
            print(rows[-2])
    for i in (1,2,3):
        for j in range(0,56):
            if j*.01>=J:break
            rows.append(airsample(i,j*.01,108))
    with (out/'air.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['i','start','contact','d','footZ','low','high','reach','axial','nearest','mesh','parts'])
        w.writerows(rows)
