"""Compare the recorded world-space point with the bridge probe at identical ticks."""
from pathlib import Path
import csv,math,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rim import read,base,dist,out
with (out/'bridge.csv').open() as f:
    data=list(csv.DictReader(f))
assert len(data)==574
for row in data:
    assert float(row['slack'])>1.9 and float(row['sole'])>-.01
    assert int(row['pant'])==0
    if int(row['boot']):
        assert (row['case'],row['hz'],row['frame'])==('diag','60','197')
        assert abs(float(row['span'])-float(row['oldSpan']))<.002
    if int(row['plant']):assert float(row['drift'])<.001
def select(mode,hz,first,last,leg):
    return [r for r in data if r['case']==mode and int(r['hz'])==hz and first<=int(r['frame'])<=last and r['leg']==leg]
def xyz(row,name):return [float(row[name+'Ball'+k]) for k in 'XY']
with (out/'windows.csv').open('w',newline='') as file:
    wr=csv.writer(file,lineterminator='\n').writerow
    wr(['case','hz','from','to','leg','wear05ToeXY','probeToeXY','rim04ToeXY','wear05EndZ','probeEndZ','rim04EndZ','wear05SpanEnd','probeSpanEnd'])
    for hz in [30,60]:
        actual=read(base/'Rim04'/f'Side{hz}.log')
        ref=read(base/'Wear05'/f'Side{hz}.log')
        for mode,points in [('land',[(25,26),(85,86),(145,146),(205,206)] if hz==30 else [(50,52),(170,172),(290,292),(410,412)]),
                            ('diag',[(34,36),(94,96),(154,156),(214,216)] if hz==30 else [(69,73),(189,193),(309,313),(429,433)]),
                            ('stop',[(44,47),(104,107),(164,167),(224,227),(287,290),(347,350)] if hz==30 else [(89,95),(209,215),(329,335),(449,455),(575,581),(695,701)]),
                            ('main',[(158,160)] if hz==30 else [])]:
            for start,end in points:
                for leg,key in [('left','ballL'),('right','ballR')]:
                    track=select(mode,hz,start,end,leg)
                    assert len(track)==end-start+1
                    a,b=track[0],track[-1]
                    def move(k):return round(math.dist(xyz(a,k),xyz(b,k)),4)
                    oldZ,newZ=b['oldSole'],b['sole']
                    rmove=rz=''
                    if mode!='main':
                        assert all(math.dist(ref[i]['p'],actual[i]['p'])<.001 for i in range(start,end+1))
                        rmove=round(dist(actual[start][key],actual[end][key]),4)
                        rz=actual[end][leg+'Z']
                    wr([mode,hz,start,end,leg,move('old'),move('new'),rmove,oldZ,newZ,rz,b['oldSpan'],b['span']])
print('OK',len(data),'leg samples')
with (out/'rim04.csv').open('w',newline='') as file:
    wr=csv.writer(file,lineterminator='\n').writerow
    wr(['mode','hz','from','to','trace','leftToeXY','rightToeXY','leftSoleEnd','rightSoleEnd','hipDeltaZ','travelXY'])
    for h in (30,60):
        for mode in ('Side','Step'):
            ranges=([(25,26),(25,27),(25,28),(242,244),(302,304)] if h==30 else [(50,52),(50,54),(50,56),(485,489),(605,609)]) if mode=='Side' else ([(6,7),(246,247),(219,222),(221,229)] if h==30 else [(13,15),(493,495),(438,450),(448,462)])
            for trace in ('Wear05','Rim04'):
                z=read(base/trace/f'{mode}{h}.log')
                for i,j in ranges:
                    a,b=z[i],z[j]
                    assert a['r']==b['r']
                    wr([mode,h,i,j,trace,*[round(n,4) for n in (dist(a['ballL'],b['ballL']),dist(a['ballR'],b['ballR']),b['leftZ'],b['rightZ'],b['hip'][2]-a['hip'][2],dist(a['p'],b['p']))]])
