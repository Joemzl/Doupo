import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from chain import *
names=[f'A_QY_Circle{k}{d:03}' for k in 'LR' for d in [66,108]]
readfixed('Circle.blend',names)
def circle(sign,r,u):
    k='Circle'+('R' if sign>0 else 'L')
    a=get(k+'066',u*.50)
    b=get(k+'108',u*.40)
    return blend(a,b,clamp((r-66)/42))
def ue(v):return Vec((-v.y,-v.x,v.z))*100
def test():
    with (out/'circle.csv').open('w',newline='') as f:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['r','sign','u','pair','kneeGap','ankleGap','rZ','lZ','rKnee','lKnee','rBend','lBend','bootRad','side','heelDrift','ballDrift','kneeStep'])
        for r in (66,82,95,108):
            for sign in (1,-1):
                d=.5-.1*(r-66)/42
                n=round(d*120/6)*6
                last=None
                log=[]
                for j in range(n+1):
                    u=j/n
                    p=circle(sign,r,u)
                    apply(p,[.58,.58])
                    pos=lambda name:[ue(P[name+'_'+s].head) for s in 'rl']
                    knees,ankles,balls=[pos(key) for key in ('calf','foot','ball')]
                    bend=[math.degrees(P['thigh_'+s].vector.angle(P['calf_'+s].vector)) for s in 'rl']
                    v=[xyz('Boot_'+side)*100 for side in 'RL']
                    clearance=min(float(np.sqrt(x[:,0]**2+(x[:,1]+r)**2).min()) for x in v)
                    dep=bpy.context.evaluated_depsgraph_get()
                    def tree(side):return BVHTree.FromObject(obs['Boot_'+side],dep)
                    pair=len(tree('L').overlap(tree('R')))
                    side=0 if u<.5 else 1
                    age=u-side*.5
                    yaw=sign*u*d*math.pi
                    mat=Matrix.Rotation(-yaw,3,'Z')
                    base=Vec((r-r*math.cos(yaw),r*math.sin(yaw),0))
                    points=[base+mat@v[side] for v in (ankles,balls)]
                    if age<1e-6:anchors=points
                    dist=[(a-b).xy.length for a,b in zip(points,anchors)] if age<=1/3+1e-6 else [-1,-1]
                    step=max((x-y).length for x,y in zip(knees,last)) if last else 0
                    last=knees
                    row=[pair,(knees[0]-knees[1]).length,(ankles[0]-ankles[1]).length,*[float(x[:,2].min()) for x in v],*[k.z for k in knees],*bend,clearance,side,*dist,step]
                    log.append(row)
                    write([r,sign,round(u,6),*[round(x,4) for x in row]])
                data=list(zip(*log))
                print(r,sign,'pairs',max(data[0]),'gap',round(min(data[1]),2),round(min(data[2]),2),'Z',round(min(data[3]+data[4]),2),'knee',round(max(data[5]+data[6]),2),'rad',round(min(data[9]),2),'slide',round(max(data[11]+data[12]),3),'step',round(max(data[13]),2))
if __name__=='__main__':test()
