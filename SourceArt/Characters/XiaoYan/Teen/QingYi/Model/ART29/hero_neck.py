"""Re-sample original named right-neck faces on the final RGB quantized mip levels."""
from pathlib import Path
import cv2,sys,numpy as np,json
root=Path(__file__).resolve().parent
code=(root/'hero_maps.py').read_text()
exec(code[code.index('def det'):code.index('def save')])
folder=Path(sys.argv[-1])
layout=np.load(root/'Assembly/UV05/Layout.npz')
n='QY_Neck'
a=layout[n][layout[n+'_loops']]
result={}
for k in (2301,2304,2170,2139,2413):
    row=result[k]={}
    i,x,y,w=grid(a[layout[n+'_faces']==k].astype(float))
    row['pixels']=np.stack([x,2047-y],1).tolist()
    for m in (0,3,4):
        file='Portrait_BaseColor'+('_m'+str(m) if m else '')+'.png'
        image=cv2.imread(str(folder/'Maps'/file))[::-1,:,::-1]
        vals=image[y>>m,x>>m]
        bilinear=cv2.remap(image,((x+.5)/(1<<m)-.5).astype('f')[:,None],((y+.5)/(1<<m)-.5).astype('f')[:,None],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)[:,0]
        row[m]=dict(box=np.unique(vals,axis=0).tolist(),rgb_bilinear_min=bilinear.min(0).tolist(),rgb_bilinear_max=bilinear.max(0).tolist())
    print(k,len(i),row[4])
(folder/'neck.json').write_text(json.dumps(result,indent=1)+'\n')
