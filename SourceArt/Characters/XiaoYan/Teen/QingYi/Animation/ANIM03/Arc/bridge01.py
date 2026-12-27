"""Read the two CL-12 captures. Neither run has rendered frames."""
import csv,re
from rim import base, out, read, dist, flat

def audit():
    rows=[]
    for folder,sha in [('Bridge01','98a0239'),('Bridge02','22944ba')]:
        for key in (['Side30','Side60','Wear30'] if folder=='Bridge01' else ['Side30','Side60']):
            f=base/folder/(key+'.log')
            log=f.read_text('utf8',errors='ignore')
            hz=int(key[-2:])
            run=re.search(r'M1Run build=(\w+) run=(\w+) fps=(\d+) .*dirty=0 .*nullrhi=1 fixed=1',log)
            assert run[1].startswith(sha) and int(run[3])==hz
            assert 'M1Trial skin=SK_QY_FitB03f run=02 start=01 stop=02 pass=1' in log
            z=read(f)
            assert len(z)==(32 if key=='Wear30' else 12)*hz and f'M1Result PASS tutorial=0 free=0 rounds={len(z)//(hz*2)} frames={len(z)} ' in log
            boot={int(i):int(n) for i,n in re.findall(r'M1Boot frame=(\d+).*?intersections=(\d+)',log)}
            if key=='Wear30':
                spans=[(157,164)]
            elif hz==30:
                spans=[(25+60*n,31+60*n) for n in range(4)]+[(92,102),(242,248),(302,308),(287,294),(347,354)]
                assert sorted(boot)==list(range(92,103))
            else:
                spans=[(50+120*n,62+120*n) for n in range(4)]+[(185,205),(485,497),(605,617),(575,588),(695,708)]
                assert sorted(boot)==list(range(185,206))
            print(folder,key,run[2],[(i,n) for i,n in boot.items() if n])
            for i,j in spans:
                assert z[i]['r']==z[j]['r']
                for n in range(i,j+1):
                    t=z[n]
                    rows.append([folder,key,n,i,boot.get(n,''),*[round(dist(t[k],orig[k]),4)
                        for orig in (z[i],z[n-1]) for k in ('p','left','ballL','right','ballR')],
                        t['leftZ'],t['rightZ'],int(flat(t,'left')),int(flat(t,'right'))])
    with (out/'bridge01.csv').open('w',newline='') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow(['capture','take','frame','from','intersections','body','ankleL','ballL','ankleR','ballR','dBody','dAnkleL','dBallL','dAnkleR','dBallR','soleL','soleR','flatL','flatR'])
        w.writerows(rows)
if __name__=='__main__':audit()
