"""Private UV for belt and tail. Integer chart layout in 2K pixel units."""
import sys,numpy as np,json
from pathlib import Path
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29').resolve()
sys.path.insert(0,str(root))
import zone_repack as z
folder,out=map(Path,sys.argv[-2:])
out.mkdir(exist_ok=False)
pack={}
parts=['QY_Belt','QY_Tail_L']
raw=[]
for n in parts:
    name=n[3:]
    a=np.load(folder/(name+'.npz'))
    u=(a['uv']*2048).astype('f')
    if name=='Tail_L':
        u[7555:]=np.load(root/'Assembly/PreflightB/corners.npz')[name]
        u[7555:,:,0]+=2048
    assert (z.area(u.astype(float))>0).all()
    raw.append(u)
    pack[n+'_faces']=np.arange(len(u),dtype='i')
owner=np.repeat(parts,list(map(len,raw)))
uv=np.concatenate(raw)
conflicts=z.conflicts(uv.astype(float))
print('Before',len(conflicts),flush=True)
new,regs=z.layout(uv,owner,conflicts,1.34,5)
print('regions',len(regs),sum((x1-x+10)*(y1-y+10) for x,y,x1,y1,_ in regs))
assert not z.conflicts(new.astype(float)) and not len(z.missing(new.astype(float))) and z.area(new.astype(float)).min()>1
index=np.zeros(len(uv),'i')
for i,(*_,ix) in enumerate(regs):index[ix]=i+1
for n in parts:
    pack[n]=new[owner==n]
    pack[n+'_chart']=index[owner==n]
pack['Sash_bounds']=np.array([b[:4] for b in regs],'i')
np.savez_compressed(out/'Sash.npz',**pack)
