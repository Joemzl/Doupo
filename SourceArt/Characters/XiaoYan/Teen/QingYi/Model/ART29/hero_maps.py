"""Bake05. Map by triangle and corner, without nearest-surface projection."""
from pathlib import Path
import numpy as np,sys,json,cv2,hashlib,csv,shutil
from scipy.ndimage import distance_transform_edt,find_objects
root=Path(__file__).resolve().parent
src=root/'Assembly/UV05'
zone=dict(np.load(src/'Layout.npz'))
slots=dict(np.load(src/'Slots.npz'))
table={m['object']:m for m in csv.DictReader((src/'parts.csv').open())}
stage,folder=map(Path,sys.argv[-2:])
folder.mkdir(exist_ok=False)
out=folder/'Maps'
out.mkdir()
for f in ('FitColor.npz','sources.json'):shutil.copyfile(stage/f,folder/f)
pixels=np.load(stage/'pixels.npy',mmap_mode='r')
def byte(c):return np.clip(np.rint(c*255),0,255).astype('uint8')
def ramp(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-10)
def linear(a):return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
def encode(a):return np.where(a<=.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055)
def det(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
def grid(uv):
    lo=np.floor(uv.min(1)).astype('i')
    extent=np.ceil(uv.max(1)).astype('i')-lo
    count=np.prod(extent,1)
    i=np.repeat(np.arange(len(uv)),count)
    k=np.arange(len(i))-np.repeat(np.cumsum(count)-count,count)
    x,y=(lo[i]+np.stack([k%extent[i,0],k//extent[i,0]],1)).T
    pt=np.stack([x,y],1)+.5
    a,b,c=uv[i].transpose(1,0,2)
    w=np.stack([det(c-b,pt-b),det(a-c,pt-c),det(b-a,pt-a)],1)
    mask=(w>0).all(1)
    w=w[mask]
    assert len(np.unique(i[mask]))==len(uv)
    return i[mask],x[mask],y[mask],(w/w.sum(1,keepdims=True)).astype('f')
def save(name,a):
    img=np.clip(np.rint(255*a[::-1]),0,255).astype('uint8')
    if img.ndim==3:img=img[:,:,::-1]
    fn=out/(name+'.png')
    assert cv2.imwrite(str(fn),img)
    assert np.array_equal(cv2.imread(str(fn),cv2.IMREAD_UNCHANGED),img)

def pad(core,tiles,maps):
    grid=tiles.repeat(4,0).repeat(4,1)
    mask=core!=0
    assert np.array_equal(grid[mask],core[mask]),np.count_nonzero(grid[mask]!=core[mask])
    for i,sl in enumerate(find_objects(grid),1):
        sel=grid[sl]==i
        assert (core[sl]==i).any()
        idx=distance_transform_edt(core[sl]!=i,return_distances=False,return_indices=True)
        for data in maps.values():
            arr=data[sl]
            arr[sel]=arr[tuple(idx)][sel]
    free=grid==0
    idx=distance_transform_edt(free,return_distances=False,return_indices=True)
    for data in maps.values():data[free]=data[tuple(idx)][free]
    return grid[tuple(idx)]
check={'QY_Tunic':[12409,12408,12410,12477,12478],'QY_Neck':[2301,2304,2170,2139,2413]}
report={}
def draw(name):
    maps={k:np.zeros((2048,2048,3),'f') for k in ['BaseColor','Normal','ORM']}
    charts=np.zeros((2048,2048),'i')
    high=np.zeros_like(charts)
    active=np.zeros_like(charts,dtype=bool)
    labels={}
    error=[]
    for piece,(n,meta) in enumerate(table.items(),1):
        if meta['sheet']!=name:continue
        uv=zone[n][zone[n+'_loops']].astype(float)
        a=dict(np.load(stage/(n+'.npz')))
        faces=zone[n+'_faces']
        stats=labels[n]=dict(neck={},wrist=[],hair=0,tri=len(faces))
        for start in range(0,len(uv),800):
            i,x,y,w=grid(uv[start:start+800])
            i+=start
            def interp(k):return np.einsum('ij,ijk->ik',w,a[k][i])
            rgb=interp('rgba')
            slot=a['labels'][i]
            tex=slot<2
            if tex.any():
                u=interp('source')[tex]-.5
                j=np.floor(u).astype('i')
                f=u-j
                col=np.zeros((len(u),3),'f')
                for dx in (0,1):
                    for dy in (0,1):
                        coeff=np.abs((1-dx-f[:,0])*(1-dy-f[:,1]))
                        c=pixels[slot[tex],(j[:,1]+dy)%2048,(j[:,0]+dx)%2048]
                        col+=coeff[:,None]*linear(c)
                rgb[tex]=col

            pos=interp('xyz')
            if n.startswith('QY_Forearm_'):
                weight=ramp(954,930,pos[:,2:3])
                rgb=rgb*(1-weight)+np.array([.962,.61,.405])*weight
            hsv=cv2.cvtColor(encode(rgb).astype('f')[:,None],cv2.COLOR_RGB2HSV)[:,0]
            h,s,v=hsv.T
            rough=np.full(len(i),.78)
            hair=(h>=184)&(h<252)&(s>.18)&(slot==0)
            if name=='Portrait':
                stats['hair']+=int(hair.sum())
                h[hair]=205+.22*(h[hair]-210)
                s[hair]*=.8
                rough[:]=.68
                rough[hair]=.61+.05*(1-v[hair])
            elif n in ('QY_Belt','QY_Tail_L'):rough[:]=.69
            else:
                dye=(h>160)&(h<224)&(s>.24)&tex
                h[dye]=np.clip(191+.22*(h[dye]-193),188,195)
                rough[dye]=.8+.06*(1-v[dye])
                rough[(h>1)&(h<43)&(s>.19)&(v>.28)]=.68
            base=cv2.cvtColor(hsv[:,None],cv2.COLOR_HSV2RGB)[:,0]
            if n.startswith(('QY_Forearm_','QY_Palm_')):
                near=pos[:,2]<=930 if 'Forearm' in n else pos[:,2]>=895
                if near.any():stats['wrist'].append(byte(linear(base[near])).mean(0).round(2).tolist())
            nr=unit(interp('nr'))
            n0=unit(interp('n'))
            # Restrained geometric relief only on hair. Keep Jaw03, eye and cheek normals.
            f=a['normal'][i]
            relief=hair&((f*nr).sum(1)>.78)&(pos[:,2]>1485)
            n0[relief]=unit(nr[relief]*.94+f[relief]*.06)
            t=interp('t')
            t=unit(t-(t*nr).sum(1)[:,None]*nr)
            b=np.cross(nr,t)
            b*=np.sign((b*interp('b')).sum(1))[:,None]
            frame=np.stack([t,b,nr],1)
            tn=unit(np.einsum('ijk,ik->ij',frame,n0))
            assert tn[:,2].min()>.7,(n,tn[:,2].min())
            quant=np.rint(tn*127.5+127.5)/127.5-1
            decoded=unit(np.einsum('ijk,ij->ik',frame,quant))
            error.append(np.degrees(np.arccos(np.clip((decoded*n0).sum(1),-1,1))))
            ao=(a['ao'][i]*w).sum(1)

            scale=.32 if name=='Portrait' else (.38 if n in ('QY_Tail_L','QY_Belt') else .61)
            ao=1-scale*(1-ao)
            maps['BaseColor'][y,x]=linear(base)
            maps['Normal'][y,x]=tn
            maps['ORM'][y,x]=np.stack([ao,rough,ao*0],1)
            assert not charts[y,x].any()
            charts[y,x]=zone[n+'_chart'][i]
            high[y,x]=piece
            active[y,x]=slots[n][faces[i]]!=2
            for k in check.get(n,[]):
                hit=faces[i]==k
                if not hit.any():continue
                q=i[hit][0]
                idx=np.flatnonzero(np.isin(a['vi'],a['vi'][q]).sum(1)==2)
                different=zone[n+'_chart'][idx]!=zone[n+'_chart'][q]
                pairs=[]
                for z in idx:
                    for p0,p1 in zip(*np.where(a['vi'][q,:,None]==a['vi'][z,None,:])):
                        pairs.append(float(a['nr'][q,p0]@a['nr'][z,p1]))
                stats['neck'][int(k)]=dict(material=int(a['labels'][q]),slot=int(slots[n][k]),
                    texels=int(hit.sum()),srgb=byte(base[hit].mean(0)).tolist(),ao=float(ao[hit].mean()),
                    normal=byte(.5*tn[hit].mean(0)+.5).tolist(),corner_dot=(a['nr'][q]@a['normal'][q]).tolist(),
                    cross_seam=faces[idx[different]].tolist(),worst_shared_normal_dot=min(pairs,default=None))
        stats['core']=int((high==piece).sum())
        assert stats['core']==int(meta['core_texels']),(n,stats['core'],meta)
        if stats['neck'] or stats['wrist']:print(n,stats,flush=True)
    normalerr=np.concatenate(error)
    assert np.isfinite(normalerr).all()
    owner=pad(charts,zone[name+'_tiles'],maps)
    # Runtime Detail never uses either texture. Use its texels as padding for the closest
    # actual sampler within the same 16x16 block, with a 2K nearest-source fallback.
    parts=np.bincount(owner[active],minlength=owner.max()+1)
    # A single chart can span two slots. Preserve the complete guard of any active chart.
    used=parts[owner]>0
    original=owner.copy()
    idx=distance_transform_edt(~used,return_distances=False,return_indices=True)
    yy,xx=np.where(~used)
    iy,ix=idx[:,yy,xx]
    def tile(x):return x.reshape(128,16,128,16).transpose(0,2,1,3).reshape(128,128,256)
    cells=tile(used)
    j=cells.argmax(2)
    r,c=yy//16,xx//16
    local=cells.any(2)[r,c]&((iy//16!=r)|(ix//16!=c))
    iy[local]=(16*r+j[r,c]//16)[local]
    ix[local]=(16*c+j[r,c]%16)[local]
    owner[yy,xx]=owner[iy,ix]
    for a in maps.values():a[yy,xx]=a[iy,ix]
    assert np.array_equal(owner[active],original[active])
    levels={}
    for mip in range(12):
        size=2048>>mip
        levels[size]={}
        for k,data in list(maps.items()):
            if mip:
                data=cv2.resize(data,(size,size),interpolation=cv2.INTER_AREA)
                if k=='Normal':data=unit(data.reshape(-1,3)).reshape(size,size,3)
            color=encode(data) if k=='BaseColor' else data*.5+.5 if k=='Normal' else data
            quant=byte(color).astype('f')/255
            maps[k]=linear(quant) if k=='BaseColor' else quant*2-1 if k=='Normal' else quant
            levels[size][k]=hashlib.sha256(byte(color)[::-1].tobytes()).hexdigest()
            if mip in (0,3,4):
                save(name+'_'+k+('_m'+str(mip) if mip else ''),quant)
        if mip==0:
            save(name+'_AO',maps['ORM'][:,:,0])
            base=maps['BaseColor']
        if mip in (3,4):
            step=1<<mip
            # Cross-chart contribution from a box filter. Measure the actual linear RGB difference
            # against the same box renormalised over the covered chart's own padded texels.
            y,x=np.where(active)
            block=(y//step)*size+x//step
            key=(np.arange(size*size).reshape(size,size).repeat(step,0).repeat(step,1)*4096+owner)
            code,ids=np.unique(key.ravel(),return_inverse=True)
            mean=np.stack([np.bincount(ids,weights=c.ravel()) for c in base.transpose(2,0,1)],1)/np.bincount(ids)[:,None]
            allc=cv2.resize(base,(size,size),interpolation=cv2.INTER_AREA)
            diff=abs(encode(mean[ids.reshape(charts.shape)[y,x]])-encode(allc.reshape(-1,3)[block])).max(1)*255
            for j,n in enumerate(table,1):
                if n not in labels:continue
                a=diff[high[y,x]==j]
                labels[n]['sampled']=len(a)
                if not len(a):continue
                labels[n][size]=dict(over8=int((a>8).sum()),max=round(float(a.max()),3),p99=round(float(np.percentile(a,99)),3))
    report[name]=dict(labels=labels,levels=levels,normal_max=float(normalerr.max()),normal_p99=float(np.percentile(normalerr,99)))
    print('done',name,report[name]['normal_max'],flush=True)
for sheet in ('Portrait','Arms'):draw(sheet)
(folder/'bake.json').write_text(json.dumps(report,indent=1)+'\n')
