"""Reuse approved packages before the final audit and shots. Only the isolated Stage receives writes."""
import hashlib,json,subprocess,shutil,sys
from pathlib import Path
from a01 import ROOT,OUT
stage=sys.argv[1]
assert stage in ('Pass7','Pass7B','Pass7C','Pass7D')
path=Path('Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit')
dest=ROOT/'Saved/ENV03'/stage/path
assert (dest/'L_Moonlit.umap').is_file()
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
pinned={}
for filename in sorted((ROOT/path).glob('*.u*')):
    if filename.stem in ('T_Bark','T_Cedar','T_Loam','T_Sky','M_Stars','M_Crags','SM_Ancient','SM_Crown','SM_Verge'):continue
    if filename.stem.startswith(('SM_','T_')):
        item=OUT/(filename.stem+('.glb' if filename.stem.startswith('SM_') else '.png'))
        source=subprocess.check_output(['git','show','c2b5ce0:'+(OUT.parent/'UE06'/item.name).relative_to(ROOT).as_posix()],cwd=ROOT)
        assert ('oid sha256:'+sha(item)).encode() in source or item.read_bytes()==source,item.name
    reference='5752e87' if filename.stem in ('SM_TrainingTarget','M_TrainingTarget','SM_Crags') else 'c2b5ce0'
    pointer=subprocess.check_output(['git','show',reference+':'+filename.relative_to(ROOT).as_posix()],cwd=ROOT)
    digest=sha(filename)
    assert ('oid sha256:'+digest).encode() in pointer,filename.name
    pinned[filename.name]=digest
    shutil.copyfile(filename,dest/filename.name)
    assert sha(dest/filename.name)==digest
for name in ['SM_TrainingTarget','M_TrainingTarget','SM_Crags','SM_Crescent']:
    assert name+'.uasset' in pinned,name
print(json.dumps(pinned,indent=2))
