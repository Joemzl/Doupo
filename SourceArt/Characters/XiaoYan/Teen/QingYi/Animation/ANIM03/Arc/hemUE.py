import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from armtest import *
def loadfile(name,expected):
    path=folder/(name+'.json')
    assert sha(path)==expected
    return json.loads(path.read_bytes())
cold=loadfile('compressed','18cda2153e25c5e91b0056745ae9ebcdabb0e172792d402f672e90eb423dba4c')
start=loadfile('Arm18','b06782589298c19667f6c884d98dad0b26be4742d04587646ca3749235d26fee')
candidate=loadfile('Hem'+str(angle),'c4a9aba6781ed01db2da154514b6492717910906372fb5b499fd2684caa66ef5' if angle==12 else '10a491d869bb323c3efbec0d3d043d28dc2d8e84f39d1a22533daa3342fac5c0')
tracks={k:(meta[k]['duration_s'],[]) for k in ['Run','RunStart','RunStop','RunLeft','RunRight','RunBack']}
scope=dict(Matrix=Matrix,Vector=Vec,Quaternion=Quaternion,rig=rig,tracks=tracks,cold=cold)
key='02dbbd5ccf8aa7cf87b2f525ac993be7a3e5ac626f8d3a29dc48d1c278365fd9'
exec(block('wear_check',key,'to_bl =','cold =')+block('wear_check',key,'def readback','report ='),scope)
scope['readback']({**{n:cold[n] for n in ['A_QY_RunLeft','A_QY_RunRight','A_QY_RunBack']},**start,**candidate})
def sample(k,t):
    dur,seq=tracks[k]
    u=min(dur,max(0,t))*120
    i=min(len(seq)-2,int(u))
    return blend(seq[i],seq[i+1],u-i)
def track(t):
    return sample('RunStart',t) if t<.2 else sample('Run',(t+.1)%.6) if t<1.1 else sample('RunStop',t-1.1)
src=list(csv.DictReader((out/('hem04twelve.csv' if angle==12 else 'hem04arm.csv')).open()))
with (out/f'hemUE{angle}.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n').writerow
    w(['clip','i','L','armL','R','armR','lx','ly','lz','rx','ry','rz','gap','details','errLmm','errRmm'])
    index=0
    for k in ['direct','RunLeft','RunRight','RunBack']:
        hits=[]
        errs=[]
        for i in range(157 if k=='direct' else 73):
            t=i/120
            for a in ([0] if k=='direct' else [t/.6,1-t/.6,.5]):
                p=track(t) if k=='direct' else blend(sample('Run',t),sample(k,t),a)
                v=values(p,t if k=='direct' else .5)
                if any(v[:4]):hits.append(i)
                ref=src[index]
                assert int(ref['i'])==i
                err=[math.dist([float(ref[s+c]) for c in 'xyz'],v[n:n+3]) for s,n in [('l',4),('r',7)]]
                errs.append(err)
                w([ref['clip'],i,*v,*[round(x,4) for x in err]])
                index+=1
        print(k,len(hits),hits[:8],np.max(errs,axis=0),flush=True)
    assert index==814
