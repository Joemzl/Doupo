"""Use only timestamps, world points and measured sole heights; never bridge a reset."""
from pathlib import Path
import re,math,csv,sys,hashlib
out=Path(__file__).resolve().parent
base=Path('../CL-12/Saved/CL12')
def read(f):
    frames={}
    phase=None
    for line in f.read_text('utf8',errors='ignore').splitlines():
        g=re.search(r'M1Gait clock=([0-9.]+) phase=([0-9.]+)',line)
        if g:phase=float(g[1]),float(g[2])
        m=re.search(r'M1(Sample|Bones|Sole) frame=(\d+) round=(\d+)',line)
        if not m:continue
        typ,i,r=m[1],int(m[2]),int(m[3])
        row=frames.setdefault(i,{'r':r,'i':i})
        assert row['r']==r
        def point(k):
            expr=re.search(r' '+k+r'=\(([^)]*)\)',line)[1]
            return tuple(float(a) for a in re.findall(r'-?\d+(?:\.\d+)?',expr))
        if typ=='Sample':
            for k in ['p','face','target','input']:row[k]=point(k)
            for k in ['lock','air','t','real']:row[k]=float(re.search(' '+k+r'=([-0-9.]+)',line)[1])
            row['phase']=phase[1] if phase and abs(phase[0]-row['t'])<.00011 else None
            phase=None
            row['d']=math.dist(row['p'][:2],row['target'])
        if typ=='Bones':
            for k in ['left','right','ballL','ballR','hip']:row[k]=point(k)
        if typ=='Sole':
            for k in ['left','right']:row[k+'Z']=float(re.search(' '+k+r'=([-0-9.]+)',line)[1])
    return frames
def inspect(f,hz,details=False):
    rows=read(f)
    boot=f.parent.name=='Boot1'
    found=[]
    for r in ([8,25] if boot else sorted(set(row['r'] for row in rows.values()))):
        group=[row for row in rows.values() if row['r']==r and 'left' in row]
        if not group:continue
        age=0
        prev=None
        for row in group:
            step=math.dist(row['p'],prev['p']) if prev else 0.
            if not any(row['input'][:2]) or row['air']:age=0
            else:
                age+=1/hz if not row['lock'] or (age==0 and (boot or f.stem.startswith('Base'))) else step/600
            phase=row['phase'] if row['phase'] is not None else ((age+.1)%.6)/.6
            row['bias']=phase*36 if age>=.2 else -100
            row['starting']=age>0 and age<.2
            prev=row
        for k,b in [('left','ballL'),('right','ballR')]:
            seq=[]
            def emit():
                if len(seq)<3 or (len(seq)-1)/hz<.049:return
                x=seq[0]
                def xy(row,field):return row[field][:2]
                def mid(row):return tuple((a+c)/2 for a,c in zip(xy(row,k),xy(row,b)))
                def peak(fn):return max(math.dist(fn(x),fn(s)) for s in seq)
                def label(row):
                    u,v=row['input'][:2]
                    return 'free' if not row['lock'] else 'in' if u>0 else 'out' if u<0 else 'R' if v>0 else 'L'
                found.append([f.parent.name,f.stem,hz,r,k,x['i'],seq[-1]['i'],round((len(seq)-1)*1000/hz,2),label(x),round(x['d'],2),round(seq[-1]['d'],2),int(k+'Z' in x),*[round(z,3) for z in (peak(lambda s:xy(s,k)),peak(lambda s:xy(s,b)),peak(mid),peak(lambda s:xy(s,'p')))]])
            for row in group:
                a=row[k]
                toe=row[b]
                grounded=(abs(a[2]-8.8)<=.65 and abs(toe[2]-3.4)<=.65 and abs((a[2]-toe[2])-5.4)<.35 and abs(row.get(k+'Z',0))<=.55)
                # Core of the 0..6 or 18..24 flat support only. Exclude both roll margins.
                age=row['bias']-(18 if k=='left' else 0)
                valid=grounded and not row['air'] and any(row['input'][:2]) and row['lock'] and .999<=age<=5.001 and (row['r'] in (8,25) if boot else row['r'] in (1,2))
                if seq and (not valid or row['i']!=seq[-1]['i']+1 or row['lock']!=seq[-1]['lock'] or row['input'][:2]!=seq[-1]['input'][:2]):
                    emit()
                    seq=[]
                if valid:seq.append(row)
            emit()
    if details:
        for z in found:print(*z)
    return found
def write(files,dest):
    with (out/dest).open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['folder','label','fps','round','leg','first','last','ms','input','startD','endD','mesh','ankle','ball','mid','root'])
        for file,hz in files:
            rows=inspect(file,hz)
            writer.writerows(rows)
            print(file.name,hashlib.sha256(file.read_bytes()).hexdigest(),len(rows))
def transitions(f,hz):
    rows=read(f)
    for r in (3,4):
        track=[v for v in rows.values() if v['r']==r]
        if not track:continue
        def foot(q):
            return math.dist(q['hip'][:2],q['p'][:2])
        for a,b in zip(track,track[1:]):
            if (a['d']-600/math.pi)*(b['d']-600/math.pi)<=0 or a['lock']!=b['lock'] or a['input'][:2]!=b['input'][:2] or (r==4 and b['d']>400 and math.dist(a['p'],b['p'])<.01 and math.dist(track[max(0,track.index(a)-1)]['p'],a['p'])>.01):
                print(f.stem,r,b['i'],b['input'][:2],b['lock'],*[round(x,2) for x in [a['d'],b['d'],math.dist(a['p'],b['p']),math.dist(a['hip'],b['hip']),foot(b)]])
if __name__=='__main__':
    write([(base/d/f'{p}{hz}.log',hz) for d,p in [('Boot1','S'),('Footwork','Base'),('Footwork','Anchor'),('Footwork','Step')] for hz in (30,60)],'stance.csv')
    for hz in (30,60):transitions(base/'Footwork'/f'Anchor{hz}.log',hz)
