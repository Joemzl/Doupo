"""FaceP1 supplemental UV check. Pixel units, zero-based polygon IDs."""
import numpy as np,cv2,sys,json,csv,math
from pathlib import Path
from collections import defaultdict
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def det(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def area(u):return .5*det(u[:,1]-u[:,0],u[:,2]-u[:,0])
def candidates(u):
    low=u.min(1);high=u.max(1)
    prev=defaultdict(list)
    pts=[]
    for i,(x,y) in enumerate((low/14).astype(int)):
        a,b=(high[i]/14).astype(int)
        found=set()
        for j in range(x,a+1):
            for k in range(y,b+1):
                row=prev[j,k]
                found.update(row)
                row.append(i)
        pts.extend((p,i) for p in found)
    pairs=np.array(pts,dtype='i')
    return pairs
def conflicts(u):
    pairs=candidates(u)
    low=u.min(1);high=u.max(1)
    i,j=pairs.T
    pairs=pairs[(np.minimum(high[i],high[j])-np.maximum(low[i],low[j])>0).all(1)]
    for side in (0,1):
        a,b=[u[k] for k in pairs[:,::1 if side==0 else -1].T]
        keep=np.ones(len(a),bool)
        for ix in range(3):
            t=det((a[:,(ix+1)%3]-a[:,ix])[:,None,:],b-a[:,ix,None,:])
            keep&=t.max(1)>1e-8
        pairs=pairs[keep]
    result=[]
    for i,j in pairs:
        t=u[[i,j]].copy()
        t-=t.min((0,1))
        value,_=cv2.intersectConvexConvex(*t.astype('f'))
        result.append((int(i),int(j),float(value)))
    return result
def graphs(u,owner):
    edges=defaultdict(list)
    for ix,(a,b,c) in enumerate(u.view(np.int64).reshape(-1,3)):
        for x,y in [(a,b),(b,c),(c,a)]:edges[(owner[ix],min(x,y),max(x,y))].append(ix)
    rows=[(a,b) for ab in edges.values() if len(ab)==2 for a,b in [ab]]
    i,j=np.array(rows).T
    return coo_matrix((np.ones(len(i)),(i,j)),shape=(len(u),len(u))).tocsr()
def sheets(folder):
    data=json.loads((folder/'Zones.json').read_bytes())
    a=np.load(folder/'Zones.npz')
    for group in ['Portrait','Arms']:
        names=[n for n,t in data.items() if t['sheet']==group]
        f=np.concatenate([a[n+'_faces'] for n in names])
        u=np.concatenate([a[n] for n in names])
        owner=np.repeat(names,[len(a[n]) for n in names])
        yield group,names,owner,f,u
def charts(u,owner,c,split):
    from collections import deque
    g=graphs(u,owner)
    g=g+g.T
    incompatible=defaultdict(set)
    for i,j,_ in c:
        incompatible[i].add(j)
        incompatible[j].add(i)
    used=set(split)
    parts=[np.array([i],dtype='i') for i in sorted(split)]
    # Flood the connected surface, cutting only when a projected face covers another.
    for i in np.argsort(-area(u),kind='stable').tolist():
        if i in used:continue
        bad=set()
        q=deque([i])
        part=[]
        while q:
            v=q.popleft()
            if v in used or v in bad:continue
            used.add(v)
            part.append(v)
            bad.update(incompatible[v])
            q.extend(g.indices[g.indptr[v]:g.indptr[v+1]])
        parts.append(np.array(part,dtype='i'))
    return parts
def orient(u):
    flat=u.reshape(-1,2)
    (_, _),_,ang=cv2.minAreaRect(flat.astype('f'))
    theta=np.radians(ang)
    c,s=math.cos(theta),math.sin(theta)
    v=u@np.array([[c,-s],[s,c]])
    if np.prod(np.ptp(flat,0)+10)<np.prod(np.ptp(v.reshape(-1,2),0)+10):v=u.astype(float)
    if np.ptp(v[:,:,0])>np.ptp(v[:,:,1]):v=np.stack([v[:,:,1],-v[:,:,0]],2)
    return v-v.min((0,1))
def segment(u,ch,sc,minimum):
    parts=[]
    for ix in ch:
        v=orient(u[ix])
        small=area(v)*sc**2<minimum
        if not small.any():
            parts.append((ix,v*sc))
            continue
        assert len(ix)==1
        for k in ix[small]:
            t=orient(u[[k]])
            ratio=math.sqrt(minimum/area(t)[0])
            t*=ratio
            if t[:,:,0].max()<1.4:
                gain=1.4/max(t[:,:,0].max(),1e-6)
                t[:,:,0]*=gain
                t[:,:,1]/=gain
            parts.append((np.array([k]),t))
    return parts
def boxes(u,parts,pad):
    height=np.zeros(2048,dtype='i')
    packed=np.zeros_like(u)
    regions=[]
    for ix,t in sorted(parts,key=lambda row:-row[1][:,:,1].max()):
        w,h=np.ceil(t.max((0,1))).astype(int)+2*pad
        if w>2048 or h>2048:return None
        # Constant-time max filter per column, with a left-aligned kernel.
        top=cv2.dilate(height[None].astype('f'),np.ones((1,w),'uint8'),anchor=(0,0))[0,:2049-w]
        x=int(top.argmin());y=int(top[x])
        if y+h>2048:return None
        packed[ix]=t+[x+pad,y+pad]
        height[x:x+w]=y+h
        regions.append([int(pad+x),int(pad+y),int(x+w-pad),int(y+h-pad),ix.tolist()])
    return packed,regions
def missing(u):
    low=np.floor(u.min(1)).astype('i')
    dim=np.ceil(u.max(1)).astype('i')-low
    sizes=dim[:,0]*dim[:,1]
    good=np.zeros(len(u),bool)
    for start in range(0,len(u),1600):
        sl=slice(start,start+1600)
        idx=np.repeat(np.arange(start,min(start+1600,len(u))),sizes[sl])
        offset=np.arange(len(idx))-np.repeat(np.cumsum(sizes[sl])-sizes[sl],sizes[sl])
        p=low[idx]+np.stack([offset%dim[idx,0],offset//dim[idx,0]],1)+.5
        a,b,c=u[idx].transpose(1,0,2)
        within=(det(b-a,p-a)>1e-6)&(det(c-b,p-b)>1e-6)&(det(a-c,p-c)>1e-6)
        good[idx[within]]=True
    return np.flatnonzero(~good)
def layout(u,owner,c,sc,pad):
    split=set(np.flatnonzero(area(u)*sc**2<1.05))
    for _ in range(5):
        ch=charts(u,owner,c,split)
        parts=segment(u,ch,sc,1.05)
        for i,(ix,t) in enumerate(parts):
            if len(ix)==1:
                # Anchor a texel centre in isolated slivers, limit extreme aspect ratio.
                if t[:,:,0].max()<1:
                    gain=1/t[:,:,0].max()
                    t[:,:,0]*=gain
                    t[:,:,1]/=gain
                q=t.mean((0,1))
                parts[i]=(ix,t+(.5-q)%1.)
        placed=boxes(u,parts,pad)
        if placed is None:return None
        new,regions=placed
        miss=missing(new.astype(float))
        print('layout',sc,len(parts),len(miss),flush=True)
        if not len(miss):return new,regions
        split.update(miss)
    return None
def main():
    src=Path(__file__).resolve().parent/'Assembly/FaceP1'
    dst=Path(sys.argv[-1])
    dst.mkdir(exist_ok=False)
    result={}
    packed={}
    with (dst/'overlap.csv').open('w',newline='') as old,(dst/'faces.csv').open('w',newline='') as changes:
        ow,cw=[csv.writer(f,lineterminator='\n') for f in (old,changes)]
        ow.writerow(['sheet','partA','faceA','partB','faceB','before_px2','after_px2'])
        cw.writerow(['sheet','part','face','before_px2','after_px2','before_no_center','after_no_center','chart'])
        for group,names,owner,f,u in sheets(src):
            c=conflicts(u.astype(float))
            assert sum(a>1 for _,_,a in c)==(748 if group=='Portrait' else 182)
            missed=set(missing(u.astype(float)))
            for i,j,a in c:ow.writerow([group,owner[i],f[i],owner[j],f[j],round(a,7),0])
            scale=1 if group=='Portrait' else .9
            new,regions=layout(u,owner,c,scale,5)
            assert not conflicts(new.astype(float)) and not len(missing(new.astype(float)))
            before=area(u.astype(float))
            after=area(new.astype(float))
            assert after.min()>1 and new.min()>=5 and new.max()<=2043
            grid=np.zeros((2048,2048),np.int32)
            labels=np.zeros(len(new),'i')
            # Check the full chart bounds, including the empty pixels at concavities.
            for label,(x,y,x1,y1,ix) in enumerate(regions,1):
                block=grid[y-5:y1+5,x-5:x1+5]
                assert x>=5 and y>=5 and x1<=2043 and y1<=2043 and not block.any()
                block[:]=label
                labels[ix]=label
                assert np.all(new[ix].min((0,1))>=[x,y]) and np.all(new[ix].max((0,1))<=[x1,y1])
            assert labels.all()
            for i in sorted(missed.union(np.flatnonzero(before<1)).union(i for a,b,_ in c for i in (a,b))):
                cw.writerow([group,owner[i],f[i],round(before[i],7),round(after[i],7),int(i in missed),0,labels[i]])
            for n in names:
                idx=owner==n
                packed[n]=new[idx]
                packed[n+'_faces']=f[idx]
                packed[n+'_chart']=labels[idx]
            packed[group+'_bounds']=np.array([b[:4] for b in regions],'i')
            result[group]=dict(faces=len(f),overlap_before=len(c),over_one_before=sum(a>1 for _,_,a in c),
                no_center_before=len(missed),before_min=float(before.min()),below_one_before=int(sum(before<1)),
                charts=len(regions),common_scale=scale,coverage=float(after.sum()/2048**2),min_area=float(after.min()),
                overlap_after=0,below_one_after=0,no_center_after=0,border_each_side=5,chart_boxes_collide=0)
    np.savez_compressed(dst/'Zone02.npz',**packed)
    with np.load(dst/'Zone02.npz') as check:
        for n,a in packed.items():assert np.array_equal(check[n],a)
    (dst/'layout.json').write_text(json.dumps(result,indent=1)+'\n',encoding='utf8')
    print(result)
if __name__=='__main__':main()
