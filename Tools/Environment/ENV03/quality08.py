"""Read-only UE08 checks. Pass the isolated Stage directory name after audit, LOD0 readback and shots."""
import json,hashlib,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
root=Path(__file__).resolve().parents[3]
assert sys.argv[1] in ('Pass8B','Pass8C','Pass8D')
stage=root/'Saved/ENV03'/sys.argv[1]
old=root/'Handoff/ENV03/UE07/Shots'
new=stage/'Shots'
path=Path('Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted((stage/path).glob('*.u*'))
assert len(files)==35
changed=[]
for f in files:
    oid=subprocess.check_output(['git','show','ddbd535:'+(path/f.name).as_posix()],cwd=root)
    if ('oid sha256:'+sha(f)).encode() not in oid:
        changed.append(f.stem)
        print(f.name,sha(f))
    if '--published' in sys.argv:
        assert sha(f)==sha(root/path/f.name)
assert set(changed)=={'M_Ancient','M_Crown','M_TrainingTarget','M_Verge','T_Loam'}
print('35 packages, 30 byte-identical to ddbd535')
audit=json.loads((stage/'audit.json').read_text())
assert audit['meshes']['SM_TrainingTarget']['material']=='M_TrainingTarget'
assert audit['target_y_sample_cm']==[-200,130,-200]
assert b'/T_Cedar' in (stage/path/'M_TrainingTarget.uasset').read_bytes()
print('UE default slot M_TrainingTarget, package imports T_Cedar, temporary target Y -200/130/-200')
read=json.loads((stage/'C3_target.json').read_bytes())
model=root/'Handoff/ENV03/C3/SM_TrainingTarget.json'
assert sha(model)==json.loads((model.parent/'readback.json').read_bytes())['file_sha256']
stored=json.loads(model.read_bytes())
assert read['asset_sha256']==stored['asset_sha256']==sha(stage/path/'SM_TrainingTarget.uasset')
def restore(record):
    return np.asarray(record['vertices_cm'])[np.asarray(record['triangles'])]
p=restore(read)
q=restore(stored)
assert np.array_equal(q,np.concatenate([restore(part) for part in stored['parts'].values()]))
dist,order=cKDTree(p.mean(1)).query(q.mean(1))
assert len(set(order.tolist()))==5364==len(p)==len(q)
assert np.array_equal(p[order],q)
print('C3 SHA-256',sha(model))
print('UE LOD0 5364/5364 face positions match including all',len(stored['parts']),'parts. Maximum delta 0 cm')
src=root/'SourceArt/Environments/XiaoFamily/HillCourt/Moonlit'
a,b=[np.asarray(Image.open(src/v/'T_Loam.png').convert('RGB')) for v in ['UE07','UE08']]
diff=(a!=b).any(2)
r=np.hypot(*(np.mgrid[:2048,:2048]-1024))*12/2048
assert not diff[(r>=5.46)|(r<=3.81)].any()
print('Changed soil texels %',round(float(diff.mean()*100),4),'radius range m',round(float(r[diff].min()),2),round(float(r[diff].max()),2))
if '--before-shots' in sys.argv:sys.exit(0)
poses=lambda f:{r['name']:r for r in json.loads((f/'eyes.json').read_text())}
a,b=poses(old),poses(new)
assert len(b)==16 and all(a[k]==r for k,r in b.items())
print('all 16 matching')
for k in b:
    images=[np.asarray(Image.open(f/(k+'.png')).convert('RGB')) for f in (old,new)]
    assert all(im.shape==(1080,1920,3) and im.std()>12 for im in images)
    print(k,sha(new/(k+'.png')))
    if k not in ('A','ProposedA','ProposedB170','ProposedB220','Cord','Face'):continue
    # Absolute projective sizes, left half of the hemp. Exclude the knot.
    pose=b[k]
    def project(pt):
        pitch,yaw=np.radians([pose['pitch'],pose['yaw']])
        x,y,z=np.array(pt)-pose['eye']
        f=960/np.tan(np.radians(pose.get('hfov',68)*.5))
        h=x*np.cos(yaw)+y*np.sin(yaw)
        d=h*np.cos(pitch)+z*np.sin(pitch)
        return np.rint([960+f*(y*np.cos(yaw)-x*np.sin(yaw))/d,540-f*(z*np.cos(pitch)-h*np.sin(pitch))/d]).astype(int)
    x1,y1=project([-12,pose['target_y']+21,117])
    x2,y2=project([0,pose['target_y']+24,91])
    print('rope region x/y',x1,y1,x2,y2)
    for im in images:
        roi=im[y1:y2,x1:x2]@[.2126,.7152,.0722]
        print('Y p10/50/90, row detail rms',np.percentile(roi,[10,50,90]).round(2).tolist(),round(float(np.sqrt(np.mean(np.diff(roi,axis=1)**2))),2))
