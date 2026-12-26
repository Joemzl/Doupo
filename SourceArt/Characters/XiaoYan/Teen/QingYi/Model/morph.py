"""Add the QY_01 relative morphs to the immutable material pass."""
import bpy as B, math,json
from pathlib import Path
from mathutils import Vector as V
from math import *
D=Path(__file__).parent
source=D/'V02/XiaoYan_Teen_QingYi_v02.blend'
dest=D/'XiaoYan_Teen_QingYi_v02.blend'
B.ops.wm.open_mainfile(filepath=str(source))
def key(o,name):
 o.shape_key_add(name='Basis',from_mix=False)
 k=o.shape_key_add(name=name,from_mix=False)
 k.value=0
 return k
def world(t,r,y,s):
 return V((s*(166+.5*t+.8660254*r),y,1382-.8660254*t+.5*r))*.001
def hand(o):
 s=1 if o.name.endswith('_l') else -1
 k=key(o,'Fist_L' if s==1 else 'Fist_R')
 if o.name.startswith('Palm'):
  for v in k.data:
   x,y,z=v.co*1000
   t=(s*x-166)*.5-(z-1382)*.8660254
   r=(s*x-166)*.8660254+(z-1382)*.5
   w=min(1,max(0,(t-537)/74))
   v.co=world(t-w*2,r*(1+.34*w)-w*1.8,y-w*2,s)
  return
 thumb=o.name.startswith('Thumb')
 if thumb:
  # thumb ball, proximal phalanx and external pad, wraps over index and middle
  path=[(550,1,-36,13),(573,-10,-48,14),
        (581,-18,-53,13),(586,-26,-56,13),(592,-33,-55,12),
        (599,-39,-51,12),(605,-44,-44,11),(609,-47,-36,10.7),
        (611,-47,-29,10),(600,-52,-23,9),(612,-45,-18,4)]
 else:
  i=int(o.name[6]);y=-47+18.7*i
  length=[0,2,-1,-7][i]
  path=[(593,10,9),(607,14,10),(619,15,10.2),(629,10,10),
        (635,0,9.7),(637,-11,9.4),(634,-21,10),(627,-28,10),(617,-28,9.7),
        (606,-25,8.6),(599,-24,4.7)]
  path=[(t+length,r,y+(1.5-i)*max(0,j-5)*.3,w*(.92 if i==3 else 1)) for j,(t,r,w) in enumerate(path)]
 assert len(path)*10==len(k.data)
 # Transport each ring in the same local orientation as its original sweep.
 for j,(t,r,y,w) in enumerate(path):
  a,b=path[max(0,j-1)],path[min(len(path)-1,j+1)]
  T=(world(*b[:3],s)-world(*a[:3],s)).normalized()
  U=T.cross(V((0,1,0))).normalized()
  if j and thumb:U=prev.rotation_difference(T) @ prevU
  prev,prevU=T,U
  W=U.cross(T)
  for h in range(10):
   angle=2*pi*h/10
   k.data[j*10+h].co=world(t,r,y,s)+.001*w*(sin(angle)*U+.94*cos(angle)*W)
from mathutils.bvhtree import BVHTree
face=B.data.objects['Face'].data
tree=BVHTree.FromPolygons([v.co for v in face.vertices],[tuple(f.vertices) for f in face.polygons])
def blink(o):
 k=key(o,'Blink')
 lash=o.name.startswith('Lash')
 upper=lash and o.name in ('Lash','Lash.002')
 for j,v in enumerate(k.data):
  x,y,z=v.co*1000
  u=(abs(x)-32)/21
  seam=1562.5+4.5*u-3.6*(1-u*u)
  # Approximate cheek curvature; the skin covers all iris and catchlight meshes.
  if lash:
   center=o.data.vertices[(j//10)*10:(j//10+1)*10]
   mid=sum((a.co for a in center),V())*100
   Y=-82.5+86*(1-sqrt(max(.01,1-(abs(mid.x)/74)**2)))+2.3*exp(-((abs(mid.x)-32)/18)**2)
   v.co=V((x,Y-2+(y-mid.y)*.68,seam+(z-mid.z)*(.85 if upper else .55)))*.001
  else:
   closed=seam+.10*(z-seam)
   hit=tree.ray_cast(V((x,-200,closed))*.001,V((0,1,0)))[0]
   v.co=V((x,hit.y*1000+.65+.06*(y+90)+(.65 if j>=128 and o.name.startswith("Sclera") else 0),closed))*.001
for o in B.context.scene.objects:
 if o.name.startswith(('Palm','Thumb','Finger')):hand(o)
 if o.name.startswith(('Sclera','Iris','Pupil','Lash','Catchlight')):blink(o)
B.ops.wm.save_as_mainfile(filepath=str(dest))

