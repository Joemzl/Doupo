"""UE Wear2. Keep all grounded and non-grounded frames for review, do not pool flight."""
from pathlib import Path
import sys,re
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stance import *
log=base/'Wear2'/'Full.log'
rows=read(log)
for i,l,r in re.findall(r'M1Bones frame=(\d+) [^\n]*?handL=\(([^)]*)\) handR=\(([^)]*)\)',log.read_text('utf8',errors='ignore')):
    for name,pts in zip(['handL','handR'],[l,r]):rows[int(i)][name]=tuple(map(float,re.findall(r'-?\d+\.\d+',pts)))
events={int(i):(a,b) for i,a,b in re.findall(r'M1Sample frame=(\d+) [^\n]*?action=(\w+) stage=(\d+)',log.read_text('utf8',errors='ignore'))}
assert len(rows)==len(events)==960
def mid(v,leg,ball):return [(x+y)/2 for x,y in zip(v[leg][:2],v[ball][:2])]
with (out/'wear2.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n').writerow
    w(['i','r','action','stage','air','rootXY','d','hipZ','Lz','Rz','ballLz','ballRz','flatL','flatR','fistL','fistR','hipStep'])
    for i,v in rows.items():
        a=rows[i-1] if i%60 else v
        def step(k):return math.dist(a[k][:2],v[k][:2])
        def flat(k,b):
            def down(s):
                return abs(s[k][2]-8.8)<.65 and abs(s[b][2]-3.4)<.65 and abs(s[k][2]-s[b][2]-5.4)<.35 and not s['air']
            return math.dist(mid(a,k,b),mid(v,k,b)) if down(a) and down(v) and i%60 else -1
        def hand(k):return math.dist(v[k][:2],v['target'])
        line=[i,v['r'],*events[i],int(v['air']),step('p'),v['d'],*[v[k][2] for k in ('hip','left','right','ballL','ballR')],flat('left','ballL'),flat('right','ballR'),hand('handL'),hand('handR'),step('hip')]
        w([round(x,3) if isinstance(x,float) else x for x in line])
print(hashlib.sha256(log.read_bytes()).hexdigest())
