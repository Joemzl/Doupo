"""Verify group density, original face -> final slot & texel ownership for UV04."""
from pathlib import Path
import numpy as np,cv2,json,sys,csv
from scipy.ndimage import distance_transform_edt
folder,output=map(Path,sys.argv[-2:])
output.mkdir(exist_ok=False)
parts=json.loads((folder/'density.json').read_bytes())['parts']
uv=np.load(folder/'Layout.npz')
def det(a,b):return a[:,0]*b[:,1]-b[:,0]*a[:,1]
def cover(t,tri):
    for start in range(0,len(t),700):
        v=t[start:start+700].astype(float)
        low=np.floor(v.min(1)).astype('i')
        size=np.ceil(v.max(1)).astype('i')-low
        count=np.prod(size,1)
        i=np.repeat(np.arange(len(v)),count)
        pt=np.arange(len(i))-np.repeat(np.cumsum(count)-count,count)
        x,y=(low[i]+np.stack([pt%size[i,0],pt//size[i,0]],1)).T
        a,b,c=v[i].transpose(1,0,2)
        pos=np.stack([x,y],1)+.5
        good=(det(b-a,pos-a)>0)&(det(c-b,pos-b)>0)&(det(a-c,pos-c)>0)
        assert len(np.unique(i[good]))==len(v)
        assert x.min()>=0 and y.min()>=0 and x.max()<2048 and y.max()<2048
        assert not tri[y[good],x[good]].any()
        tri[y[good],x[good]]=start+i[good]+1
totals={}
out={}
slots={}
with (output/'parts.csv').open('w',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow(['object','sheet','triangles','uv_charts','pixels_per_mm','p05','p50','p95','min_px2','core_texels','Head','Cloth','Detail'])
    by_part={}
    for sheet in ('Portrait','Arms'):
        pixels=np.zeros((2048,2048),'i')
        labels=np.zeros_like(pixels)
        for j,(n,m) in enumerate(parts.items(),1):
            if m['sheet']!=sheet:continue
            t=uv[n][uv[n+'_loops']]
            tri=np.zeros_like(pixels)
            cover(t,tri)
            mask=tri>0
            assert not pixels[mask].any(),n
            labels[mask]=uv[n+'_chart'][tri[mask]-1]
            pixels[mask]=j
            # Detail uses per-corner FitColor except facial lids and sockets which use the portrait atlas.
            slot=np.array([2 if m['source'][i]=='Detail' else (0 if sheet=='Portrait' else 1) for i in uv[n+'_slots']],'uint8')
            if n.startswith(('Lid','OrbitalWall','QY_Neck')):slot[:]=0
            slots[n]=slot
            numbers=np.bincount(slot[uv[n+'_faces']],minlength=3)
            for k,val in enumerate(numbers):totals[k]=totals.get(k,0)+int(val)
            writer.writerow([n,sheet,m['tri'],m['islands'],round(m['px_per_mm'],4),*np.round(m['p05_p50_p95'],4),round(m['minimum'],5),int(mask.sum()),*numbers])
        grid=uv[sheet+'_tiles'].repeat(4,0).repeat(4,1)
        mask=pixels>0
        assert np.array_equal(labels[mask],grid[mask])
        idx=distance_transform_edt(grid==0,return_distances=False,return_indices=True)
        filled=grid[tuple(idx)]
        stress=((filled.astype('uint32')*1103515245+12345)>>16)%2
        img=stress.astype('f')
        rgb=np.stack([64+(pixels*53)%185,80+(pixels*33)%165,65+(pixels*17)%190],2)
        rgb[~mask]=[17,22,27]
        cv2.imwrite(str(output/(sheet+'.png')),rgb[::-1].astype('uint8'))
        out[sheet]={'core':int(mask.sum()),'levels':{}}
        if sheet=='Arms':
            before=np.load(Path(__file__).resolve().parent/'Assembly/UV04/Layout.npz' if (Path(__file__).resolve().parent/'Assembly').is_dir() else Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly/UV04/Layout.npz'))
            pressure={}
            for n in ['QY_Tail_L','QY_Cuff_R']:
                q=before[n][before[n+'_loops']]
                tile=before['Arms_tiles'][2:4,14:16]
                caught=[int(i) for i in np.unique(tile) if i in before[n+'_chart']]
                assert caught
                touched=np.flatnonzero(np.isin(before[n+'_chart'],caught))
                target=np.unique(uv[n+'_chart'][touched])
                active=np.isin(labels,target)
                intersections=[]
                for width in (8,16):
                    hits=active.reshape(2048//width,width,2048//width,width).any((1,3))
                    vals=filled.reshape(2048//width,width,2048//width,width)
                    intersections.append(int(np.count_nonzero(hits&(vals.max((1,3))!=vals.min((1,3))))))
                pressure[n]=dict(old=caught,source_faces=before[n+'_faces'][touched].tolist(),new=target.tolist(),mixed_8_16=intersections)
            out['moved_56_2032']=pressure
            out['block_56_2032']=dict(ids=np.unique(filled[8:16,56:64]).tolist(),core_parts=[list(parts)[int(j)-1] for j in np.unique(pixels[8:16,56:64]) if j])
        for level in range(12):
            s=2**level;d=2048//s
            ids=filled.reshape(d,s,d,s)
            foreign=ids.min((1,3))!=ids.max((1,3))
            y=cv2.resize(img,(d,d),interpolation=cv2.INTER_AREA)
            error=np.abs(cv2.resize(y,(2048,2048),interpolation=cv2.INTER_LINEAR)-img)
            if level in (3,4):
                bad=np.bincount(pixels[error>.1],minlength=len(parts)+1)
                weak=np.bincount(pixels[error>.01],minlength=len(parts)+1)
                count=np.bincount(pixels.ravel(),minlength=len(parts)+1)
                mixed=np.bincount(pixels[foreign.repeat(s,0).repeat(s,1)],minlength=len(parts)+1)
                for j,n in enumerate(parts,1):
                    if count[j]:
                        by_part.setdefault(n,{})[str(d)]=[int(count[j]),int(mixed[j]),int(weak[j]),int(bad[j]),round(float(bad[j]*100/count[j]),5)]
            out[sheet]['levels'][level]=[int(np.count_nonzero(foreign.repeat(s,0).repeat(s,1)&mask)),int((error[mask]>.01).sum()),int((error[mask]>.10).sum())]
        print(sheet,out[sheet]['core'],list(out[sheet]['levels'].values())[:5])
out['slot_triangles']=totals
out['regions']=by_part
assert sum(totals.values())==300426 and len(slots)==63
np.savez_compressed(output/'Slots.npz',**slots)
(output/'atlas.json').write_text(json.dumps(out,indent=1)+'\n')
print(totals)
