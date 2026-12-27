import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from strike import *
from fitcheck import pairscan
def report():
    details=[]
    for d in (66,82,95,108):
        for i in (1,2,3):
            h=hit(i)
            hits=[]
            for j in range(-12,16):
                p=sample_hand(i,d,h+j/120)
                n,parts=surface(i,p*100,d,0)
                signed=gap(p,d,ue3)
                if n:hits.append((j/120,signed))
                if j==0:
                    side='_r' if i==2 else '_l'
                    a,b,c=[P[n+side].head for n in ('upperarm','lowerarm','hand')]
                    elbow=math.degrees((b-a).angle(c-b))
                    row=dict(i=i,d=d,band=band(p),gap=signed,bend=elbow,intersections=pairscan())
            row.update(first_ms=round(1000*min(hits)[0],3),last_ms=round(1000*max(hits)[0],3),peak=min(v for _,v in hits))
            details.append(row)
            print(i,d,*[round(row[k],2) for k in ('gap','bend','first_ms','last_ms','peak')],flush=True)
    (out/'timing.json').write_text(json.dumps(details,indent=2)+'\n')
if __name__=='__main__':report()
