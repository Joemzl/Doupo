import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arc import *
import re,csv
log=Path('../CL-12/Saved/CL12/FitA-First/Dodge.log')
folder=log.parent/'Dodge'
samples={}
for line in log.read_text('utf8',errors='replace').splitlines():
    match=re.search(r'M1(Sample|Bones) frame=(\d+) ',line)
    if not match:continue
    typ,f=match[1],int(match[2])
    if not 276<=f<=295:continue
    row=samples.setdefault(f,{})
    if typ=='Sample':
        row['eye']=Vec([float(x) for x in re.search(r' eye=\(([^)]+)\)',line)[1].split(',')])
        row['p']=Vec([float(x) for x in re.search(r' p=\(([^)]+)\)',line)[1].split(',')])
        for key in ('yaw','pitch','t'):row[key]=float(re.search(' '+key+r'=([-0-9.]+)',line)[1])
    else:
        for key,x,y,z in re.findall(r'(\w+)=\(X=([-0-9.]+) Y=([-0-9.]+) Z=([-0-9.]+)\)',line):row[key]=Vec((float(x),float(y),float(z)))
def project(row,v):
    y,p=map(math.radians,(row['yaw'],row['pitch']))
    fwd=Vec((math.cos(y)*math.cos(p),math.sin(y)*math.cos(p),math.sin(p)))
    right=Vec((-math.sin(y),math.cos(y),0))
    up=fwd.cross(right)
    to=v-row['eye']
    scale=640/math.tan(math.radians(34))/to.dot(fwd)
    return Vec((640+scale*to.dot(right),360-scale*to.dot(up)))
def feet(t):
    play('DodgeBack',t)
    data=[]
    for side in ('l','r'):
        knee=P['calf_'+side].head
        ankle=P['foot_'+side].head
        ball=P['ball_'+side].head
        shin=(ankle-knee).normalized()
        a=math.degrees(math.asin(abs(shin.z)))
        b=math.degrees((-shin).angle(ball-ankle))
        data.extend([100*(ankle-P['foot_l' if side=='r' else 'foot_r'].head).length,a,b])
    return data
def loc(n):return Vec((-P[n].head.x,P[n].head.y,P[n].head.z))*100
def compare():
    with (out/'dodge.csv').open('w',newline='') as fh:
        w=csv.writer(fh,lineterminator='\n').writerow
        w(['UE_frame','seconds','ankle_dist_cm','dx_px','dy_px','ball_dx_px','ball_dy_px','side_cm','fitAnkleErr_cm','fitBallErr_cm','fitHipErr_cm','worldTravel_cm'])
        for f,row in sorted(samples.items()):
            t=(f-275)/60
            feet(t)
            delta=project(row,row['left'])-project(row,row['right'])
            toe=project(row,row['ballL'])-project(row,row['ballR'])
            gap=row['left']-row['right']
            errors=[(row[key]-row['p']-loc(n)).length for key,n in [('left','foot_l'),('right','foot_r'),('ballL','ball_l'),('ballR','ball_r'),('hip','pelvis')]]
            values=[f,round(t,7),*[round(x,3) for x in (gap.length,*delta,*toe,abs(gap.y),max(errors[:2]),max(errors[2:4]),errors[4],row['p'].y+92)]]
            w(values)
            if f in (279,283,284,285,287,288,289,290,292):print(values)
    with (out/'leg.csv').open('w',newline='') as fh:
        w=csv.writer(fh,lineterminator='\n').writerow
        w(['hz','index','seconds','ankleGap','L_shinFromFlat','L_kneeAnkleBall','R_shinFromFlat','R_kneeAnkleBall','R_bootCuff','L_bootCuff','R_bootTrouser','L_bootTrouser'])
        for hz in (24,60,120):
            for j in range(math.ceil(hz*.34)):
                a=feet(j/hz)
                def tree(n):return BVHTree.FromObject(obs[n],bpy.context.evaluated_depsgraph_get())
                row=[hz,j,round(j/hz,7),*[round(x,3) for x in a[:3]+a[4:]],*[len(tree('Boot_'+side).overlap(tree(part+'_'+side))) for part in ('BootCuff','Trouser') for side in 'RL']]
                w(row)
                if hz==24 and j<=7:print(row)
    print(sha(log))
if __name__=='__main__':compare()
