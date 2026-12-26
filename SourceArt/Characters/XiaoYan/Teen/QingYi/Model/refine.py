"""Non-destructive v02. Run after build.py in a separate Blender invocation."""
import bpy as B, bmesh, json, math, runpy, sys
from math import *
from pathlib import Path
from mathutils import Vector as V
D=Path(__file__).parent
B.ops.wm.open_mainfile(filepath=str(D/'XiaoYan_Teen_QingYi_v01.blend'))
scene=B.context.scene
obs=scene.objects
def tint(name,base,h):
 m=B.data.materials['QY_'+base].copy()
 m.name='QY_'+name
 col=tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
 m.diffuse_color=m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=col
 return m
light=tint('SteelBlue','Hair','2d5174')
low=tint('Navy','Hair','0d243d')
edge=tint('Edge','Jade','336471')
shade=tint('Fold','Jade','20444c')
def g(x):return exp(-x*x)
def put(o,f,m):
 if m.name not in o.data.materials:o.data.materials.append(m)
 f.material_index=o.data.materials.find(m.name)
def adjust(o,i,x,y,z):
 n=o.name;k=n.split('.')[0]
 sign=1 if x>=0 else -1
 if k=='Lock':
  j=int(n.split('.')[1]) if '.' in n else 0
  if j<18:
   z-=(8+11*cos(j*4.1))*g((z-1500)/34)
   x+=sign*max(0,1615-z)*.09
   y+=max(0,1615-z)*.085
   if j%2:
    x+=14*g((z-1570)/62)
    y+=9*g((z-1570)/58)
  if j==23:
   x-=3*g((z-1559)/24)
  if j==24:
   x+=5*g((z-1567)/43);y+=4*g((z-1565)/32)
  if j in [19,21,25,26,28]:
   x+=sign*14*g((abs(x)-132)/37);z+=9*g((abs(x)-139)/28)
  if j==22:x-=12*g((z-1571)/31)
  if j in (22,23):y+=6*g((z-1560)/30)
 if k=='Cap' and z<1541:
  z+=25*g((z-1501)/24)
 if k=='Face':
  x*=1-.036*g((z-1512)/22)
 if k=='Sleeve_l' or k=='Sleeve_r':
  z-=14*g((z-1420)/47)
  x-=sign*13*g((z-1389)/50)
 if k in ['Lapel','Collar','CollarLip']:
  if z>1400:
   z+=6*(y/75)*min(1,(z-1400)/65)
  if k=='Lapel':y-=1.7
 if k=='Cord':
  x*=.87;y-=3
 if k in ('Tunic','Peplum','Collar','CrossBinding','FrontEdge'):
  u=abs(x)
  r=z-1017-u*.48
  y+=sign_y(y)*(5*g(r/14)-4*g((r-16)/13)+4*g((z-1130-.27*x)/12)-4*g((z-1149-.27*x)/14))
 if k=='Peplum' or k=='FrontEdge' or k=='Hem':
  x*=.963
  y+=sign_y(y)*6*sin(abs(x)*.065+z*.019)*g((z-991)/68)
  z+=9*g(x/23)*g((z-846)/21)
 if k in ['SashTail','SashChevron']:
  x-=13*g((z-619)/150)
  y-=8*g((z-870)/104)
 if k=='Girdle':
  z+=3*sin(x*.023)*cos(y*.03)
  y+=sign_y(y)*1.8*cos(.13*z+x*.012)
 if k.startswith(('Calf','Trouser')):
  dx=abs(x)-(138-(z-88)*.055)
  f=1+.072*sin(.071*z+dx*.029)*g((z-533)/87)+.054*cos(.09*z-dx*.036)*g((z-318)/85)
  x+=sign*dx*(f-1)
  y+=(y+22)*(f-1)
 if k.startswith('BootLeg'):
  x-=sign*3*g((z-64)/28)
  y*=1-.08*g((z-64)/28)
 return V((x,y,z))*.001
def sign_y(y):return 1 if y>0 else -1
for o in obs:
 for v in o.data.vertices:v.co=adjust(o,v.index,*(v.co*1000))
 o.data.update()
 if o.name.startswith('Lock'):
  j=int(o.name.split('.')[1]) if '.' in o.name else 0
  # Re-space rings along the lock to taper the colour break at either end.
  vs=o.data.vertices
  pts=[v.co.copy() for v in vs]
  at=4+(j%3)
  for u,d,width in [] if j==28 else [(10,0,.035),(11,.32,.55),(0,.62,.72),(1,.06,.31),(2,-.46,.03)]:
   for r,dt in [(at,d),(at+1,d+width-1)]:
    idx=r*12+u
    vs[idx].co=pts[idx].lerp(pts[idx+(12 if dt>=0 else -12)],abs(dt))
  for f in o.data.polygons:
   u=f.index%12;v=f.index//12
   if len(f.vertices)!=4:continue
   if u in (4,5,6,7):put(o,f,low)
   if u in (0,1,10,11) and v==at and (j%2 or j>=22) and j!=28:put(o,f,light)
 if o.name in ('Peplum','SashChevron'):
  # Keep original vertex order and only split the warped end caps.
  old=o.data
  faces=[]
  for f in old.polygons:
   ids=list(f.vertices)
   if len(ids)==48 and min(ids)>500:
    # Connect front/back halves with parallel chords from side to side.
    start=ids.index(588);ids=ids[start:]+ids[:start]
    faces.append((ids[0],ids[1],ids[-1]))
    for k in range(1,23):
     faces.extend([(ids[k],ids[k+1],ids[-k]),(ids[-k],ids[k+1],ids[-k-1])])
    faces.append((ids[23],ids[24],ids[25]))
   elif len(ids)==10:
    start=ids.index(min(ids));ids=ids[start:]+ids[:start]
    if ids[1]>ids[-1]:ids=ids[1:]+ids[:1]
    faces.extend((ids[j],ids[j+1],ids[-j-2],ids[-j-1]) for j in range(4))
   else:faces.append(ids)
  new=B.data.meshes.new(o.name+'_caps')
  new.from_pydata([v.co[:] for v in old.vertices],[],faces)
  new.materials.append(old.materials[0])
  for f in new.polygons:f.use_smooth=len(f.vertices)==4
  o.data=new
  B.data.meshes.remove(old)
out=D/'V02';out.mkdir(exist_ok=True)
B.ops.wm.save_as_mainfile(filepath=str(out/'XiaoYan_Teen_QingYi_v02.blend'))

