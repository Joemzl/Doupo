"""Reuse approved packages before the final audit and shots. Only the isolated Stage receives writes."""
import hashlib,json,subprocess,shutil,sys
from pathlib import Path
from a01 import ROOT,OUT
stage=sys.argv[1]
assert stage in ('Pass6','Pass6B','Pass6C')
path=Path('Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit')
dest=ROOT/'Saved/ENV03'/stage/path
assert (dest/'L_Moonlit.umap').is_file()
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
pinned={}
for filename in sorted((ROOT/path).glob('*.uasset')):
    if filename.stem.endswith("_Apron"):continue
    if filename.stem.startswith(('SM_','T_')):
        item=filename.stem+('.glb' if filename.stem.startswith('SM_') else '.png')
        if sha(OUT/item)!=sha(OUT.parent/'UE05'/item):continue
    reference='5752e87' if filename.stem in ('SM_TrainingTarget','M_TrainingTarget','T_Cedar','SM_Crags') else '67a399f'
    pointer=subprocess.check_output(['git','show',reference+':'+filename.relative_to(ROOT).as_posix()],cwd=ROOT)
    digest=sha(filename)
    assert ('oid sha256:'+digest).encode() in pointer,filename.name
    pinned[filename.name]=digest
    shutil.copyfile(filename,dest/filename.name)
    assert sha(dest/filename.name)==digest
for name in ['SM_TrainingTarget','M_TrainingTarget','T_Cedar','SM_Crags','SM_Crescent']:
    assert name+'.uasset' in pinned,name
print(json.dumps(pinned,indent=2))
