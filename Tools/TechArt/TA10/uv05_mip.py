"""Count UV05 texel centers owned by more than one chart per mip block, before padding."""
from pathlib import Path
import json,numpy as np
folder=Path(__file__).resolve().parents[3]/"Saved/TA10/UV05"
layout=np.load(folder/"Layout.npz")
slots=np.load(folder/"Slots.npz")
groups=["Portrait","Arms"]
tiles=[layout[n+"_tiles"] for n in groups]
owners=np.zeros((2,2048,2048),np.int32)
items=np.zeros_like(owners)
def cross(a,b):
    return a[:,0]*b[:,1]-a[:,1]*b[:,0]
stats={}
names=sorted(slots.files)
for j,n in enumerate(names,1):
    polys=layout[n][layout[n+"_loops"]].astype(float)
    tags=layout[n+"_chart"]
    ctr=np.floor(polys.mean(1)/4).astype(int)
    choices=[i for i,t in enumerate(tiles) if np.array_equal(t[ctr[:,1],ctr[:,0]],tags)]
    assert len(choices)==1,(n,choices)
    sheet=choices[0]
    assert set(slots[n])<={sheet,2}
    area=cross(polys[:,1]-polys[:,0],polys[:,2]-polys[:,0])/2
    assert area.min()>1,n
    for start in range(0,len(tags),512):
        t=polys[start:start+512]
        low=np.floor(t.min(1)).astype(int)
        size=np.ceil(t.max(1)).astype(int)-low
        length=size.prod(1)
        ids=np.repeat(np.arange(len(t)),length)
        k=np.arange(len(ids))-np.repeat(length.cumsum()-length,length)
        pos=low[ids]+np.column_stack((k%size[ids,0],k//size[ids,0]))
        a,b,c=t[ids].transpose(1,0,2)-pos-.5
        ok=(cross(a,b)>0)&(cross(b,c)>0)&(cross(c,a)>0)
        assert np.bincount(ids[ok],minlength=len(t)).min()>=1,n
        x,y=pos[ok].T
        assert len(np.unique(y*2048+x))==len(x) and not owners[sheet,y,x].any()
        owners[sheet,y,x]=tags[start+ids[ok]]
        items[sheet,y,x]=j
        assert np.array_equal(tiles[sheet][y//4,x//4],owners[sheet,y,x])
    stats[n]=dict(sheet=groups[sheet],min_px2=round(float(area.min()),6))
for i in range(2):
    for size in (256,128):
        step=2048//size
        blocks=owners[i].reshape(size,step,size,step)
        lo=np.min(blocks,axis=(1,3),where=blocks>0,initial=2**30)
        hi=blocks.max((1,3))
        mixed=(hi>lo).repeat(step,0).repeat(step,1)
        cnt=np.bincount(items[i][mixed],minlength=len(names)+1)
        for j,n in enumerate(names,1):
            if stats[n]["sheet"]==groups[i]:stats[n][str(size)]=int(cnt[j])
        print(groups[i],size,int(cnt[1:].sum()),[(n,int(cnt[j])) for j,n in enumerate(names,1) if cnt[j] and (n.startswith("QY_") or n.startswith("Lid"))])
(folder/"centers.json").write_text(json.dumps(stats,indent=2)+"\n")
