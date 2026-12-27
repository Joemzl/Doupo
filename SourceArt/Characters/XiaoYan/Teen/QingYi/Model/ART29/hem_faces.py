"""Zero-based face IDs touched by Hem05 in the B03b reference mesh."""
from pathlib import Path
import numpy as np,bpy,sys,csv,hashlib
root=Path(__file__).resolve().parent/'Assembly'
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'
m=bpy.data.objects['QY_FrontFlap'].data
f=np.array([p.vertices[:] for p in m.polygons])
a=np.load(root/'Hem04/Front.npz')
b=np.load(root/'Hem05/Front05.npz')
assert a['signature']==b['signature']
names=sorted(n for n in a.files if n!='signature')
mm=np.stack([np.linalg.norm(a[n]-b[n],axis=1)[f].max(1)*1000 for n in names],1)
use=np.flatnonzero(mm.max(1)>0)
print(len(use),dict(zip(names,(mm>0).sum(0).tolist())))
with Path(sys.argv[-1]).open('x',newline='') as g:
    w=csv.writer(g,lineterminator='\n')
    w.writerow(['face','v0','v1','v2',*names])
    for i in use:w.writerow([i,*f[i],*np.round(mm[i],6)])
