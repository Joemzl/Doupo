"""Build private, unmodified B03f sources under the ART-29 scratch tree."""
import subprocess,shutil,sys
from pathlib import Path
home=Path.cwd()
assert home.name=='ART-29'
w=(home/'Saved/ART29/F4').resolve()
w.mkdir(parents=True,exist_ok=True)
qy=Path('SourceArt/Characters/XiaoYan/Teen/QingYi')
ta=home.parent/'TA-10'
def copy(n):
    target=w/n
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(home.parent/n,target)
dest=w/'TA-10'
def git(*args):return subprocess.check_output(['git','-C',str(ta),*args])
for n in git('ls-tree','-r','--name-only','6d74071','Tools/TechArt/TA10').decode().splitlines():
    if not n.endswith('.py'):continue
    p=dest/n
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(git('show','6d74071:'+n))
for name in ('Ground_JumpB.blend','QY_TA10_ANIM03.blend','take.json','shorttakes.json','Back_C2.blend','ShortStudy.blend','Arc/ReviewC3.blend'):
    copy(Path('ANIM-03')/qy/'Animation/ANIM03'/name)
for name in ('hem_preview_color.py','hem_b03.py','hem_right.py','Assembly/Hem03/index.json','Assembly/Hem03/Hem03.blend','Assembly/Hem05/Front05.npz','Assembly/PreflightB/falloff.csv','Assembly/HemStudy02/map.json'):
    copy(Path('ART-29')/qy/'Model/ART29'/name)
copy(Path('TA-10')/qy/'Rig/TA10/QY_01_FitB_Study.blend')
for name in ('rig.py','QY_01_FitA_TA10_v01.blend','QY_01_FitA_Hand02.blend'):copy(Path('TA-10')/qy/'Rig/TA10'/name)
for name in ('BWear/Pass/c3poses.json','BWear/Hem12/c3poses.json','BWear/Circle/c3poses.json','TrialB/compressed.json','BWear/Arm18/c3poses.json'):
    copy(Path('TA-10/Saved/TA10')/name)
print('staged',w)
shutil.copyfile(home.parent/'CL-12/Saved/CL12/Wear05/Step30.log',w/'Step30.log')
