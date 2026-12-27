"""Compare serialized scene screenshots. Run after both RHI passes with unmodified frames."""
import json,hashlib
from pathlib import Path
from PIL import Image
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
def comparison(old,new):
    poses=lambda d:{x['name']:x for x in json.loads((d/'eyes.json').read_text())}
    a,b=poses(old),poses(new)
    assert len(a)==48 and len(b)==106 and all(b[k]==v for k,v in a.items())
    records={}
    for name in b:
        file=new/(name+'.png')
        rgb=np.asarray(Image.open(file).convert('RGB'))
        assert rgb.shape==(1080,1920,3) and rgb.std()>12
        entry={'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
        if name in ['A','B220','B170','A_lock','B220_lock','B170_lock']:
            prev=np.asarray(Image.open(old/file.name).convert('RGB'))
            for label,r in [('ridge_strip',[163,218,810,1110]),('soil',[870,970,580,1360]),('zenith_strip',[8,50,860,1130])]:
                def avg(data):
                    m=data[r[0]:r[1],r[2]:r[3],:]
                    luma=(m@[.2126,.7152,.0722])
                    t=m.astype(float)/255.
                    y=np.where(t<=.04045,t/12.92,((t+.055)/1.055)**2.4)@[.2126,.7152,.0722]
                    return [round(float(luma.mean()),2),round(float(luma.std()),2),round(float(y.mean()),6)]
                a0,a1=avg(prev),avg(rgb)
                entry[label]=dict(old=a0,new=a1,display_stops=round(float(np.log2(a1[2]/a0[2])),3))
        records[name]=entry
    # Seam08 repeats Orbit180 as an independent stability sample.
    assert len(set(v['sha256'] for v in records.values()))>=len(b)-1
    return records
if __name__=='__main__':
    base=ROOT/'Handoff/ENV03'
    result=comparison(base/'UE05/Shots',base/'UE06/Pass6D/Shots')
    (base/'UE06/Pass6D/pixels.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('verified',len(result),'frames',result['A'])
