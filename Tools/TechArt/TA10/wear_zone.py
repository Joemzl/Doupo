"""Read the actual Zone02 UV corners and intersect triangles independently in float64."""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import shutil,bpy,numpy as np,json
root=Path(__file__).resolve().parents[3]
assert Path.cwd()==root and root.name=="TA-10"
art=root.parent/"ART-29/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly"
lab=root/"Saved/TA10/BWear/Zone02"
lab.mkdir(exist_ok=True)
inputs={"FaceP1/Zones.npz":"101b7846688a388d662c6272fdf760e19fb80afda6e9cb0737171686e17bdce4",
        "Zone02/Zone02.npz":"ffec528f453fae7e3348114cc2aaef5555568cb7a9c6c3d001cbf4f6a8dae860",
        "Zone02/Portrait02.blend":"91ec21357d4dab42bee9a50264e65bd6f7093d036cfc797b6ce6c2fd896ff735"}
for path,h in inputs.items():
    copy=lab/Path(path).name
    shutil.copyfile(art/path,copy)
    assert sha256(copy.read_bytes()).hexdigest()==h
bpy.ops.wm.open_mainfile(filepath=str(lab/"Portrait02.blend"),load_ui=False,use_scripts=False)
old=np.load(lab/"Zones.npz")
new=np.load(lab/"Zone02.npz")
def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def intersect(a,b):
    points=list(a)
    for c,d in zip(b,b[[1,2,0]]):
        if not points:return 0
        out=[]
        x=points[-1]
        u=cross(d-c,x-c)
        for y in points:
            v=cross(d-c,y-c)
            if (u>0)!=(v>0):out.append(x+(y-x)*(u/(u-v)))
            if v>0:out.append(y)
            x,u=y,v
        points=out
    return abs(sum(cross(x-points[0],y-points[0]) for x,y in zip(points[1:],points[2:])))*.5

def analyze(t,ids):
    edges=np.roll(t,-1,axis=1)-t
    area=cross(edges[:,0],edges[:,1])/2
    lo=t.min(1)
    hi=t.max(1)
    bins=defaultdict(list)
    candidates=[]
    for i,((x,y),(u,v)) in enumerate(zip((lo//16).astype(int),(hi//16).astype(int))):
        seen=set()
        for j in range(x,u+1):
            for k in range(y,v+1):
                cell=bins[j,k]
                seen.update(cell)
                cell.append(i)
        if seen:
            a=np.fromiter(seen,dtype=int)
            good=np.flatnonzero(((hi[a]>lo[i])&(lo[a]<hi[i])).all(1))
            candidates.extend((int(j),i) for j in a[good])
    hits=[]
    for off in range(0,len(candidates),16000):
        a,b=np.array(candidates[off:off+16000]).T
        keep=np.ones(len(a),bool)
        for i,j in ((a,b),(b,a)):
            for k in range(3):
                keep &= cross(edges[i,k,None],t[j]-t[i,k,None]).max(1)>1.e-9
        for i,j in zip(a[keep],b[keep]):
            n=intersect(t[i],t[j])
            if n>1.e-7:hits.append((ids[i],ids[j],n))
    no=[]
    for i,((x,y),(u,v)) in enumerate(zip(np.ceil(lo-.5).astype(int),np.floor(hi-.5).astype(int))):
        a,b=np.mgrid[x:u+1,y:v+1]
        pts=np.stack([a.ravel(),b.ravel()],1)+.5
        if not np.any(np.all(cross(edges[i],pts[:,None]-t[i])>=-1.e-8,1)):no.append(i)
    return dict(faces=len(t),minimum=float(area.min()),below1=int((area<1).sum()),noCenter=len(no),
                positive=len(hits),over1=sum(1 for _,_,n in hits if n>1),largest=sorted(hits,key=lambda v:-v[2])[:3])
out={"sha":inputs}
for group in ("Portrait","Arms"):
    keys=[k for k in new if k+"_faces" in new and (k.startswith(("QY_Head","QY_Neck","Lid","Orbital"))==(group=="Portrait"))]
    boxes=new[group+"_bounds"].astype(int)
    cover=np.zeros((2048,2048),np.uint8)
    for x,y,u,v in boxes:
        assert min(x,y)>=5 and max(u,v)<=2043
        roi=cover[x-5:u+5,y-5:v+5]
        assert not roi.any()
        roi[:]=1
    ids=[]
    for k in keys:
        m=bpy.data.objects[k].data
        z=m.uv_layers["Zone02"]
        idx=new[k+"_faces"]
        assert len(set(idx))==len(idx) and np.array_equal(idx,old[k+"_faces"])
        uv=np.array([[z.data[j].uv[:] for j in m.polygons[int(i)].loop_indices] for i in idx])*2048
        assert np.max(abs(uv-new[k]))<.001
        box=boxes[new[k+"_chart"].astype(int)-1]
        assert (uv.min(1)>=box[:,:2]-.001).all() and (uv.max(1)<=box[:,2:]+.001).all()
        ids.extend((k,int(i)) for i in idx)
    stats=dict(boxes=len(boxes),margin=5)
    for version,file in (("before",old),("after",new)):
        stats[version]=analyze(np.concatenate([file[k] for k in keys]).astype(float),ids)
    out[group]=stats
    print(group,stats,flush=True)
(lab/"verified.json").write_text(json.dumps(out,indent=2))
