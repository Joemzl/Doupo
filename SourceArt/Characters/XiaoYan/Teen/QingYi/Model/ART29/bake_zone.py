"""Rasterize only approved faces. No projection between overlapping or adjacent meshes."""
from pathlib import Path
import numpy as np,sys,json,cv2,math
from scipy.ndimage import distance_transform_edt
root=Path(__file__).resolve().parent
zone=np.load(root/'Assembly/Zone02/Zone02.npz')
table=json.loads((root/'Assembly/FaceP1/Zones.json').read_bytes())
stage,out=map(Path,sys.argv[-2:])
out.mkdir(exist_ok=False)
pixels=np.load(stage/'pixels.npy',mmap_mode='r')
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
    mask=(w>=-1e-9).all(1)
    w=w[mask]
    assert len(np.unique(i[mask]))==len(uv)
    return i[mask],x[mask],y[mask],(w/w.sum(1,keepdims=True)).astype('f')
def save(name,a):
    img=np.clip(np.rint(255*a[::-1]),0,255).astype('uint8')
    if img.ndim==3:img=img[:,:,::-1]
    fn=out/(name+'.png')
    assert cv2.imwrite(str(fn),img)
    assert np.array_equal(cv2.imread(str(fn),cv2.IMREAD_UNCHANGED),img)
def draw(name):
    maps={k:np.zeros((2048,2048,3),'f') for k in ['BaseColor','Normal','ORM']}
    charts=np.zeros((2048,2048),'i')
    high=np.zeros_like(charts)
    labels={}
    error=[]
    for n,meta in table.items():
        if meta['sheet']!=name:continue
        uv=zone[n].astype(float)
        a=dict(np.load(stage/(n+'.npz')))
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
            nr=unit(interp('nr'))
            n0=unit(interp('n'))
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
            # Preserve the Wear roughness and non-metal response. Limit self-AO on the face.
            ao=1-(1-ao)*(.32 if name=='Portrait' else .61)
            maps['BaseColor'][y,x]=rgb
            maps['Normal'][y,x]=tn
            maps['ORM'][y,x]=np.stack([ao,ao*0+.78,ao*0],1)
            charts[y,x]=zone[n+'_chart'][i]
            high[y,x]=list(table).index(n)+1
        labels[n]=int(np.count_nonzero(high==list(table).index(n)+1))
    core=charts>0
    assert len(np.unique(charts[core]))==len(zone[name+'_bounds'])
    # Five pixels of dilation, clipped to each chart's own reserved rectangle.
    expanded=charts.copy()
    for code,(x,y,x1,y1) in enumerate(zone[name+'_bounds'],1):
        sl=np.s_[y-5:y1+5,x-5:x1+5]
        g=charts[sl]
        assert not np.any((g>0)&(g!=code))
        dist,idx=distance_transform_edt(g==0,return_indices=True)
        ok=dist<=5
        for m in maps.values():
            z=m[sl]
            z[ok]=z[idx[0][ok],idx[1][ok]]
        expanded[sl][ok]=code
    # Fill the remaining void with closest valid texels for minification.
    idx=distance_transform_edt(expanded==0,return_distances=False,return_indices=True)
    for k in maps:maps[k]=maps[k][tuple(idx)]
    owner=expanded[tuple(idx)]
    contrast=((owner*1103515245+12345).astype('uint32')>>16)%2
    proof=np.where(contrast[:,:,None]>0,np.array([1,0,1],'f'),np.array([0,1,0],'f'))
    save(name+'_Coverage',core.astype('f'))
    save(name+'_AO',maps['ORM'][:,:,0])
    save(name+'_Stress',proof)
    maps['Stress']=proof
    save(name+'_Chart',np.stack([owner%251/250,owner%73/72,owner%13/12],2))
    stats={}
    for level in range(6):
        if level:
            for key,a in maps.items():
                b=cv2.resize(a,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
                maps[key]=unit(b.reshape(-1,3)).reshape(b.shape) if key=='Normal' else b
        dim=2048>>level
        for k,a in maps.items():
            if k=='Stress' and level==0:continue
            if level not in (0,2,3,4):continue
            dest=name+'_'+k+('' if not level else '_m'+str(level))
            save(dest,encode(a) if k=='BaseColor' else a*.5+.5 if k=='Normal' else a)
        # Deterministic box-filter check for mixed chart IDs at the actual covered texels.
        s=1<<level
        ids=owner.reshape(dim,s,dim,s)
        mixed=ids.min((1,3))!=ids.max((1,3))
        leak=np.count_nonzero(mixed.repeat(s,0).repeat(s,1)&core)
        diff=np.abs(maps['Stress'][:,:,0].repeat(s,0).repeat(s,1)-proof[:,:,0])[core]
        stats[level]=dict(size=dim,box_foreign_pixels=int(leak),contrast_leak=int(np.count_nonzero(diff>.001)),max_contrast=float(diff.max()))
    err=np.concatenate(error)
    return dict(pixels=labels,core=int(core.sum()),mips=stats,normal_p99_deg=float(np.percentile(err,99)),normal_max_deg=float(err.max()))
report={k:draw(k) for k in ['Portrait','Arms']}
(out/'bake.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
