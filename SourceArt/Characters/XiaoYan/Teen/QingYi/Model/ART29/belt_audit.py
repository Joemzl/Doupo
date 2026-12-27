"""Verify exported maps and native-frame comparisons. Run on a fresh evidence directory."""
from pathlib import Path
import sys,json,hashlib
import cv2,numpy as np
maps,proof,out=map(Path,sys.argv[-3:])
out.mkdir(exist_ok=False)
def load(p):
    img=cv2.imread(str(p),cv2.IMREAD_UNCHANGED)
    assert img is not None,p
    return img
record={}
for sheet in ['Portrait','Arms']:
    def get(k):return load(maps/(sheet+'_'+k+'.png'))
    base=get('BaseColor')
    ao=get('AO')
    orm=get('ORM')
    assert base.shape==orm.shape==(2048,2048,3)
    assert np.array_equal(ao,orm[:,:,2]) and orm[:,:,1].min()>=155 and orm[:,:,1].max()<=220 and not orm[:,:,0].any()
    mask=get('Coverage')>0
    lengths=np.linalg.norm(get('Normal')[mask].astype(float)/127.5-1,axis=1)
    assert abs(lengths-1).max()<.008
    stress=get('Stress')[:,:,2].astype('f')/255
    report={}
    for level in (1,2,3,4):
        k=2048>>level
        v=cv2.resize(stress,(k,k),interpolation=cv2.INTER_AREA)
        if level>=2:
            saved=get('Stress_m'+str(level))[:,:,2]
            assert np.max(np.abs(saved/255.-v))<.002
            v=saved.astype('f')/255.
        d=np.abs(cv2.resize(v,(2048,2048),interpolation=cv2.INTER_LINEAR)-stress)[mask]
        report[level]=dict(size=k,over_1pct=int(np.count_nonzero(d>.01)),over_10pct=int(np.count_nonzero(d>.1)),max=float(d.max()))
    record[sheet]=dict(unit_error=float(abs(lengths-1).max()),ao_range=[int(ao[mask].min()),int(ao[mask].max())],bilinear_stress=report)
rois={'Chin':('Up',350,475,420,515),'Side':('UpR',305,430,475,515),
      'CordL':('Front',420,595,440,655),'CordR':('Front',310,565,346,655),
      'Pendant':('Front',345,650,422,748),'Underarm':('Arm',470,350,583,496),
      'Cuff':('Arm',310,568,511,746),'Waist':('Arm',590,560,768,694),'ChinDown':('Down2',390,455,519,553),'RearTie':('Rear',46,203,262,715),'WaistFront':('Belt',188,161,606,241)}
crops=[]
for name,(pose,x,y,a,b) in rois.items():
    modes=['Source','Bake']
    if pose in ('Arm','Front','Belt','Rear','Down2'):modes+=['Mip2','Mip3','Mip4']
    row=[]
    def box(label):
        return load(proof/(pose+'_'+label+'.png'))[y:b,x:a]
    for mode in modes:
        c=box(mode)
        delta=np.abs(c.astype('f')-box('Source' if mode=='Bake' else 'Bake').astype('f'))
        record.setdefault(name,{})[mode]=dict(mean=round(float(delta.mean()),3),p99=float(np.percentile(delta,99)))
        s=min(180/(a-x),122/(b-y))
        img=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST)
        cell=np.full((147,190,3),32,'uint8')
        h,w=img.shape[:2]
        cell[4:h+4,(190-w)//2:(190-w)//2+w]=img
        cv2.putText(cell,name+' / '+mode,(6,140),0,.42,(240,240,240),1,16)
        row.append(cell)
    row+= [np.full_like(row[0],32)]*(5-len(row))
    crops.append(np.hstack(row))
assert cv2.imwrite(str(out/'Details.png'),np.vstack(crops))
(out/'ranges.json').write_text(json.dumps(record,indent=2)+'\n')


"""Track original 8x8 source samples in both layouts, y down from top left."""
from pathlib import Path
import sys,numpy as np,json,cv2
src=Path(__file__).resolve().parent/'Assembly'
if not src.is_dir():src=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29/Assembly')
dest=maps.parent
a=np.load(src/'Zone02/Zone02.npz')
b=np.load(dest/'Zone03.npz')
data={}
for sheet in ['Portrait','Arms']:
    def load(p,k):
        x=cv2.imread(str(p/'Maps'/(sheet+'_'+k+'.png')),cv2.IMREAD_UNCHANGED)
        return x[::-1]
    core=load(src/'Bake02','Coverage')>0
    nxt=load(dest,'Coverage')>0
    tile=b[sheet+'_tiles']
    shift=b[sheet+'_offset']
    labels=np.zeros_like(core,'i')
    for i,(x,y,x1,y1) in enumerate(a[sheet+'_bounds']):
        labels[y:y1,x:x1][core[y:y1,x:x1]]=i+1
    yy,xx=np.where(core)
    dx,dy=shift[labels[yy,xx]-1].T
    ny,nx=yy+dy,xx+dx
    assert nxt[ny,nx].all() and np.count_nonzero(nxt)==len(yy)+(np.count_nonzero(nxt & (tile.repeat(8,0).repeat(8,1)>len(a[sheet+'_bounds']))) if sheet=='Arms' else 0)
    assert np.array_equal(labels[yy,xx],tile[ny//8,nx//8])

    check={}
    for x,y in [(496,264),(944,504),(792,544)]:
        y0=2048-y-8
        keep=(xx>=x)&(xx<x+8)&(yy>=y0)&(yy<y0+8)
        moved=np.unique(np.stack([nx[keep]//8,255-ny[keep]//8],1),axis=0)*8
        check[f'{x},{y}']=dict(old_colors=len(np.unique(load(src/'Bake02','Chart')[y0:y0+8,x:x+8].reshape(-1,3),axis=0)),new_colors=[len(np.unique(load(dest,'Chart')[2040-ty:2048-ty,tx:tx+8].reshape(-1,3),axis=0)) for tx,ty in moved],core=int(keep.sum()),charts=np.unique(labels[yy[keep],xx[keep]]).tolist(),destinations=moved.tolist())
    data[sheet]=check
    print(sheet,check)
(out/'blocks.json').write_text(json.dumps(data,indent=1)+'\n')
