"""Final-shape atlas study. No baking. UV coordinates in 2048 texel units."""
from pathlib import Path
import numpy as np,json,sys,cv2,math
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29').resolve()
sys.path.insert(0,str(root))
import zone_repack as z
src,dst=map(Path,sys.argv[-2:])
dst.mkdir(exist_ok=False)
data=dict(np.load(src/'input.npz'))
table=json.loads((src/'input.json').read_bytes())
def factor(n,u):
    if n=='QY_Head_H35':return np.where(u[:,0,0]>=8180,.835,.62)
    if n=='QY_Neck':return np.full(len(u),.74)
    if not table[n]['tex']:return np.full(len(u),1.15)
    if 'Belt' in n or 'Tail' in n:return np.full(len(u),1.07)
    if 'Trouser' in n or 'Boot' in n:return np.full(len(u),.76)
    return np.full(len(u),.98)
def split(n):
    u=data[n][data[n+'_loops']].astype('f')
    idx=data[n+'_faces']
    if n.startswith(('QY_Facing','QY_Lining')):
        width=40 if 'Lining' in n else 12
        face=np.arange(len(idx)//2)
        corner=np.array([[0,0],[1,0],[1,1],[0,1]])
        v=(np.stack([face%width,face//width],1)[:,None,:]+corner)*[4,6]
        u=v.reshape(-1,2)[data[n+'_loops']].astype('f')
    tone=factor(n,u)
    before=z.area(u.astype(float))*tone**2
    problems=z.conflicts(u.astype(float))
    bad=set(np.flatnonzero(before<1.08))
    for retry in range(3):
        parts=z.charts(u,np.zeros(len(u),'i'),problems,bad)
        records=[]
        sample=np.zeros_like(u)
        for ix in parts:
            t=z.orient(u[ix])*tone[ix[0]] if retry==0 or len(ix)==1 else first[ix].astype(float)
            t-=np.floor(t.min((0,1)))
            if len(ix)==1:
                t*=max(1.,math.sqrt(1.08/before[ix[0]]))
                if t[:,:,0].max()<1.4:
                    gain=1.4/t[:,:,0].max()
                    t[:,:,0]*=gain
                    t[:,:,1]/=gain
                t+=(.5-t.mean((0,1)))%1.
            sample[ix]=t
            records.append((ix,t))
        if not retry:first=sample.copy()
        missed=z.missing(sample.astype(float))
        if not len(missed):break
        bad.update(missed)
    assert not len(missed),(n,missed[:3])
    labels=np.zeros(len(u),'i')
    for i,(ix,t) in enumerate(records):labels[ix]=i
    if len(np.unique(idx))!=len(idx):
        assert not np.any((np.diff(idx)==0)&(np.diff(labels)!=0)),n
    return records,sample,labels
for sheet in ['Portrait','Arms']:
    info={};samples={}
    for n,meta in table.items():
        if meta['sheet']!=sheet:continue
        records,sample,labels=split(n)
        dims=np.array([np.ceil(t.max((0,1))) for ix,t in records])
        area=z.area(sample.astype(float)).sum()
        samples[n]=sample;samples[n+'_labels']=labels
        info[n]=[int(area),len(records),*[int(np.prod(dims+2*x,1).sum()) for x in (2,3,4,5)]]
        if meta['tex']:print(n,info[n],flush=True)
    print(sheet,np.sum(list(info.values()),0),flush=True)
    np.savez_compressed(dst/(sheet+'.npz'),**samples)
    (dst/(sheet+'.json')).write_text(json.dumps(info,indent=2)+'\n')
