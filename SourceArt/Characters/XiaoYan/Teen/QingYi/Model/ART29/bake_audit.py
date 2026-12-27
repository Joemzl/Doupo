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
    assert np.array_equal(ao,orm[:,:,2]) and (orm[:,:,1]==199).all() and not orm[:,:,0].any()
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
      'Cuff':('Arm',310,568,511,746),'Waist':('Arm',590,560,768,694)}
crops=[]
for name,(pose,x,y,a,b) in rois.items():
    modes=['Source','Bake']
    if pose in ('Arm','Front'):modes+=['Mip2','Mip3','Mip4']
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
print(record['Portrait'],record['Arms'])
