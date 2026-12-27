from pathlib import Path
import csv,sys,re
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rim import read,dist,base,out,flat
with (out/'wear06.csv').open('w',newline='') as fp:
    w=csv.writer(fp,lineterminator='\n').writerow
    w(['case','hz','start','end','trace','rootXY','leftToeXY','rightToeXY','leftSoleEnd','rightSoleEnd','leftFlatCount','rightFlatCount','samples','spanEnd'])
    for h in [30,60]:
        for mode in ('Step','Side'):
            if mode=='Step':
                groups=[(6,7),(246,247),(221,229),(229,232)] if h==30 else [(13,15),(493,495),(448,462),(462,465)]
            elif h==30:
                groups=[(25,26),(25,27),(25,28),(34,36),(94,96),(154,156),(214,216),(242,244),(302,304),(44,47),(164,167),(287,290),(347,350)]
            else:
                groups=[(50,52),(50,54),(50,56),(69,73),(189,193),(309,313),(429,433),(485,489),(605,609),(89,95),(329,335),(575,581),(695,701)]
            for label in ('Wear05','Rim04','Wear06'):
                file=base/label/f'{mode}{h}.log'
                z=read(file)
                assert len(z)==12*h
                for i,j in groups:
                    a,b=z[i],z[j]
                    assert a['r']==b['r']
                    vals=[dist(a[k],b[k]) for k in ('p','ballL','ballR')]+[b['leftZ'],b['rightZ']]
                    flatnum=[sum(flat(z[n],k) for n in range(i,j+1)) for k in ('left','right')]
                    w([mode,h,i,j,label,*[round(k,4) for k in vals],*flatnum,j-i+1,round(dist(b['ballL'],b['ballR']),4)])
                    if label=='Wear06':print(mode,h,i,j,*[round(k,2) for k in vals],*flatnum)
    for file in ('Wear05/Run03.log','Wear06/Wear30.log'):
        z=read(base/file)
        assert len(z)==960
        for i,j in [(158,160),(159,162),(160,162)]:
            a,b=z[i],z[j]
            vals=[dist(a[k],b[k]) for k in ('p','ballL','ballR')]+[b['leftZ'],b['rightZ']]
            flatnum=[sum(flat(z[n],k) for n in range(i,j+1)) for k in ('left','right')]
            w(['main',30,i,j,file.split('/')[0],*[round(k,4) for k in vals],*flatnum,j-i+1,round(dist(b['ballL'],b['ballR']),4)])
