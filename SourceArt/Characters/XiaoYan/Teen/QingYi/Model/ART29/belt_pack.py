"""Bake02 atlas trial. Whole-texel translation only. No new bake, scaling or rotation."""
from pathlib import Path
import sys,json,numpy as np,cv2
from scipy.ndimage import distance_transform_edt
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29').resolve()
sys.path.insert(0,str(root))
from zone_repack import conflicts,missing,area
src=root/'Assembly'
old=np.load(src/'Zone02/Zone02.npz')
table=json.loads((src/'FaceP1/Zones.json').read_bytes())
out=Path(sys.argv[-1])
out.mkdir(exist_ok=False)
maps=out/'Maps'
maps.mkdir()
new={}
def grid(uv):
    lo=np.floor(uv.min(1)).astype('i')
    extent=np.ceil(uv.max(1)).astype('i')-lo
    count=np.prod(extent,1)
    i=np.repeat(np.arange(len(uv)),count)
    k=np.arange(len(i))-np.repeat(np.cumsum(count)-count,count)
    x,y=(lo[i]+np.stack([k%extent[i,0],k//extent[i,0]],1)).T
    pt=np.stack([x,y],1)+.5
    a,b,c=uv[i].transpose(1,0,2)
    def det(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    w=np.stack([det(c-b,pt-b),det(a-c,pt-c),det(b-a,pt-a)],1)
    mask=(w>=-1e-9).all(1)
    w=w[mask]
    assert len(np.unique(i[mask]))==len(uv)
    return i[mask],x[mask],y[mask],w/w.sum(1,keepdims=True)
def unit(v):return v/np.maximum(1.e-12,np.linalg.norm(v,axis=1,keepdims=True))
def byte(a):return np.rint(np.clip(a,0,1)*255).astype('uint8')
def waist():
    data={k:np.zeros((2048,2048,3),'uint8') for k in ('BaseColor','Normal','ORM')}
    data['Coverage']=np.zeros((2048,2048),'uint8')
    image=np.load(stage/'cloth.npy',mmap_mode='r')
    info={}
    for n in ('QY_Belt','QY_Tail_L'):
        streams=dict(np.load(stage/(n+'.npz')))
        i,x,y,w=grid(extra[n].astype(float))
        def interp(key):return np.einsum('ij,ijk->ik',w,streams[key][i])
        pts=interp('source')-.5
        a=np.floor(pts).astype(int)
        fr=pts-a
        color=np.zeros((len(i),3))
        for j in (0,1):
            for k in (0,1):
                weight=np.abs((1-j-fr[:,0])*(1-k-fr[:,1]))
                rgb=image[(a[:,1]+k)%2048,(a[:,0]+j)%2048]
                color+=weight[:,None]*np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        color=np.where(color<.0031308,12.92*color,1.055*color**(1/2.4)-.055)
        nr=unit(interp('nr'));n0=unit(interp('n'));t=interp('t')
        t=unit(t-(t*nr).sum(1)[:,None]*nr)
        b=np.cross(nr,t);b*=np.sign((b*interp('b')).sum(1))[:,None]
        tn=unit(np.einsum('ijk,ik->ij',np.stack([t,b,nr],1),n0))
        assert tn[:,2].min()>.62
        ao=1-(1-(streams['ao'][i]*w).sum(1))*.38
        data['BaseColor'][y,x]=byte(color)
        data['Normal'][y,x]=byte(tn*.5+.5)
        data['ORM'][y,x]=byte(np.stack([ao,ao*0+.69,ao*0],1))
        data['Coverage'][y,x]=255
        info[n]=dict(texels=len(x),faces=len(extra[n]),normal_min=float(tn[:,2].min()))
    data['AO']=data['ORM'][:,:,0]
    (out/'waist.json').write_text(json.dumps(info,indent=2)+'\n')
    return data
stage=Path(sys.argv[-2])
extra=np.load(stage/'Sash.npz')
sash=waist()
old=dict(old)
count=len(old['Arms_bounds'])
old['Arms_bounds']=np.vstack([old['Arms_bounds'],extra['Sash_bounds']+[2048,0,2048,0]])
for n in ('QY_Belt','QY_Tail_L'):
    old[n]=extra[n]+np.array([2048,0],dtype='f')
    old[n+'_chart']=extra[n+'_chart']+count
    old[n+'_faces']=extra[n+'_faces']
    table[n]={'sheet':'Arms'}
def shade(sheet,k,img):
    if sheet=='Arms':
        return np.concatenate([img,sash[k]],1)
    return img
def palette(sheet,maps):
    base=maps['BaseColor']
    orm=maps['ORM']
    # Preserve authored albedo value; correct only the familiar cool hues.
    hsv=cv2.cvtColor(np.ascontiguousarray(base).astype('f')/255,cv2.COLOR_RGB2HSV)
    h,s,v=hsv.transpose(2,0,1)
    if sheet=='Portrait':
        skin=(base[:,:,0].astype(int)-base[:,:,2]>14)
        hair=(h>=184)&(h<252)&(s>.18)
        h[hair]=205+.22*(h[hair]-210)
        s[hair]*=.80
        orm[:,:,1][hair]=byte(.61+.05*(1-v[hair]))
        orm[:,:,1][skin]=byte(.68)
        # Keep the P1 low frequency jaw direction in minification.
        jaw=np.load(stage/'chin.npy')
        u=old['QY_Head_H35']
        factor=np.zeros((2048,2048),'f')
        for start in range(0,len(u),600):
            i,x,y,w=grid(u[start:start+600].astype(float))
            factor[y,x]=(jaw[i+start]*w).sum(1)
        a=factor[:,:,None]
        tn=unit((maps['Normal'].astype('f')/127.5-1).reshape(-1,3)).reshape(2048,2048,3)
        tn=tn*(1-a)+a*np.array([0,0,1],'f')
        maps['Normal']=byte(unit(tn.reshape(-1,3)).reshape(tn.shape)*.5+.5)
        orm[:,:,0]=np.rint(orm[:,:,0]+(255-orm[:,:,0])*factor*.82).astype('uint8')
    else:
        mask=(h>160)&(h<224)&(s>.24)
        h[mask]=np.clip(191+(h[mask]-193)*.22,188,195)
        orm[:,:,1][mask]=byte(.8+.06*(1-v[mask]))
        skin=(h>1)&(h<43)&(s>.19)&(v>.28)&(orm[:,:,1]!=176)
        orm[:,:,1][skin]=byte(.68)
    maps['BaseColor']=byte(cv2.cvtColor(hsv,cv2.COLOR_HSV2RGB))
    maps['AO']=orm[:,:,0]

def rawload(sheet,k):
    im=cv2.imread(str(src/'Bake02/Maps'/(sheet+'_'+k+'.png')),cv2.IMREAD_UNCHANGED)
    return im[::-1] if im.ndim==2 else im[::-1,:,::-1]
def load(sheet,k):return shade(sheet,k,rawload(sheet,k))
def save(name,a):
    a=a[::-1] if a.ndim==2 else a[::-1,:,::-1]
    assert cv2.imwrite(str(maps/(name+'.png')),a)
def tile(mask,step,pad):
    # Allocate cells around actual coverage rather than each rectangular bounding box.
    h,w=mask.shape
    r=cv2.dilate(np.pad(mask.astype('uint8'),pad),np.ones((2*pad+1,)*2,'uint8'))
    ii=cv2.integral(r)
    best=None
    for dy in range(0,step,2):
        y=np.clip(np.arange(-dy,len(r)+step,step),0,len(r))
        iy=ii[y]
        for dx in range(0,step,2):
            x=np.clip(np.arange(-dx,r.shape[1]+step,step),0,r.shape[1])
            v=iy[:,x]
            zone=(v[1:,1:]+v[:-1,:-1]-v[1:,:-1]-v[:-1,1:])>0
            cost=int(zone.sum())
            if best is None or cost<best[0]:
                best=(cost,zone,dy+pad,dx+pad)
    cost,z,dy,dx=best
    z=z[:(dy+h+pad+step-1)//step,:(dx+w+pad+step-1)//step]
    return cost*(step//8)**2,z,step,dy,dx
def place(sheet):
    core=load(sheet,'Coverage')>0
    base=load(sheet,'BaseColor')
    boxes=old[sheet+'_bounds']
    outlines=np.zeros_like(core,'uint8')
    for n,meta in table.items():
        if meta['sheet']==sheet:
            cv2.polylines(outlines,list(np.floor(old[n]).astype('i')),True,1)
    records=[]
    for i,(x,y,a,b) in enumerate(boxes):
        part=core[y:b,x:a]
        col=base[y:b,x:a][part].mean(0)
        protect=part|(outlines[y:b,x:a]>0)
        small=tile(protect,8,5)
        big=tile(protect,16,8)
        records.append([i,col,small,big,part])
    budget=int(256*256*(.86 if sheet=='Portrait' else .865))-sum(r[2][0] for r in records)
    print(sheet,'cell costs',sum(r[2][0] for r in records),sum(r[3][0] for r in records),'spare',budget,flush=True)
    assert budget>=0
    def importance(r):
        i,col,sm,big,part=r
        red,g,b=col
        priority=2.2 if red>125 else 1
        return priority*part.sum()/max(1,big[0]-sm[0])
    chosen=set()
    for r in sorted(records,key=importance,reverse=True):
        n=r[3][0]-r[2][0]
        if budget>=n:
            budget-=n
            chosen.add(r[0])
    # Aligned 16 and 8 blocks. Keep like colours near each other when the footprint allows.
    grid=np.zeros((256,256),'uint16')
    delta=np.zeros((len(records),2),'i')
    pixels=np.zeros((2048,2048),'uint16')
    def order(r):
        i=r[0]
        item=r[3] if i in chosen else r[2]
        return (int(i in chosen),item[0],max(item[1].shape))
    for i,col,small,big,mask in sorted(records,key=order,reverse=True):
        cost,z,step,dy,dx=big if i in chosen else small
        f=step//8
        cells=z.repeat(f,0).repeat(f,1)
        h,w=cells.shape
        overlap=cv2.matchTemplate((grid>0).astype('uint8'),cells.astype('uint8'),cv2.TM_CCORR)
        ys,xs=np.where(overlap[::f,::f]<.5)
        assert len(xs),(i,cost,h,w,int(np.count_nonzero(grid)))
        xs*=f;ys*=f
        red,g,b=col
        # Separate light trims, skin and dark cloth into different corners.
        px=xs if red>115 else 256-w-xs
        py=ys if red>b+12 or g<90 else 256-h-ys
        j=np.argmin(px*1.2+py)
        x=int(xs[j]);y=int(ys[j])
        occupied=grid[y:y+h,x:x+w]
        assert not occupied[cells].any()
        occupied[cells]=i+1
        x0,y0=boxes[i,:2]
        a,b=x*8+dx,y*8+dy
        delta[i]=[a-x0,b-y0]
        pixels[b:b+len(mask),a:a+mask.shape[1]][mask]=i+1
    assert np.count_nonzero(pixels)==int(core.sum())
    print(sheet,'placed',len(chosen),'large',float(np.mean(grid>0)),flush=True)
    # Claim every allocated guard cell with its own nearest colour. Preserve every original core byte.
    owner=grid.repeat(8,0).repeat(8,1)
    lookup=np.zeros((2,2048,2048),'i')
    for i,(x0,y0,x1,y1) in enumerate(boxes):
        x,y,x2,y2=np.array([x0,y0,x1,y1])+np.tile(delta[i],2)
        bounds=np.s_[max(0,y-40):min(y2+40,2048),max(0,x-40):min(x2+40,2048)]
        zone=owner[bounds]==i+1
        nearest=distance_transform_edt(pixels[bounds]!=i+1,return_distances=False,return_indices=True)
        for v in (0,1):
            lookup[v][bounds][zone]=nearest[v][zone]+bounds[v].start-delta[i,1-v]
    free=owner==0
    closest=distance_transform_edt(free,return_distances=False,return_indices=True)
    owner=owner[tuple(closest)]
    lookup=lookup[:,closest[0],closest[1]]
    assert core[tuple(lookup)].all()
    original=np.zeros_like(core,dtype=owner.dtype)
    for i,(x,y,a,b) in enumerate(boxes):
        original[y:b,x:a][core[y:b,x:a]]=i+1
    assert np.array_equal(original[tuple(lookup)],owner)
    assert (owner[pixels>0]==pixels[pixels>0]).all()
    new[sheet+'_offset']=delta
    new[sheet+'_tiles']=grid
    alluv=[]
    for n,meta in table.items():
        if meta['sheet']!=sheet:continue
        ids=old[n+'_chart']
        new[n+'_chart']=ids
        new[n+'_faces']=old[n+'_faces']
        uv=(old[n].astype(float)+delta[ids-1,None,:]).astype('f')
        alluv.append(uv.astype(float))
        new[n]=uv
    uv=np.concatenate(alluv)
    hits=conflicts(uv);miss=missing(uv);print(sheet,hits[:3],len(hits),miss[:6],len(miss),area(uv).min(),uv.min(),uv.max(),flush=True)
    assert not hits and not len(miss) and area(uv).min()>1 and uv.min()>=0 and uv.max()<=2048
    return payload(sheet,lookup,owner,pixels,len(chosen))
def payload(sheet,lookup,owner,pixels,n):
    mask=pixels>0
    stats={}
    colors={k:load(sheet,k) for k in ['BaseColor','Normal','ORM']}
    palette(sheet,colors)
    for kind,srcmap in colors.items():
        im=srcmap[tuple(lookup)]
        save(sheet+'_'+kind,im)
    save(sheet+'_Coverage',mask.astype('uint8')*255)
    save(sheet+'_Chart',np.stack([owner%251,owner%73,owner%13],2).astype('uint8'))
    stress=(((owner.astype('uint32')*1103515245+12345)>>16)%2).astype('f')
    stress=np.stack([stress,1-stress,stress],2)
    save(sheet+'_Stress',(stress*255).astype('uint8'))
    def linear(a):return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
    def encode(a):return np.where(a<=.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055)
    mip={k:colors[k][tuple(lookup)].astype('f')/255. for k in ('BaseColor','Normal','ORM')}
    mip['Normal']=mip['Normal']*2-1
    mip['Stress']=stress
    mip['BaseColor']=linear(mip['BaseColor'])
    for level in range(1,12):
        s=1<<level
        dim=2048//s
        ids=owner.reshape(dim,s,dim,s)
        mixed=ids.min((1,3))!=ids.max((1,3))
        count=int(np.count_nonzero(mixed.repeat(s,0).repeat(s,1)&mask))
        if level<=3:assert not count
        for k,arr in mip.items():
            v=cv2.resize(arr,(dim,dim),interpolation=cv2.INTER_AREA)
            if k=='Normal':v/=np.maximum(1.e-8,np.linalg.norm(v,axis=2,keepdims=True))
            mip[k]=v
            enc=encode(v) if k=='BaseColor' else v*.5+.5 if k=='Normal' else v
            if level in (2,3,4):save(sheet+'_'+k+'_m'+str(level),np.rint(255*np.clip(enc,0,1)).astype('uint8'))
        err=np.abs(cv2.resize(mip['Stress'][:,:,0],(2048,2048),interpolation=cv2.INTER_LINEAR)-stress[:,:,0])[mask]
        stats[level]=dict(size=dim,box_foreign_pixels=count,bilinear_over_1pct=int((err>.01).sum()),bilinear_max=float(err.max()))
        if level<=3:assert not err.any()
    return dict(core=int(mask.sum()),guard16=n,mips=stats)
report={s:place(s) for s in ['Portrait','Arms']}
np.savez_compressed(out/'Zone03.npz',**new)
(out/'layout.json').write_text(json.dumps(report,indent=2)+'\n')
