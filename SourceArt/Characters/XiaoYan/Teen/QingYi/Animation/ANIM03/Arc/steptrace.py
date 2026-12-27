"""Read only CL's captured transforms. Pure lateral candidate is placed on recorded frame roots."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from circlecheck import *
import stance
def world(r,v):
    x,y=r['face'][:2]
    a,b=r['p'][:2]
    return Vec((a+x*v.x-y*v.y,b+x*v.y+y*v.x,v.z))
def run():
    with (out/'route.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n').writerow
        w(['hz','round','frame','r','inputF','inputR','lock','speed','outward','lateral','theta','old_Lz','old_Rz','old_hipstep','phase','plant','heel','toe','Lz','Rz','soleZ','pairs'])
        for hz in [30,60]:
            rows=stance.read(stance.base/'Footwork'/f'Step{hz}.log')
            for k in [1,2,3,4]:
                group=[v for v in rows.values() if v['r']==k]
                u=0
                last=None
                test=[]
                for a,r in zip(group,group[1:]):
                    x,y=[p-q for p,q in zip(a['target'],a['p'])]
                    m,n=[p-q for p,q in zip(r['target'],r['p'])]
                    delta=math.atan2(y*m-x*n,x*m+y*n)
                    speed=math.dist(a['p'],r['p'])*hz
                    dr=(r['d']-a['d'])*hz
                    arcstep=(r['d']+a['d'])*.5*delta*hz
                    l,v=r['input'][:2]
                    extra=['']*8
                    if v and k in (1,2):
                        u=(u+abs(delta)/(.5*math.pi))%1
                        if u>.99998:u=0.
                        if abs(.5-u)<.00002:u=.5
                        dressed=circle(v,66,u)
                        apply(dressed,[.58,.58])
                        leg='r' if u<.5 else 'l'
                        ph=u%0.5
                        key=leg if .00002<=ph<=1/3+.00002 or ph==0 else ''
                        ankle,toe=[world(r,ue(P[q+'_'+leg].head)) for q in ('foot','ball')]
                        if key!=last:anchor=ankle,toe
                        last=key
                        drift=[(p-o).xy.length for p,o in zip((ankle,toe),anchor)] if key else [-1,-1]
                        zs=[ue(P['foot_'+s].head).z for s in 'lr']
                        z=float(xyz('Boot_'+leg.upper())[:,2].min()*100)
                        dep=bpy.context.evaluated_depsgraph_get()
                        tb=[BVHTree.FromObject(obs['Boot_'+s],dep) for s in 'LR']
                        pairs=len(tb[0].overlap(tb[1]))
                        extra=[u,key,*drift,*zs,z,pairs]
                        if key and r['i']-group[0]['i']>.45*hz:test.append([*drift,z,pairs])
                    w([round(x,5) if isinstance(x,float) else x for x in [hz,k,r['i'],r['d'],l,v,r['lock'],speed,dr,arcstep,math.degrees(delta),r['left'][2],r['right'][2],math.dist(a['hip'],r['hip']),*extra]])
                if test:print(hz,k,'support',len(test),'drift',max(max(row[:2]) for row in test),'sole',min(row[2] for row in test),max(row[2] for row in test),'pairs',max(row[3] for row in test))
if __name__=='__main__':run()
