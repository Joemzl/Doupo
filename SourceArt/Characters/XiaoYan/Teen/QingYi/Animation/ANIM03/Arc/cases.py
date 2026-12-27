from checkchain import *
from functools import lru_cache
import math,csv
tmp=Path('Saved/Anim03/Arc')
samples=[]
rows=[]
@lru_cache(None)
def points(ver,i,k,x):
    p=skin(i,x,k)[0]
    samples.append(p)
    return len(samples)-1
def record(ver,mode,start,angle,i,x,y,style,yaw=0,air=None,clear=1):
    k='ground' if air is None else 'air'
    z=0
    if k=='air':
        u=min(1,(air+doc['hit_s'][i-1])/.55)
        z=360*u*(1-u)
    idx=points(ver,i,k,round(style if air is None else air,7))
    rows.append([ver,mode,start,angle,i,x,y,style,yaw,air,z,clear,idx])
def step(i,x,y):
    dx=[32,26,42][i-1]
    return max(x-dx,min(x,math.sqrt(66**2-y*y))) if abs(y)<66 and x>0 else x-dx
angles=[-15,-10,-5,-3,0,3,5,10,15]
for ver in [0,1]:
    if ver:doc['tracks'].update(read(out/'yield.json')['replace'])
    for j in range(27):
        d=66+j/2
        for a in (-3,0,3):
            for i in [1,2,3]:
                record(ver,'interval',d,a,i,d*math.cos(math.radians(a)),d*math.sin(math.radians(a)),d)
    for d in (66,82,95,108):
        for a in angles:
            for i in [1,2,3]:
                record(ver,'fixed',d,a,i,d*math.cos(math.radians(a)),d*math.sin(math.radians(a)),d)
    for d in (66,82,95,108,127,140,141,142,143,168,169):
        for a in angles:
            for locked in [0,1]:
                x,y=d*math.cos(math.radians(a)),d*math.sin(math.radians(a))
                yaw=a
                for i in [1,2,3]:
                    if locked:
                        yaw-=math.degrees(math.atan2(y,x))
                        x,y=math.hypot(x,y),0
                    x=step(i,x,y)
                    record(ver,'lock' if locked else 'free',d,a,i,x,y,math.hypot(x,y),yaw)
    for a in angles:
        x,y=140*math.cos(math.radians(a)),140*math.sin(math.radians(a))
        record(ver,'turn',140,a,1,step(1,x,y),y,108,a)
    for d in (66,82,95,108,127,140,141,142,143,168,169):
        for a in angles:
            for i in (2,3):
                x,y=d*math.cos(math.radians(a)),d*math.sin(math.radians(a))
                x=step(i,x,y)
                record(ver,'single',d,a,i,x,y,math.hypot(x,y),a)
    if not ver:
        for d in (95,108,127,130,135,138,140):
            for age in (.055,.275,.30,.32,.35,.48,.54,.56):
                x=step(1,d,0)
                record(ver,'jump'+str(round(age*1000)),d,0,1,x,0,x,air=age if age<.55 else None)
        for a in (-90,90):
            record(ver,'turn',140,a,1,0,140*(a//90),108,a)
    record(ver,'rockGate',140,0,1,108,0,108,clear=0)
    if not ver:
        for d in (66,95,101,102,108):
            for i in [1,2,3]:
                for start in (0,.055,.175,.23,.28,.34,.42,.54):
                    record(ver,'air',d,0,i,d,0,d,air=start)
        for az in range(-180,180,5):
            for i in (1,2,3):record(ver,'postRotation',108,0,i,108,0,108,az)
with open(tmp/'cases.json','w') as f:json.dump(rows,f)
np.savez(tmp/'hands.npz',*[p.astype('float64') for p in samples])
print(len(rows),len(samples))
