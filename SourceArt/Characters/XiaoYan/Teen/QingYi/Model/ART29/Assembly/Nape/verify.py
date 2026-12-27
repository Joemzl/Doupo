"""Independent pixel and UV ownership verification of TA-10 Nape trial.
Run with the unmodified head.npy, new output directory, optional TA Nape folder.
"""
from pathlib import Path
import json,sys,numpy as np,cv2,hashlib
from scipy.ndimage import distance_transform_edt,find_objects
root=Path(__file__).resolve().parent.parent
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def verify(f,h):
    assert digest(f)==h,f
    return f
color=verify(root/'Bake05/Maps/Portrait_BaseColor.png','885633ae543fe442abc73bd7397d0eebcb430f2d65755b1a1f7f9d3981a0cfb1')
zone=dict(np.load(verify(root/'UV05/Layout.npz','81b745dbe4b70b8336f8521be836e409131223e65c40496de0e5efd9e7e04009')))
slots=dict(np.load(verify(root/'UV05/Slots.npz','439dc6394c21bef8f4784e40cd9f041ba6759fda3ff01e1a90db6c24a388f542')))
basis,out=map(Path,sys.argv[1:3])
xyz=np.load(verify(basis,'296b46ab27fd0dbdd34bfb3a420b12e2db0a814aca4b67da1b12dcc73065b557'))
out.mkdir(exist_ok=False)
name='QY_Head_H35'
base=cv2.imread(str(color),cv2.IMREAD_UNCHANGED)[::-1,:,::-1]
assert base.shape==(2048,2048,3)
def byte(c):return np.clip(np.rint(c*255),0,255).astype('uint8')
def ramp(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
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
    return i[mask],x[mask],y[mask],(w/w.sum(1,keepdims=True))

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

def shader(mm,c):
    # TA-10 Nape/nape_color.py. Blender rest millimetres to -Rest.x, abs(Rest.y), Rest.z in cm.
    x,y,z=mm.T*.1
    zone=ramp(1.8,2.58,y)*(1-ramp(3.36,4.1,y))*(1-ramp(2,2.65,abs(x)))
    zone*=ramp(144.9,146,z)*(1-ramp(149.25,150.15,z))
    skin=ramp(.016,.075,c[:,0]-c[:,1])*ramp(.055,.16,c[:,0])
    target=np.array([.944,.613,.393])*(1-.105*ramp(147.65,149.35,z))[:,None]
    return c+(target-c)*(.946*skin*zone)[:,None]
# Recover the same guard texel provenance used by hero_maps.py.
def trace():
    charts=np.zeros(base.shape[:2],'i')
    active=np.zeros_like(charts,bool)
    face=np.full_like(charts,-1)
    updated=base.copy()
    parts=json.loads((root/'UV05/density.json').read_bytes())['parts']
    for n,meta in parts.items():
        if meta['sheet']!='Portrait':continue
        lp=zone[n+'_loops']
        uv=zone[n][lp].astype(float)
        for start in range(0,len(lp),700):
            i,x,y,w=grid(uv[start:start+700])
            i+=start
            assert not charts[y,x].any()
            charts[y,x]=zone[n+'_chart'][i]
            ids=zone[n+'_faces'][i]
            eligible=slots[n][ids]==0
            active[y,x]=eligible
            if n!=name:continue
            x,y=x[eligible],y[eligible]
            face[y,x]=ids[eligible]
            p=np.einsum('ij,ijk->ik',w[eligible],xyz[lp[i[eligible]]])
            c=linear(base[y,x].astype(float)/255)
            updated[y,x]=byte(encode(shader(p,c)))
    assert active.sum()==1787697
    source=np.arange(charts.size,dtype='i').reshape(charts.shape)
    maps={'source':source}
    owner=pad(charts,zone['Portrait_tiles'],maps)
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

    change=np.any(updated!=base,axis=2)
    assert not np.any(change&(face<0))
    promoted=change.ravel()[source]
    assert np.array_equal(base[promoted],base.reshape(-1,3)[source[promoted]])
    modified=base.copy()
    modified[promoted]=updated.reshape(-1,3)[source[promoted]]
    assert not ((promoted&active)&~change).any()
    ref=root/'Nape/T_QY_05_Portrait_BaseColor.png'
    assert digest(ref)=='1ff8d5be3efb0a0bc3dd2da7d38eab4b2f4040cc5c768e75daf204c988298f10'
    other=cv2.imread(str(ref),cv2.IMREAD_UNCHANGED)[::-1,:,::-1]
    assert other.shape==base.shape
    diff=np.any(other!=base,axis=2)
    print('MATCH',int(diff.sum()),int((diff&active).sum()),int((diff&(face<0)&active).sum()),int((diff&(base[:,:,2]>=base[:,:,0])&active).sum()),int((diff^promoted).sum()),int(abs(modified.astype(int)-other).max()))
    assert not np.any(diff&active&(face<0))
    assert np.array_equal(diff,(diff&active).ravel()[source])
    assert np.array_equal(base,base.reshape(-1,3)[source])
    assert np.array_equal(other,other.reshape(-1,3)[source])
    print('RGB difference count',np.sum(modified!=other))
    assert np.array_equal(modified,other)
    assert np.array_equal(promoted,diff)
    marks=diff&active&(base[:,:,2]>=base[:,:,0])
    cool=[dict(face=int(face[y,x]),xy=[int(x),int(2047-y)],before=base[y,x].tolist(),after=other[y,x].tolist()) for y,x in zip(*np.where(marks))]
    print('COOL',cool)
    ids,counts=np.unique(face[change],return_counts=True)
    assert 38287 in ids and 43566 not in ids
    path=ref
    assert np.array_equal(np.any(modified!=base,axis=2),promoted)
    proof=dict(before=digest(color),candidate=digest(path),core=int(change.sum()),changed=int(promoted.sum()),
               guard=int((promoted&~active).sum()),zero_based_faces=len(ids),counts=dict(zip(map(str,ids),map(int,counts))))
    report=json.loads(ref.with_suffix('.json').read_bytes())
    assert report['faces']==ids.tolist()
    assert report['charts']==np.unique(charts[change]).tolist()
    assert (proof['changed'],proof['core'],proof['guard'])==(7845,4754,3091)
    proof.update(edge=cool,changed_off_head_core=int((diff&active&(face<0)).sum()),
                 changed_owner_mismatch=int((diff^(diff&active).ravel()[source]).sum()),
                 max_rgb_error=int(abs(modified.astype(int)-other).max()))
    print('TRANSFER',proof['candidate'],proof['core'],proof['changed'],len(ids))
    (out/'delta.json').write_text(json.dumps(proof,indent=1)+'\n')
    return modified
def sample(image,uv):
    h=len(image)
    p=uv*(h/2048)-.5
    u=np.floor(p).astype(int)
    f=p-u
    rgb=np.zeros((len(u),3))
    for dx in (0,1):
        for dy in (0,1):
            weight=np.abs((1-dx-f[:,0])*(1-dy-f[:,1]))
            rgb+=image[(u[:,1]+dy)%h,(u[:,0]+dx)%h]*weight[:,None]
    return rgb
def compare(modified,ta):
    verify(ta/'nape_color.py','29612c913099578eeff0461378075170606e142d5e92726de7a06e3fcea25144')
    verify(ta/'points.json','cb7e3c2ba629390fdf411b2061ef61b2c1f1680a536f0a61f634cd62f8a2a456')
    verify(ta/'Trial/capture.json','67b185dfcb290a306da8c50b8f93b59caa008c6ef87485129e37ea5c0729e466')
    verify(ta.parent/'BWear/Bake05/T_QY_05_Portrait_BaseColor.png',digest(color))
    studio=ta.parents[2]/'SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/StudioCL05'
    read=lambda p:json.loads(p.read_bytes())
    orig=read(studio/'index.json')
    trial=read(ta/'Trial/capture.json')
    report={'shots':{},'sample':{},'trial_shader':digest(ta/'nape_color.py')}
    assert all(orig[k]==trial[k] for k in ('mesh','manifest','materials','clip','time_s','packages','lights'))
    points=read(ta/'points.json')
    masks={}
    for slot in (0,2):
        rows=[]
        for key,hits in points.items():
            x,y=map(int,key.split(','))
            if 470<=x<=556 and 648<=y<=694 and hits and hits[0][1]==name and hits[0][3]==slot:
                rows.append([x,y,*hits[0][5],*hits[0][6]])
        masks[slot]=np.array(rows)
    assert [len(masks[k]) for k in (0,2)]==[637,419]
    for row in trial['shots']:
        n=row['file']
        ref=next(k for k in orig['shots'] if k['file']==n)
        assert all(row[k]==ref[k] for k in ('position','aim','fov','grip','blink'))
        a,b=[cv2.imread(str(verify(p,h)))[:,:,::-1].astype(int) for p,h in [
          (studio/n,ref['sha256']),(ta/'Trial'/n,row['hash'])]]
        diff=abs(a-b).max(2)
        report['shots'][n]=int((diff>0).sum())
        if n=='Head_Rear.png':
            for slot,rows in masks.items():
                x,y=rows[:,:2].astype(int).T
                report['sample'][slot]=[np.median(im[y,x],axis=0).tolist() for im in (a,b)]
            report['p95']=[float(np.percentile(abs(np.diff(im[658:693,474:554]@[.2126,.7152,.0722],axis=1)),95)) for im in (a,b)]
    print('TRIAL',report)
    rows=masks[0]
    uv=rows[:,5:7]
    old,new=[linear(t.astype('f')/255) for t in (base,modified)]
    for m in range(5):
        if m:
            size=2048>>m
            old,new=[linear(byte(encode(cv2.resize(t,(size,size),interpolation=cv2.INTER_AREA))).astype('f')/255) for t in (old,new)]
        c=sample(old,uv)
        trial=shader(rows[:,2:5],c)
        actual=sample(new,uv)
        error=abs(encode(actual)-encode(trial)).max(1)*255
        report['sample']['m'+str(m)]=dict(srgb_median=[byte(np.median(encode(t),axis=0)).tolist() for t in (c,trial,actual)],
            max_rgb_delta_p50_p95_max=np.percentile(error,[50,95,100]).round(3).tolist(),over8=int((error>8).sum()))
        print(m,report['sample']['m'+str(m)])
    (out/'trial.json').write_text(json.dumps(report,indent=1)+'\n')
modified=trace()
if len(sys.argv)==4:compare(modified,Path(sys.argv[3]).resolve())
