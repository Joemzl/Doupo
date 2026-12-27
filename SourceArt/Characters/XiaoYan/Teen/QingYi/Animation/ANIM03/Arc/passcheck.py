import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from chain import *
readfixed('PassSide.blend',['A_QY_PassSideL','A_QY_PassSideR'])
from hem04 import dressed,hem,rig,P,obs,api,s,crossing
hem('Hem04')
def free(k,sign,u):
    name=('PassSide'+('R' if sign==1 else 'L')) if k else ('RunRight' if sign==1 else 'RunLeft')
    return get(name,(.4 if k else .6)*u)
def check():
    with (out/'pass.csv').open('w',newline='') as file:
        w=csv.writer(file,lineterminator='\n').writerow
        w(['new','sign','i120','ms','soleR','soleL','air','gap','kneeGap','legGap','bootPairs','toe','drift','handCloth','trouserFlap','detail','pantPairs'])
        for k in (0,1):
            n=48 if k else 72
            for sign in (-1,1):
                stats=[]
                for j in range(n):
                    p=free(k,sign,j/n)
                    dressed(p)
                    dep=bpy.context.evaluated_depsgraph_get()
                    def mesh(n):return BVHTree.FromObject(obs[n],dep)
                    q=[float(xyz('Boot_'+leg)[:,2].min())*100 for leg in 'RL']
                    pair=len(mesh('Boot_L').overlap(mesh('Boot_R')))
                    def gap(n):return (P[n+'_l'].head-P[n+'_r'].head).length*100
                    toe=abs(P['ball_l'].head.x-P['ball_r'].head.x)*100
                    leg='_r' if j<n//2 else '_l'
                    point=(P['foot'+leg].head+P['ball'+leg].head)*50-Vec((sign*j*5,0,0))
                    phase=j%(n//2)
                    if phase==0:anchor=point
                    slip=(point-anchor).xy.length if phase<=12 else -1
                    hits=crossing()
                    cloth=sum(len(mesh('FrontFlap').overlap(mesh('Trouser_'+leg))) for leg in 'LR')
                    row=[*q,int(min(q)>.55),toe,gap('calf'),gap('foot'),pair,phase,slip,sum(hits.values()),cloth]
                    stats.append(row)
                    w([k,sign,j,round(j/120*1000,2),*[round(x,4) for x in row],json.dumps(hits),len(mesh('Trouser_L').overlap(mesh('Trouser_R')))])
                a=np.array(stats)
                print(k,sign,'air',sum(a[:,2]),'wide',max(a[:,3]),sum(a[:,3]>90),'knee',min(a[:,4]),'legs',min(a[:,5]),'overlap',max(a[:,6]),'drift',max(a[:,8]),'hits',max(a[:,9]),'pants',max(a[:,10]),'sole',min(a[:,:2].ravel()),flush=True)
if __name__=='__main__':check()
