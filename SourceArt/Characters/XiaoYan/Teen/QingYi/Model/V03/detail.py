"""ART-26 optional cloth and hair pass on the QY_01 morph model. Blender 5.3."""
from pathlib import Path
from math import *
import bpy as b
from mathutils import Vector
D=Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(D.parent/'XiaoYan_Teen_QingYi_v02.blend'))
scene=b.context.scene
def g(v):return exp(-v*v)
def sat(v):return min(1,max(0,v))
def sign(v):return 1 if v>0 else -1
def ramp(label,base,colors):
 result=[]
 for i,c in enumerate(colors.split()):
  m=b.data.materials['QY_'+base].copy()
  m.name='Q3_'+label+'_'+str(i)
  col=tuple(((int(c[k:k+2],16)/255+.055)/1.055)**2.4 for k in (0,2,4))+(1,)
  m.diffuse_color=m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=col
  result.append(m)
 return result
cloth=ramp('Cloth','Jade','102b34 173943 1b424b 204b54 275560 2b5d68 336a76 417c85')
hair=ramp('Locks','Hair','09192b 0f2438 122c44 183753 1d405f 274f6e 335f80 45769a')
silk=ramp('Binding','Silk','858da8 b0b6ca d3d5e4 eceaf1 f8f6fc')
gold=ramp('Sash','Gold','99500c c9790e e79410 f9af18 ffc841 ffdf76')
trouser=ramp('Trouser','Pant','122029 192a34 203641 294451 32505d')
leather=ramp('Boot','Boot','0d121e 181d2a 232938 303746 404653')
wool=ramp('Wool','Suede','716662 968881 b9aba1 d8cec3')
skin=ramp('Skin','Skin','bf785c de9876 f2b58d ffc79e ffd0ac')
eye=ramp('Blue','Iris','09203c 0a4562 08698a 138db0 21bfd5 7beff2')
def soften(pal):
 out=[]
 for a,c in zip(pal,pal[1:]):
  out.append(a)
  for f in (.25,.50,.75):
   m=a.copy();m.name=a.name+'_'+str(int(f*100))
   m.diffuse_color=m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=tuple(x*(1-f)+y*f for x,y in zip(a.diffuse_color,c.diffuse_color))
   out.append(m)
 return out+[pal[-1]]
soft={id(m):soften(m) for m in [cloth,trouser,gold]}
def paint(o,p,pal,val):
 if id(pal) in soft:pal,val=soft[id(pal)],val*4
 m=pal[max(0,min(len(pal)-1,round(val)))]
 if m.name not in o.data.materials:o.data.materials.append(m)
 p.material_index=o.data.materials.find(m.name)

def drape(x,y,z):
 # Diagonal compression folds spanning both torso objects.
 u=abs(x)
 a=z-1157-.69*x
 c=z-1123+.18*x
 d=z-1318+.42*u
 mask=sat((z-1098)/35)*sat((1425-z)/55)*sat(abs(y)/43)
 if y<0:a=z-1188-.67*x
 r=mask*(6*g(a/18)-4*g((a+22)/13)+4*g(c/10)-3*g((c+12)/11)
    +4*g(d/23)*sat((u-16)/55)-3*g((d+24)/15)*sat(u/80))
 return r,mask,a,c,d
def shape(o):
 name=o.name;n=name.split('.')[0]
 m=o.data
 if m.shape_keys:return
 for v in m.vertices:
  x,y,z=[c*1000 for c in v.co]
  u=abs(x);s=sign(x)
  if n in ['Tunic','Collar','CrossBinding','Lapel','CollarLip']:
   r,mask,a,c,d=drape(x,y,z)
   y+=sign(y)*r
   if n in ['Collar','CollarLip','Lapel']:
    ridge=z-1377+.27*u
    y+=sign(y)*(3.5*g(ridge/11)-2*g((ridge+12)/9))*sat(abs(y)/45)
    if n=='Lapel':y-=1.8
    if n=='Collar' and y>0 and 1300<z<1429:
     z+= (min(u,130)*.244-18)*sin(pi*(z-1300)/129)*sat(y/38)
    if n=='Collar' and y<0 and 1300<z<1429:
     z+= (min(u,125)*.12-10)*sin(pi*(z-1300)/129)*sat(-y/42)
   if n=='CrossBinding':y-=1.2
  if n=='Chest' and y>0:y*=.8
  if n=='Girdle':
   x+=1.2*sin(x*.017+z*.06)
   y+=sign(y)*(2.8*sin(x*.019+z*.116)+1.4*cos(.023*x-.095*z))
  if n in ['Peplum','FrontEdge','Hem']:
   # Add a valley below the belt and two converging ridges without changing rig weights.
   r=z-998-u*.58
   y+=sign(y)*sat(abs(y)/65)*sat((z-893)/40)*(5*g(r/17)-4*g((r+17)/16))
  if n.startswith('Sleeve'):
   t=(u-166)*.5+.866*(1382-z)
   push=(3.2*g((t-155)/14)-2.8*g((t-178)/13)+3.5*g((t-214)/11))*sign(u-166-t*.5)
   if 151<t<213:x+=s*.866*push;z+=.5*push
   y+=sign(y)*sat(abs(y)/42)*(5*g((t-179-.27*(z-1220))/13)-3*g((t-201)/14)+4*g((t-44)/12))
  if n=='Lock':
   j=int(name.split('.')[1]) if '.' in name else 0
   h=(v.index//12)/(len(m.vertices)/12-1)
   if j<18:
    phi=(j//2-4)*.355
    fan=h**2.4
    shift=(14+9*cos(1.73*j))*fan
    x+=shift*sin(phi)+fan*(10 if j%2 else -9)
    y+=shift*cos(phi)+fan*5
    z+=fan*(10*cos(j*1.94)-1)
    if j%2:z+=7*h
   if j==24:
    x+=2.8*g((z-1572)/32);y+=2*g((z-1568)/25)
   if j in [19,21,22,25]:z+=7*h**4
   if j==23:x-=4*h*h
  if n.startswith('Shoe'):
   z+=max(0,(-y-130)/65)**2*5
  if n.startswith('Sole'):z+=max(0,(-y-130)/65)**2*5
  v.co=(x/1000,y/1000,z/1000)
 m.update()
def color(o):
 name=o.name;n=name.split('.')[0]
 for p in o.data.polygons:
  x,y,z=p.center*1000
  u=abs(x);i=p.index
  if n=='Lock':
   j=int(name.split('.')[1]) if '.' in name else 0
   row,k=divmod(i,12)
   q=min(k,11-k)
   depth=sat(row/3)*sat((12-row)/5)
   value=[3.5,2.7,1.8,1.35,1,.5][q]+.45*sin(1.6*j)+.5*depth
   if j<18 and j%2==0:value-=.8
   if row==4+j%3 and q<2 and (j%2 or j>=22) and j!=28:value=6.4 if q==0 else 5
   if row>9:value-=.55
   if len(p.vertices)>4:value=1
   paint(o,p,hair,value)
  elif n=='Cap':paint(o,p,hair,1)
  elif n in ['Collar','Tunic']:
   _,mask,a,c,d=drape(x,y,z)
   val=4+mask*(.77*g(a/32)-1.37*g((a+31)/33)+.5*g(c/14)-.65*g((c+13)/15))
   val-=1.9*sat((u-62)/68)*sat((1360-z)/74)
   val+=.55*g((u-42)/30)*g((z-1268)/92)
   ridge=z-1377+.27*u
   if 1320<z<1435:
    row=i//98
    val+=.6*g((z-1390)/35)
    if y>0 and n=='Collar':
     val+={9:-1.8,10:1.05,11:.5}.get(row,0)
    if y<0:val-=.82*g((u-65)/24)*g((z-1360)/60)
   if z>1423:val=2.5+1.3*sat((z-1432)/33)
   if z<1110:val-=.7
   if n=='Collar' and i%98>=49:val=1.55
   paint(o,p,cloth,val)
  elif n=='Peplum':
   a=z-1001-.56*u
   row=i//48
   val=4+{0:-1.65,1:-1,2:.25,3:-1.35,4:-.38,5:.25}.get(row,0)*sat(1.3-u/96)
   val-=1.42*g((u-74-.45*(z-1000))/32)*g((z-957)/76)
   val+=.45*g((u-102)/24)*g((z-941)/80)
   paint(o,p,cloth,val)
  elif n.startswith('Sleeve'):
   t=(u-166)*.5+.866*(1382-z)
   val=4+.85*g((t-25)/36)-1.05*sat((166+t*.5-u)/44)
   val+=1*g((t-170-.45*(z-1230))/24)-1.06*g((t-201+.33*(z-1210))/28)
   val-=1.6*sat((t-222)/31)
   paint(o,p,cloth,val)
  elif n=='Girdle':
   val=3+1.07*sin(.018*x+z*.117)+.6*cos(.017*x-z*.084)
   if z<1071:val=1
   paint(o,p,gold,val)
  elif n=='SashTail':paint(o,p,gold,[1,3,4,3,2,1,2,2,2,1][i%10])
  elif n in ['CrossBinding','Lapel','FrontEdge']:
   w={'CrossBinding':10,'Lapel':8,'FrontEdge':6}[n]
   paint(o,p,silk,2 if i%w==0 else 3 if i%w<w//2-1 else 1)
  elif n.startswith('Turnback'):
   row=i//24
   paint(o,p,silk,[1,2,3,3,2,3,2,1,1][min(row,8)])
  elif n.startswith(('Trouser','Calf')):
   dx=u-138+(z-88)*.055
   val=2-.65*g((dx+35)/15)+.85*g((dx-27)/17)
   val+=0.7*sin(z*.074+dx*.031)*g((z-512)/84)
   val-=1*g((z-840)/96)
   paint(o,p,trouser,val)
  elif n.startswith('BootTop'):paint(o,p,wool,[1,2,2,3,1,1][min(i//24,5)])
  elif n.startswith('Shoe'):paint(o,p,leather,[0,2,3,2,1,2,2][min(i//32,6)])
  elif n.startswith('BootLeg'):paint(o,p,leather,[1,3,1,2,1][min(i//24,4)])
  elif n.startswith('Sole'):paint(o,p,wool,[1,2,3,1][min(i//32,3)])
  elif n.startswith('Finger'):
   row=i//10
   paint(o,p,skin,2 if row in (0,5) else 4 if row in (2,3,7) else 3)
  elif n=='Iris':paint(o,p,eye,3-(z-1562)*.19)
  elif n=='IrisLight':paint(o,p,eye,4 if z>1559 else 5)
  elif n=='Face':
   if z<1494 and y>-35:paint(o,p,skin,2)
   if 1534<z<1560 and y<-48 and 32<u<57:paint(o,p,skin,3)
for o in scene.objects:
 shape(o)
 color(o)
b.ops.wm.save_as_mainfile(filepath=str(D/'XiaoYan_Teen_QingYi_v03.blend'))
