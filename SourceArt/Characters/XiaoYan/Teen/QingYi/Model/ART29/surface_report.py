"""Join face hits with exported display RGB. Requires NumPy + Pillow. Never edits source images."""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image

trace,images,dest=[Path(x) for x in sys.argv[1:4]]
assert not dest.exists()
audit=json.loads((trace/'audit.json').read_text(encoding='utf8'))
assert all(row['source_color_match'] and row['source_uv_match'] for row in audit['mesh'].values())
report={}
for label,samples in np.load(trace/'rays.npz').items():
    x,y,n,face,added,reverse=samples.T
    view=label[:-1]
    def read(name):
        path=images/(name+'.png')
        with Image.open(path) as im:
            assert im.size==(480,540)
            return np.asarray(im)[y,x,:3]
    passes={key:read(view+'_'+key) for key in ('1Lit','2Color','3FlatLit','4Clay')}
    if view=='Tail':
        for k in ['1Original','2ShadowOff','3LightRear']:
            passes[k]=read('Isolate/Tail_'+k)
    if view=='Collar':
        for k in ['1Original','2Turnover','3ShadowOff']:
            passes[k]=read('Isolate/Collar_'+k)
    mask={'DodgeBack0':y==250,'DodgeFront0':y==230,'RestArm0':y==235,
          'Collar0':(x>200)&(x<295)&(y>=194)&(y<202),'Collar1':(y>284)&(y<307)&(x==235),
          'Tail0':(y>225)&(y<378)&(n==audit['parts'].index('Tail_L')),
          'DodgeBack1':reverse==1,'Waist0':x==240,'BeltFront0':x==200}[label]
    luma=passes['2Color'].astype(float)@[.21,.72,.07]
    i=np.where(mask)[0][np.argmin(luma[mask])]
    report[label]=dict(hit_count=len(n),strip_hits=int(added.sum()),reverse_hits=int(reverse.sum()),
        selected=int(mask.sum()),selected_strip=int(added[mask].sum()),selected_reverse=int(reverse[mask].sum()),
        dark_outer=int((mask&(luma<140)&(added==0)).sum()),
        dark_strip=int((mask&(luma<140)&(added==1)).sum()),
        median={k:np.median(c[mask],axis=0).tolist() for k,c in passes.items()},
        sample=dict(x=int(x[i]),y=int(y[i]),piece=audit['parts'][n[i]],face=int(face[i]),
                    turnover=bool(added[i]),back=bool(reverse[i]),rgb={k:c[i].tolist() for k,c in passes.items()}))
    if label=='Collar0':
        for k,c in passes.items():
            report[label]['median'][k]=np.median(c[mask&(luma<140)],axis=0).tolist()
audit['regions']=report
dest.write_text(json.dumps(audit,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
