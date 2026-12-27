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
    if w*h<26:return np.ones((h,w),'uint8')
    outline=np.zeros((h*unit,w*unit),'uint8')
    # Rasterise triangles separately. A common contour fill could cancel shared pixels.
    for pts in np.floor(u+p).astype('i'):
        cv2.fillConvexPoly(outline,pts,1)
    ext=cv2.dilate(outline,np.ones((2*p+1,)*2,'uint8'))
    return ext.reshape(h,unit,w,unit).max((1,3))
def prep(sheet):
    sheetdata=dict(np.load(layout/(sheet+'.npz')))
    records=[]
    result={}
    for n in table:
        if table[n]['sheet']!=sheet:continue
        uv=sheetdata[n]
        labels=sheetdata[n+'_labels']
        result[n]=np.zeros_like(uv)
        groups=np.split(np.argsort(labels,kind='stable'),np.cumsum(np.bincount(labels))[:-1])
        for ix in groups:
            large=len(ix)>6
            p=3 if large else 2
            t=uv[ix]
            tile=shape(t,p,4)
            records.append((n,ix,t,p,tile))
    print(sheet,len(records),sum(int(r[-1].sum()) for r in records)*16,flush=True)
    return result,records
def place(sheet):
    result,records=prep(sheet)
    owner=np.zeros((512,512),'i')
    cache={}
    charts={n:np.zeros(len(t),'i') for n,t in result.items()}
    def priority(row):
        n,ix,t,p,tile=row
        return max(tile.shape),int(tile.sum())
    for chart,(n,ix,t,p,tile) in enumerate(sorted(records,key=priority,reverse=True),1):
        h,w=tile.shape
        if n=='QY_Head_H35':
            side=int(data[n][data[n+'_loops'][ix[0],0],0]<8180)
        else:side=int(n.startswith(('QY_Trouser','QY_Boot','QY_Tunic','QY_Back','QY_Front')))
        if h*w<26:
            key=h,w,side
            if key not in cache:
                free=cv2.erode((owner==0).astype('uint8'),np.ones((h,w),'uint8'),anchor=(0,0),borderType=cv2.BORDER_CONSTANT,borderValue=0)
                y,x=np.where(free)
                order=np.argsort(-(y+(511-x if side else x)),kind='stable')
                cache[key]=list(zip(y[order].tolist(),x[order].tolist()))
            options=cache[key]
            while options:
                y,x=options.pop()
                if not owner[y:y+h,x:x+w].any():break
            else:raise RuntimeError((n,chart,h,w,int((owner==0).sum())))
        else:
            cross=cv2.matchTemplate((owner>0).astype('uint8'),tile,cv2.TM_CCORR)
            y,x=np.where(cross<.5)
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
