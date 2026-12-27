"""Pack two physical UV sheets on the locked Body04. Validate triangle interiors independently."""
from pathlib import Path
import sys,math,json,cv2,numpy as np
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29').resolve()
sys.path.insert(0,str(root))
import zone_repack as z
src,layout,out=map(Path,sys.argv[-3:])
out.mkdir(exist_ok=False)
data=dict(np.load(src/'input.npz'))
table=json.loads((src/'input.json').read_bytes())
cv2.setNumThreads(2)
def shape(u,p,unit):
    upper=np.ceil(u.max((0,1))).astype(int)
    w,h=(upper+2*p+unit-1)//unit
    if w*h<6:return np.ones((h,w),'uint8')
    outline=np.zeros((h*unit,w*unit),'uint8')
    # Rasterise triangles separately. A common contour fill could cancel shared pixels.
    for pts in np.floor(u+p).astype('i'):
        cv2.fillConvexPoly(outline,pts,1)
    ext=cv2.dilate(outline,np.ones((2*p+1,)*2,'uint8'))
    return ext.reshape(h,unit,w,unit).max((1,3))
head=np.zeros(len(data["QY_Head_H35_faces"]),bool)
head[data["FaceIds"]]=True
def tier(n,ix):
    if n=='QY_BackFlap' and len(ix)>18:return 16
    if n.startswith(('QY_Facing','QY_Lining')):return 8
    if n.startswith(('Orbital','Lid')):return 8
    if n=='QY_Head_H35' and len(ix)>50 and np.mean(head[ix])>.78:return 16
    if n.startswith(('QY_Sleeve','QY_Cuff','QY_Belt','QY_Collar','QY_Tail','QY_Tunic','QY_FrontFlap')):return 16
    if n.startswith(('QY_Neck','QY_Trouser','QY_Boot','QY_Front','QY_Back','QY_Forearm','QY_Head')):return 8
    return 4
def prep(sheet):
    sheetdata=dict(np.load(layout/(sheet+'.npz')))
    records=[]
    result={}
    for n in table:
        if table[n]['sheet']!=sheet:continue
        uv=sheetdata[n]
        labels=sheetdata[n+'_labels']
        if n=='QY_Palm_L':
            # Separate two touching folds found by the joint post-projection overlap pass.
            labels[2375]=labels.max()+1
            uv[2375]-=np.floor(uv[2375].min(0))
        result[n]=np.zeros_like(uv)
        groups=np.split(np.argsort(labels,kind='stable'),np.cumsum(np.bincount(labels))[:-1])
        total=0
        for ix in groups:
            if not len(ix):continue
            step=tier(n,ix)
            p=step//2
            t=uv[ix]
            tile=shape(t,p,step)
            f=step//4
            tile=tile.repeat(f,0).repeat(f,1)
            records.append((n,ix,t,p,tile))
            total+=int(tile.sum())*16
        if table[n]['tex']:print(n,len(groups),total,flush=True)
    print(sheet,len(records),sum(int(r[-1].sum()) for r in records)*16,flush=True)
    return result,records
def place(sheet):
    result,records=prep(sheet)
    owner=np.zeros((512,512),'i')
    cache={}
    charts={n:np.zeros(len(t),'i') for n,t in result.items()}
    def priority(row):
        n,ix,t,p,tile=row
        return max(tile.shape)+tier(n,ix)*.86,int(tile.sum())
    for chart,(n,ix,t,p,tile) in enumerate(sorted(records,key=priority,reverse=True),1):
        h,w=tile.shape
        if n=='QY_Head_H35':
            side=int(data[n][data[n+'_loops'][ix[0],0],0]<8180)
        else:side=int(n.startswith(('QY_Trouser','QY_Boot','QY_Tunic','QY_Back','QY_Front')))
        align=tier(n,ix)//4
        if h*w<6:
            key=h,w,side,align
            if key not in cache:
                free=cv2.erode((owner==0).astype('uint8'),np.ones((h,w),'uint8'),anchor=(0,0),borderType=cv2.BORDER_CONSTANT,borderValue=0)
                y,x=np.where(free[::align,::align]);x*=align;y*=align
                order=np.argsort(-(y+(511-x if side else x)),kind='stable')
                cache[key]=list(zip(y[order].tolist(),x[order].tolist()))
            options=cache[key]
            while options:
                y,x=options.pop()
                if not owner[y:y+h,x:x+w].any():break
            else:raise RuntimeError((n,chart,h,w,int((owner==0).sum())))
        else:
            cross=cv2.matchTemplate((owner>0).astype('uint8'),tile,cv2.TM_CCORR)
            y,x=np.where(cross[::align,::align]<.5);x*=align;y*=align
            assert len(x),(chart,h,w,int((owner==0).sum()))
            j=np.argmin(y*1.2+(511-x if side else x))
            x=int(x[j]);y=int(y[j])
        region=owner[y:y+h,x:x+w]
        assert not region[tile>0].any()
        region[tile>0]=chart
        result[n][ix]=t+[x*4+p,y*4+p]
        charts[n][ix]=chart
    a=np.concatenate(list(result.values())).astype(float)
    hits=z.conflicts(a)
    miss=z.missing(a)
    print('layout',sheet,len(hits),len(miss),z.area(a).min(),flush=True)
    if hits:
        obj=np.concatenate([np.repeat(n,len(t)) for n,t in result.items()])
        ids=np.concatenate([np.arange(len(t)) for t in result.values()])
        for i,j,v in hits[:6]:print('conflict',obj[i],ids[i],obj[j],ids[j],v,flush=True)
    assert not hits and not len(miss) and z.area(a).min()>1
    for n,u in result.items():
        loops=data[n+'_loops']
        uv=np.zeros((loops.max()+1,2),'f')
        uv[loops]=u
        assert np.array_equal(uv[loops],u),n
        pack[n]=uv
        pack[n+'_chart']=charts[n]
        for key in ('_slots','_loops','_faces'):pack[n+key]=data[n+key]
        areas=z.area(u.astype(float))
        mm2=data[n+'_mm2']
        density=np.sqrt(areas/mm2)
        table[n].update(uv_area=float(areas.sum()),islands=len(np.unique(charts[n])),minimum=float(areas.min()),px_per_mm=float(np.sqrt(areas.sum()/mm2.sum())),p05_p50_p95=np.percentile(density,[5,50,95]).tolist())
    pack[sheet+'_tiles']=owner
    return dict(triangles=len(a),charts=len(records),min_area=float(z.area(a).min()),coverage=float(z.area(a).sum()/2048**2),reserve=float(np.mean(owner>0)),overlap=len(hits),uncovered=len(miss))
pack={}
summary={}
for sheet in ['Portrait','Arms']:
    summary[sheet]=place(sheet)
    np.savez_compressed(out/'Layout.npz',**pack)
    (out/'density.json').write_text(json.dumps(dict(summary=summary,parts=table),indent=1)+'\n')
