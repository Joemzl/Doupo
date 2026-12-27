"""Bake05 f553785: rebuild Portrait BaseColor only. Preserve all unrelated source bytes per texel."""
from pathlib import Path
from hashlib import sha256
from scipy.ndimage import distance_transform_edt,find_objects
import json,sys,numpy as np,cv2
layout,slots,xyz,albedo,out=map(Path,sys.argv[1:])
def sha(p):return sha256(p.read_bytes()).hexdigest()
assert sha(layout)=="81b745dbe4b70b8336f8521be836e409131223e65c40496de0e5efd9e7e04009"
assert sha(slots)=="439dc6394c21bef8f4784e40cd9f041ba6759fda3ff01e1a90db6c24a388f542"
assert sha(albedo)=="885633ae543fe442abc73bd7397d0eebcb430f2d65755b1a1f7f9d3981a0cfb1"
assert albedo.resolve()!=out.resolve()
uv=np.load(layout)
slots=np.load(slots)
sheet=uv["Portrait_tiles"]
name="QY_Head_H35"
def linear(a):return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(x):return np.where(x<.0031308,12.92*x,1.055*np.power(x,1/2.4)-.055)
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def nape05(pos,base):
    # Input mm from the original A pose and linear RGB. Preserve blue-black hair and skin detail.
    x,y,z=pos.T
    r,g,b=base.T
    area=smooth(18,25.8,y)*(1-smooth(33.6,41,y))*(1-smooth(20,26.5,abs(x)))
    area*=smooth(1449,1460,z)*(1-smooth(1492.5,1501.5,z))
    tone=smooth(.016,.075,r-g)*smooth(.055,.16,r)
    weight=.946*area*tone
    shade=1-.105*smooth(1476.5,1493.5,z)
    target=shade[:,None]*np.array([.944,.613,.393])
    return base+weight[:,None]*(target-base)
def det(u,v):return u[:,0]*v[:,1]-u[:,1]*v[:,0]
def raster(t):
    low=np.floor(t.min(1)).astype(int)
    dims=np.ceil(t.max(1)).astype(int)-low
    size=dims.prod(1)
    ids=np.repeat(np.arange(len(t)),size)
    delta=np.arange(len(ids))-np.repeat(size.cumsum()-size,size)
    pos=low[ids]+np.stack((delta%dims[ids,0],delta//dims[ids,0]),axis=1)
    a,b,c=t[ids].transpose(1,0,2)-pos-.5
    w=np.stack((det(b,c),det(c,a),det(a,b)),axis=1)
    keep=(w>0).all(1)
    w=w[keep]
    return ids[keep],pos[keep,0],pos[keep,1],w/w.sum(1,keepdims=True)
# Reconstruct Bake05 guard texel ownership. Active charts retain their own Detail corners.
raw=cv2.imread(str(albedo),cv2.IMREAD_UNCHANGED)[::-1,:,::-1].copy()
assert raw.shape==(2048,2048,3)
coords=np.load(xyz)[uv[name+"_loops"]]
dst=raw.copy()
grid=sheet.repeat(4,0).repeat(4,1)
core=np.zeros_like(grid)
active=np.zeros_like(grid,dtype=bool)
hit=np.zeros_like(active)
faces=set()
for n in slots.files:
    tri=uv[n][uv[n+"_loops"]].astype(float)
    tags=uv[n+"_chart"]
    cx,cy=(tri.mean(1)//4).astype(int).T
    if not np.array_equal(sheet[cy,cx],tags):continue
    fi=uv[n+"_faces"]
    for start in range(0,len(tri),512):
        i,x,y,w=raster(tri[start:start+512])
        i+=start
        assert not core[y,x].any()
        core[y,x]=tags[i]
        active[y,x]=slots[n][fi[i]]!=2
        if n!=name:continue
        pos=np.einsum("ij,ijk->ik",w,coords[i])
        base=linear(raw[y,x]/255)
        patch=nape05(pos,base)
        col=np.rint(srgb(patch)*255).astype('uint8')
        use=(col!=raw[y,x]).any(1)&active[y,x]
        dst[y[use],x[use]]=col[use]
        hit[y[use],x[use]]=True
        faces.update(fi[i[use]].tolist())
assert 38287 in faces and 43566 not in faces
owner=np.arange(grid.size,dtype=np.int32).reshape(grid.shape)
assert np.array_equal(grid[core!=0],core[core!=0])
for idx,rect in enumerate(find_objects(grid),1):
    indices=distance_transform_edt(core[rect]!=idx,return_distances=False,return_indices=True)
    mask=grid[rect]==idx
    view=owner[rect]
    view[mask]=view[tuple(indices)][mask]
free=grid==0
nn=distance_transform_edt(free,return_distances=False,return_indices=True)
owner[free]=owner[tuple(nn)][free]
chart=core.ravel()[owner]
used=np.bincount(chart[active],minlength=grid.max()+1)[chart]>0
nn=distance_transform_edt(~used,return_distances=False,return_indices=True)
y,x=np.where(~used)
iy,ix=nn[:,y,x]
cells=used.reshape(128,16,128,16).transpose(0,2,1,3).reshape(128,128,256)
r,c=y//16,x//16
first=cells.argmax(2)[r,c]
local=cells.any(2)[r,c]&((iy//16!=r)|(ix//16!=c))
iy[local]=(16*r+first//16)[local]
ix[local]=(16*c+first%16)[local]
owner[y,x]=owner[iy,ix]
assert np.array_equal(raw,raw.reshape(-1,3)[owner]),"original guard mismatch"
result=dst.reshape(-1,3)[owner]
diff=(result!=raw).any(2)
assert np.array_equal(diff&active,hit)
assert np.array_equal(diff,hit.ravel()[owner])
assert cv2.imwrite(str(out),result[::-1,:,::-1])
assert np.array_equal(cv2.imread(str(out))[::-1,:,::-1],result)
report=dict(source=sha(albedo),output=sha(out),core=int(hit.sum()),changed=int(diff.sum()),padding=int(diff.sum()-hit.sum()),faces=sorted(faces),charts=sorted(map(int,np.unique(core[hit]))))
print({k:v if k!="faces" else len(v) for k,v in report.items()})
out.with_suffix(".json").write_text(json.dumps(report,indent=2))
