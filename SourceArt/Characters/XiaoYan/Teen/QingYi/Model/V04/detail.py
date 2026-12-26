"""ART-26 v04. Local adjustments to v03; Blender 5.3. No external materials."""
from pathlib import Path
from math import exp,cos,pi
from mathutils import Vector as V
import bpy as b
D=Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(D.parent/'V03/XiaoYan_Teen_QingYi_v03.blend'))
scene=b.context.scene

def swatches(tag,ref,colors):
 result=[]
 for i,h in enumerate(colors.split()):
  m=b.data.materials['QY_'+ref].copy()
  m.name='Q4_'+tag+'_'+str(i)
  col=tuple(((int(h[j:j+2],16)/255+.055)/1.055)**2.4 for j in (0,2,4))+(1,)
  m.diffuse_color=m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=col
  result.append(m)
 return result

hair=swatches('Hair','Hair','0b1c2e 102740 15334f 1a3e5b 214967 295575 326182 40739a 5287ac 699cc3 81b2d2')
skin=swatches('Skin','Skin','ad7055 c88762 dc9d78 ebb08b f8bf99 ffcaa4 ffd1ad')
brow=swatches('Brow','Ink','201521 301c22 402829 53332e 644039')
iris=swatches('Eye','Iris','082339 0b415c 0f6e8b 158fa8 20b5c6 55d7e0 98f6f1')
edge=swatches('Lining','Silk','66778a 8591a6 afb8cc d4d8e8 ececf6 f9f8ff')
inner=swatches('Collar','Jade','0e2330 143342 1e4350 285965 357482')
def color(o,p,m):
 if m.name not in o.data.materials:o.data.materials.append(m)
 p.material_index=o.data.materials.find(m.name)
def g(t):return exp(-t*t)
def lock(o,idx):
 m=o.data
 rows=len(m.vertices)//12
 original=[v.co.copy() for v in m.vertices]
 # Fair outer locks along the existing rail, keep tips and roots fixed.
 for v in m.vertices:
  i=v.index;r,u=divmod(i,12)
  if 0<r<rows-1 and idx not in (24,25,27) and (u in (3,4,5,6,7,8,9) or r>=8):
   v.co=original[i].lerp((original[i-12]+original[i+12])*.5,.37)
  if idx==21 and r>7:v.co.z+=.008*((r-7)/(rows-8))**2
  if idx in (19,21,22,23,25,26) and r>7:
   t=(r-7)/(rows-8)
   v.co.z+=.0025*t*t
 m.update()
 for p in m.polygons:
  r,u=divmod(p.index,12)
  side=min(u,11-u)
  # Wide top planes on the fringe, darker undersides and separated nape locks.
  outer=idx>=18 or idx%2
  value=[5,4,3,2,1,0][side] if outer else [3,3,2,1,1,0][side]
  if r<2 or r>9:value-=1
  if idx<18 and idx%2==0 and r>8:value-=1
  if idx in (24,25,27) and side<2 and 2<=r<=7:value+=1
  if idx in (18,20,23):value-=1
  if idx!=28 and outer and r==4+idx%3 and side<2:
   value=(10 if side==0 else 8) if idx in (22,24,25,27) else (8 if side==0 else 6)
  if idx in (24,25) and r==3+idx%3 and u==11:value=7
  if idx in (18,20,23) and side<2:value=min(5,value)
  if idx==27 and r==4 and side<2:value=7
  if idx==25 and r==5 and u==0:value=8
  if idx<18 and value==8:value=7
  if len(p.vertices)>4:value=1
  color(o,p,hair[max(0,min(value,10))])
def neckline(o):
 # The front two rings of the chest are the lower and upper clavicle ridges.
 for v in o.data.vertices:
  row,j=divmod(v.index,24)
  j=min(j,24-j)
  if j>3:continue
  if o.name=='Chest':
   if row in [1,2]:
    Z=([1397,1403,1404,1397] if row==1 else [1400,1408,1411,1411])[j]
    Y=([-72,-71,-62,-52] if row==1 else [-68,-69,-56,-46])[j]
    v.co.y=Y*.001;v.co.z=Z*.001
   if row==1 and j==1:v.co.x*=.79
   if row==3:v.co.y+=.001
  if o.name=='Neck' and row==1:
   v.co.y+=.005*g(j/1.7)
  if o.name=='Neck' and row==2:v.co.y+=.0015*g(j/1.5)
 o.data.update()
 for p in o.data.polygons:
  row,j=divmod(p.index,24)
  j=min(j,23-j)
  if o.name=='Chest':
   val=([5,5,4,3],[4,4,3,2],[5,5,4,3])[min(2,row)][min(j,3)]
  else:
   val=([5,5,4,3],[5,5,4,3],[5,5,4,3],[4,4,3,3])[min(row,3)][min(j,3)]
  color(o,p,skin[val])
for o in scene.objects:
 n=o.name.split('.')[0]
 if n=='Lock':
  lock(o,int(o.name.split('.')[1]) if '.' in o.name else 0)
 elif n in ['Neck','Chest']:neckline(o)
 elif n=='Brow':
  for v in o.data.vertices:
   x=abs(v.co.x)*1000
   v.co.z+=.001*(1.45*g((x-14)/15)-.45*g((x-47)/11))
  o.data.update()
  for p in o.data.polygons:
   x=abs(p.center.x)*1000
   color(o,p,brow[3 if x<13 or x>48 else 2 if x<21 else 1])
 elif n=='Lash':
  upper=o.name in ('Lash','Lash.002')
  for p in o.data.polygons:
   color(o,p,brow[0 if upper else 3])
 elif n in ['Iris','IrisLight','IrisRim','Pupil']:
  for p in o.data.polygons:
   z=p.center.z*1000
   val=max(1,min(5,round(3.5-(z-1562)*.24)))
   if n=='IrisLight':val=5 if z>1558 else 6
   if n=='IrisRim':val=0 if z>1563 else 1
   if n=='Pupil':val=0
   color(o,p,iris[val])
 elif n=='Lapel':
  for v in o.data.vertices:
   if v.co.z>1.45:v.co.y-=.0015*min(1,(v.co.z-1.45)/.02)
  o.data.update()
  for p in o.data.polygons:
   u=p.index%8
   color(o,p,edge[[3,5,4,2,1,1,0,1][u]])
 elif n=='CollarLip':
  for p in o.data.polygons:
   u=p.index%98
   color(o,p,edge[4 if u<48 else 2])
 elif n=='Collar':
  for p in o.data.polygons:
   if p.center.z>1.422:
    color(o,p,inner[1 if p.index%98>=48 else 3 if p.center.z>1.44 else 2])
b.ops.wm.save_as_mainfile(filepath=str(D/'XiaoYan_Teen_QingYi_v04.blend'))
