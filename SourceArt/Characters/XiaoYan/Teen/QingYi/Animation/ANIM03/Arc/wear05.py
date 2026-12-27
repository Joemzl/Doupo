"""Audit already captured B03b offline poses and Wear05 world steps, zero-based."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rim import *
import json,hashlib
folder=Path('../TA-10/Saved/TA10/BWear/Wear/Review03b')
review={t['name']:t for t in json.loads((folder/'review.json').read_text('utf8'))}
with (out/'wear05Takes.csv').open('w',newline='') as fp:
    wr=csv.writer(fp,lineterminator='\n').writerow
    wr(['frame','view','clip','phase','grip','corrected'])
    for tag,n,views in [('R',39,'full right left tail'),('D',9,'lock tail left'),('S',15,'lock tail left'),('P',24,'tail right left full')]:
        seq=views.split()
        for i in range(n*len(seq)):
            a=review[f'{tag}{i:03}']
            clip=a['clip'].split('/')
            assert a['corrected']
            if tag=='P':assert clip[-1]=='A_QY_PassSide'+('L' if i%24<12 else 'R') and abs(a['phase']-i%12/12)<1e-6
            wr([a['name'],seq[i//n],'/'.join(clip[-2:]),round(a['phase'],6),a['grip'],int(a['corrected'])])
        print(tag,hashlib.sha256((folder/(tag+'.mp4')).read_bytes()).hexdigest()[:16])
log=base/'Wear05'/'Run03.log'
assert 'M1Trial skin=SK_QY_FitB03b run=02 start=01 stop=02 pass=1' in log.read_text('utf8',errors='ignore')
with (out/'wear05Steps.csv').open('w',newline='') as fp:
    wr=csv.writer(fp,lineterminator='\n').writerow
    wr(['take','frame','x','y','rootStep','spanXY','soleL','soleR','toeL','toeR','stepL','stepR','hipZ','flatL','flatR'])
    for name,f in [('Wear3',base/'Wear3'/'Player.log'),('Wear05',log)]:
        a=read(f)
        assert len(a)==960
        for i,t in a.items():
            if not any(lo<=i<=hi for lo,hi in [(18,29),(72,86),(121,177),(188,194),(674,680),(865,875)]):continue
            b=a[i-1]
            assert t['r']==b['r']
            wr([name,i,*[round(x,4) for x in [*t['p'][:2],dist(t['p'],b['p']),dist(t['ballL'],t['ballR']),t['leftZ'],t['rightZ'],t['ballL'][2],t['ballR'][2],dist(t['ballL'],b['ballL']),dist(t['ballR'],b['ballR']),t['hip'][2]]],int(flat(t,'left')),int(flat(t,'right'))])
        print(name,[(k,i,j,round(dist(a[i][k],a[j][k]),3)) for k,i,j in [('ballL',147,149),('ballR',152,155),('ballR',153,155),('ballL',158,160),('ballR',158,160),('p',150,158)]])
        print('min',min(min(t['leftZ'],t['rightZ']) for t in a.values()),'span',max(dist(a[i]['ballL'],a[i]['ballR']) for i in range(149,159)))

def trace(f):
 a=read(f)
 u=None
 for s in f.read_text('utf8',errors='ignore').splitlines():
  m=re.search(r'M1PassPhase clock=([\d.]+) phase=([\d.]+) circle=([\d.]+)',s)
  if m:u=list(map(float,m.groups()))
  j=re.search(r'M1Sample frame=(\d+)',s)
  if j:
    row=a[int(j[1])]
    if u and abs(u[0]-row['t'])<.0001:row['u'],row['blend']=u[1:]
    u=None
 return a

with (out/'wear05Side.csv').open('w',newline='') as fp:
    wr=csv.writer(fp,lineterminator='\n').writerow
    wr(['trace','frame','round','lock','air','u','blend','soleL','soleR','toeLstep','toeRstep','ballLZ','ballRZ','span','hipZ','pStep','flatL','flatR','rightIn','forwardIn'])
    for label in ('Side30','Step30','Side60','Step60'):
        f=base/'Wear05'/(label+'.log')
        assert 'M1Trial skin=SK_QY_FitB03b run=02 start=01 stop=02 pass=1' in f.read_text('utf8',errors='ignore')
        a=trace(f)
        assert len(a)==int(label[-2:])*12
        if label.startswith('Side'):
            hz=int(label[-2:])
            for n in (5,6):
                ds=[]
                for side,offset,ball in [('right',0,'ballR'),('left',.5,'ballL')]:
                    prev=None
                    for i,t in a.items():
                        u=t.get('u',-1)-offset
                        if t['r']==n and i>=(n-1)*2*hz+round(.4*hz) and 0<=u<=.25001 and flat(t,side) and dist(t['p'],a[i-1]['p'])>.01:
                            if prev:ds.append(dist(t[ball],prev[ball]))
                            prev=t
                        else:prev=None
                print(label,n,'steady pairs/max',len(ds),round(max(ds),5))
        for i,t in a.items():
            if not i or a[i-1]['r']!=t['r']:continue
            b=a[i-1]
            wr([label,i,t['r'],int(t['lock']),int(t['air']),t.get('u',-1),t.get('blend',-1),t['leftZ'],t['rightZ'],*[round(k,4) for k in (dist(t['ballL'],b['ballL']),dist(t['ballR'],b['ballR']),t['ballL'][2],t['ballR'][2],dist(t['ballL'],t['ballR']),t['hip'][2],dist(t['p'],b['p']))],int(flat(t,'left')),int(flat(t,'right')),t['input'][1],t['input'][0]])
        if label.endswith('60'):
            for i,j in ([(13,15),(493,495),(448,462),(438,450)] if label=='Step60' else [(69,73),(189,193),(309,313),(429,433),(51,52),(485,489),(605,609),(496,501),(616,621)]):
                print(label,i,j,*[round(k,3) for k in (dist(a[i]['ballL'],a[j]['ballL']),dist(a[i]['ballR'],a[j]['ballR']),a[j]['hip'][2]-a[i]['hip'][2],a[j]['rightZ'])])
            continue
        for i,j in ([(6,7),(246,247),(221,229),(219,222),(229,230)] if label=='Step30' else [(34,36),(94,96),(154,156),(214,216),(25,26),(85,86),(245,247),(39,40),(242,244),(302,304),(249,251),(308,311)]):
            print(label,i,j,*[round(k,3) for k in (dist(a[i]['ballL'],a[j]['ballL']),dist(a[i]['ballR'],a[j]['ballR']),a[j]['hip'][2]-a[i]['hip'][2],a[j]['rightZ'])])
