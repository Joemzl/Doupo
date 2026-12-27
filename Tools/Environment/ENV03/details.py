"""Diagnostics for the UE03 rear seam, leaf tips and cloth. Does not mutate delivery data."""
from a01 import np,OUT,ROOT
from verify import mesh
from PIL import Image
def slivers(p):
    lo=p.min(1)
    hi=p.max(1)
    v=np.linalg.norm(p-np.roll(p,1,axis=1),axis=2)
    # Bamboo culms legitimately bridge >2m, their lower endpoint is buried.
    flags=(v.max(1)>145)&(lo[:,2]>3)&(lo[:,2]<30)&(hi[:,2]>170)
    return int(flags.sum())
p=mesh("Verge")
old_bytes=(OUT.parent/'UE02/SM_Verge.glb').read_bytes()
import struct,json
size=struct.unpack_from('<I',old_bytes,12)[0]
count=json.loads(old_bytes[20:20+size])['accessors'][0]['count']
old=np.frombuffer(old_bytes,dtype='<f4',offset=28+size,count=count*3)
old=old.reshape(-1,3,3)[:,:,[0,2,1]]*100
print('long triangles at flattened leaf height, UE02 -> UE06',slivers(old),slivers(p))
assert slivers(old)>0 and slivers(p)==0
for key in ['Sky','Summits']:
    tex=np.asarray(Image.open(OUT/('T_'+key+'.png')),dtype=int)
    diff=abs(tex[:,0]-tex[:,-1]).max()
    print('maximum end-column delta',key,diff)
    assert diff==0
p=mesh('Ridges')
for j,group in enumerate(np.split(p,3)):
    first=group[:10]
    last=group[-10:]
    assert np.allclose(first[::2,0],last[::2,1],atol=.001)
    assert np.allclose(first[-1,2],last[-1,1],atol=.001)
    print('closed contour',j+1)
p=mesh('TrainingTarget')
print('target overall R',round(float(np.linalg.norm(p[:,:,:2],axis=2).max()),4))
assert np.linalg.norm(p[:,:,:2],axis=2).max()<26.001
print('detail PASS')
