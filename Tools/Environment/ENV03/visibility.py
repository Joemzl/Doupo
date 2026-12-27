"""Fixed measurement masks across two archived RHI sets, before client HUD."""
import numpy as np
from PIL import Image
from pathlib import Path
import json

root=Path(__file__).resolve().parents[3]/'Handoff/ENV03'
for version in ('UE05','UE06/Pass6D'):
    folder=root/version/'Shots'
    for frame in ('A','B220','B170','A_lock','B220_lock','B170_lock'):
        im=np.asarray(Image.open(folder/(frame+'.png')).convert('RGB'),dtype='f')
        r,g,b=im[164:490,1040:1750,:].transpose(2,0,1)
        light=(r>155)&(r-b>53)&(g>98)
        y=im@[.2126,.7152,.0722]
        print(version,frame,'window pixels',int(light.sum()),'left crown median',round(float(np.median(y[0:224,0:480])),2),
              'soil median',round(float(np.median(y[870:970,580:1360])),2))
print('Nominal pinhole projections of target at 1920x1080, not CL runtime camera.')
for pose in json.loads((root/'UE06/Pass6D/Shots/eyes.json').read_text()):
    if pose['name'] not in ('A','A_lock','Wide','Wide_lock','Short','Short_lock','ProposedA','ProposedA_lock'):continue
    pitch,yaw=np.radians([pose['pitch'],pose['yaw']])
    f=960/np.tan(np.radians(pose.get('hfov',68)/2))
    coords=[]
    for z in (0,104,160):
        x,y,h=np.array([0,-200,z])-pose['eye']
        hor=x*np.cos(yaw)+y*np.sin(yaw)
        depth=hor*np.cos(pitch)+h*np.sin(pitch)
        coords.append((round(float(960+f*(y*np.cos(yaw)-x*np.sin(yaw))/depth),2),
                       round(float(540-f*(h*np.cos(pitch)-hor*np.sin(pitch))/depth),2)))
    print(pose['name'],'base hemp top',coords)
