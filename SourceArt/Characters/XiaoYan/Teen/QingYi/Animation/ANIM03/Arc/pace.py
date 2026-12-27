import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
from mathutils import Matrix
def run(r,sign,leg,scale):
    speed=min(600,r*math.pi)
    omega=speed/r
    period=.60*600*scale/speed
    name='RunRight' if sign>0 else 'RunLeft'
    phase=.30 if leg=='l' else 0
    def pose(u):
        apply(get(name,phase+u),[.58,.58])
        local=lambda k:P[k+'_'+leg].head.copy()*100
        return local('thigh'),local('foot'),local('ball')
    def ue(v):return Vec((-v.y,-v.x,v.z))
    start,plant,ball=map(ue,pose(.05))
    L,M=[P[n+'_'+leg].vector.length*100 for n in ('thigh','calf')]
    rows=[]
    for j in range(13):
        u=j/120
        t=(u-.05)*600*scale/speed
        theta=sign*t*omega
        m=Matrix.Rotation(-theta,3,'Z')
        body=Vec((r*(1-math.cos(theta)),r*math.sin(theta),0))
        hip,ankle,toe=map(ue,pose(u))
        # Offset the authored stride before world ankle placement.
        short=ankle.copy()
        short.y=plant.y+(ankle.y-plant.y)*scale
        goal=m.transposed()@(plant-body)
        length=(goal-hip).length
        remain=L+M-length
        bend=math.degrees(math.acos(min(1,max(-1,(length*length-L*L-M*M)/(2*L*M)))))
        diff=(goal-short).xy.length
        rows.append([r,sign,leg,scale,round(period,5),round(u,6),round(math.degrees(theta),3),round(goal.x,4),round(goal.y,4),round(goal.z,4),round(diff,4),round(remain,4),round(bend,3)])
    return rows
if __name__=='__main__':
    with (out/'pace.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['d','sign','leg','scale','period','source','deg','goalX','goalY','goalZ','afterShort','margin','knee'])
        for r in (66,108,140,191):
            for scale in dict.fromkeys((1.,round(.60+.40*ease((r-66)/125),4))):
                v=[row for sign in (-1,1) for leg in 'lr' for row in run(r,sign,leg,scale)]
                w.writerows(v)
                print(r,scale,v[0][4],max(a[10] for a in v),min(a[11] for a in v),min(a[12] for a in v),max(a[12] for a in v))
