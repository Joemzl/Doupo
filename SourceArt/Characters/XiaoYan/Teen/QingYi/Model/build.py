# Blender 5.3, ART-26. Construction coordinates in mm, output in metres.
import bpy as B, bmesh, os, sys, json
from pathlib import Path
from math import *
from mathutils import Vector as V
D=Path(__file__).parent
B.ops.wm.read_factory_settings(use_empty=True)
scene=B.context.scene
scene.unit_settings.system='METRIC'
palette=dict(Skin='ffcb9f',Blush='d88467',Ink='190f1b',White='fffafa',Iris='0d7ea1',Aqua='3ee1eb',
 Hair='163451',Midnight='102338',Glint='315d84',Jade='275560',Deep='193945',Silk='eceaf1',
 Gold='f9af18',Amber='ca7310',Pant='203641',Boot='20232f',Suede='b9aba1',Black='211e23')
mats={}
def linear(h):
 return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
for name,h in palette.items():
 m=mats[name]=B.data.materials.new('QY_'+name)
 m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 m.diffuse_color=p.inputs['Base Color'].default_value=linear(h)
 m.roughness=p.inputs['Roughness'].default_value=.43 if name in ['Iris','Aqua','Black'] else .72
 p.inputs['Specular IOR Level'].default_value=.21
 if name in ['White','Aqua','Iris']:
  p.inputs['Emission Color'].default_value=linear(h)
  p.inputs['Emission Strength'].default_value=.35
bone='head'
def mesh(name,pts,faces,mat,anchor=None):
 data=B.data.meshes.new(name)
 data.from_pydata([V(p)*.001 for p in pts],[],faces)
 bm=bmesh.new();bm.from_mesh(data)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 bm.to_mesh(data);bm.free()
 obj=B.data.objects.new(name,data)
 scene.collection.objects.link(obj)
 obj['bone']=anchor or bone
 data.materials.append(mats[mat])
 for f in data.polygons:f.use_smooth=True
 data.update()
 return obj
def loft(name,rows,mat,anchor=None,wrap=False):
 n=len(rows[0]);k=len(rows)
 faces=[(j*n+i,j*n+(i+1)%n,((j+1)%k)*n+(i+1)%n,((j+1)%k)*n+i) for j in range(k if wrap else k-1) for i in range(n)]
 if not wrap:faces+=[tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))]
 o=mesh(name,sum(rows,[]),faces,mat,anchor)
 if not wrap:
  for f in o.data.polygons[-2:]:f.use_smooth=False
 return o
def angles(n):return [2*pi*i/n for i in range(n)]
def oval(x,y,z,w,d,n=24):return [(x+w*sin(a),y-d*cos(a),z) for a in angles(n)]
def body(name,profile,mat,n=24):
 return loft(name,[oval(x,y,z,w,d,n) for z,w,d,x,y in profile],mat)
def bead(name,x,y,z,w,d,h,mat,n=16):
 return loft(name,[oval(x,y,z+h*sin(a),w*cos(a),d*cos(a),n) for a in [-1.51,-1.2,-.8,-.4,0,.4,.8,1.2,1.51]],mat)
def smooth(keys,steps=3):
 keys=[V(k) if len(k)<=4 else list(k) for k in keys]
 out=[]
 for i,(b,c) in enumerate(zip(keys,keys[1:])):
  a=keys[max(0,i-1)];d=keys[min(len(keys)-1,i+2)]
  for j in range(steps):
   t=j/steps
   out.append([v+.5*t*((w-u)+t*(2*u-5*v+4*w-x+t*(3*(v-w)+x-u))) for u,v,w,x in zip(a,b,c,d)])
 return out+[list(keys[-1])]
def stroke(name,keys,mat,axis=(0,-1,0),n=10,steps=3):
 path=smooth(keys,steps);rows=[]
 for j,(x,y,z,w,*rest) in enumerate(path):
  T=(V(path[min(j+1,len(path)-1)][:3])-V(path[max(0,j-1)][:3])).normalized()
  U=T.cross(V(axis)).normalized();W=U.cross(T)
  rows.append([V((x,y,z))+U*(max(.09,w)*sin(a))+W*(max(.09,rest[0] if rest else w)*cos(a)) for a in angles(n)])
 return loft(name,rows,mat)
def g(t):return exp(-t*t)

# Craniofacial sections. The skin surface drives lid and mouth placement.
profile=smooth([(1476,5,-54,7),(1480,16,-48,21),(1493,33,-34,39),(1512,54,-14,63),
 (1538,68,0,81),(1564,74,4,86),(1590,76,6,89),(1620,76,8,87),(1650,66,10,74),(1674,42,8,49),(1685,8,6,12)],4)
def surface(x,z):
 i=next((i for i,r in enumerate(profile) if r[0]>=z),len(profile)-1)
 a,b=profile[max(0,i-1)],profile[i];t=(z-a[0])/max(.01,b[0]-a[0])
 _,w,y,d=[u+(v-u)*t for u,v in zip(a,b)]
 f=max(0,1-(x/w)**2)**.5
 nose=13*g((z-1530)/8)*g(x/6)+8*g((z-1544)/22)*g(x/6)
 lips=(3*g((z-1507)/4)+2*g((z-1513)/3))*g(x/15)
 socket=3*g((abs(x)-32)/18)*g((z-1563)/11)
 return y-d*f+(socket-nose-lips-3*g((z-1540)/14)*g((abs(x)-35)/15))*f
rows=[]
for z,w,y,d in profile:
 rows.append([(w*sin(a),surface(w*sin(a),z) if cos(a)>0 else y-d*cos(a),z) for a in angles(88)])
loft('Face',rows,'Skin')
for s in (-1,1):
 bead('Ear',s*74,-1,1544,13,10,22,'Skin')
 bead('EarConcha',s*80,-8,1545,6,3,13,'Blush')
 stroke('EarFold',[(s*83,-10,1551,1),(s*78,-12,1546,2),(s*78,-11,1538,.5)],'Skin')
 def eye(x,z):
  u=(x-32)/21
  return (s*x,surface(x,z)-1.7-4.2*max(0,1-u*u-((z-1564-4*u)/12)**2),z)
 def lid(t,top=True):
  return 1564+5*t+(10 if top else -9)*max(0,1-t*t)**.7
 def disc(name,cx,cz,w,h,offset,mat):
  rings=[]
  for k in (.05,.38,.72,1,.98,.05):
   row=[]
   for a in angles(32):
    x=cx+w*k*cos(a);z=cz+h*k*sin(a);u=(x-32)/21
    if name=='Sclera':z=1564+5*u+(10 if sin(a)>0 else 9)*k*sin(a)*max(.001,1-u*u)**.2
    else:z=min(lid(u)-.1,max(lid(u,False)+.1,z))
    X,Y,Z=eye(x,z)
    row.append((X,Y-offset+(.7 if len(rings)>3 else 0),Z))
   rings.append(row)
  loft(name,rings,mat)
 disc('Sclera',32,1564,21,10,0,'White')
 disc('IrisRim',31,1565,9.5,11,.46,'Ink')
 disc('Iris',31,1565,8.6,10,.84,'Iris')
 disc('IrisLight',31,1560,6.6,4,1.12,'Aqua')
 disc('Pupil',31,1566,4.5,7,1.55,'Midnight')
 for x,z,r in [(35,1569,1.94),(28,1560,.8)]:
  X,Y,Z=eye(x,z);bead('Catchlight',X,Y-2.2,Z,r,.74,r,'White',10)
 for top in (True,False):
  ks=[]
  for i in range(17):
   u=i/8-1;X,Y,Z=eye(32+21*u,lid(u,top))
   ks.append((X,Y-1.2,Z,(.4+1.75*(1-abs(u-.42)*.62)) if top else .44,1))
  if top:ks.append((s*59,surface(59,1572)-2,1572,.12,.3))
  stroke('Lash',ks,'Ink',steps=1)
 stroke('Brow',[(s*x,surface(x,z)-1.6,z,r,1.42) for x,z,r in [(7,1575,.42),(15,1577,2.6),(35,1585,3.1),(49,1589,1.9),(59,1589,.24)]],'Ink')
 stroke('Nostril',[(s*x,surface(x,z)-.54,z,r) for x,z,r in [(3,1525,.14),(5,1526,.55),(7,1527,.12)]],'Blush')
stroke('Smile',[(x,surface(x,z)-.95,z,r) for x,z,r in [(-17,1511,.25),(-13,1510,.74),(-5,1509,.55),(5,1509,.63),(15,1511,.8),(20,1514,.25)]],'Ink')

# Offset crown and layered locks. Negative Y is the front.
body('Cap',[(1501,44,35,0,57),(1540,75,53,0,52),(1595,89,80,0,30),(1640,92,100,0,8),(1675,77,87,-2,8),(1700,47,63,-6,5),(1712,17,32,-8,4)],'Midnight',40)
def lock(keys,mat='Hair',axis=(0,-1,0)):
 return stroke('Lock',keys,mat,axis,12,4)
for i in range(-4,5):
 a=i*.355
 def at(r,z,w,d,b=0):return (r*sin(a+b),r*cos(a+b)+4,z,w,d)
 lock([at(45,1655,24,19),at(80,1611,31,24),at(91,1550+abs(i)*4,23,16),at(81,1493+abs(i)*5+9*(i%2),.45,.4,.14)],'Midnight' if i%2 else 'Hair',(sin(a),cos(a),0))
 lock([at(25,1694,21,14),at(76,1668,32,26),at(101,1623,27,17,.08),at(119+9*(i%2),1587-12*(i%3),.35,.3,.23)],'Hair',(sin(a),cos(a),0))
for s in (-1,1):
 lock([(s*52,-53,1656,23,14),(s*72,-55,1610,18,16),(s*72,-42,1566,12,11),(s*64,-41,1535,.3,.3)])
 lock([(-38,-47,1690,13,15),(s*60,-30,1676,33,28),(s*93,-18,1621,25,23),(s*128,4,1587,.4,.4)])
lock([(-48,-49,1678,14,16),(-70,-54,1643,24,18),(-94,-48,1600,13,13),(-139,-38,1571,.4,.3)])
lock([(-49,-70,1671,16,12),(-76,-65,1619,18,16),(-88,-52,1562,13,12),(-79,-44,1505,.36,.32)])
lock([(-50,-76,1669,12,10),(-28,-94,1626,26,15),(-8,-96,1585,16,11),(17,-96,1540,.4,.35)])
lock([(-50,-72,1672,14,12),(-8,-94,1651,30,16),(42,-87,1618,22,15),(107,-59,1572,.4,.36)])
lock([(-53,-66,1675,11,15),(3,-68,1685,31,28),(66,-55,1662,22,21),(133,-20,1638,.3,.3)])
lock([(-43,-78,1678,12,11),(-13,-100,1663,15,9),(27,-105,1650,11,7),(66,-99,1648,.3,.3)])
lock([(-32,-25,1691,18,14),(13,-16,1703,19,21),(59,-1,1697,11,13),(104,11,1683,.4,.3)])
lock([(-34,-12,1699,10,13),(-4,-13,1724,12,12),(34,-11,1741,5,6),(66,-6,1750,.25,.25)])

# Neck, wrap and standing collar
bone='neck'
body('Neck',[(1360,73,66,0,2),(1405,58,53,0,1),(1450,44,44,0,3),(1502,43,42,0,6),(1540,49,45,0,8)],'Skin')
bone='spine_02'
body('Chest',[(1300,111,85,0,0),(1370,125,82,0,1),(1408,84,66,0,2),(1430,49,48,0,1)],'Skin')
# wrap tunic surface including diagonal folds
sections=[(1050,102,79),(1095,103,81),(1117,114,87),(1132,116,91),(1148,105,85),(1180,110,87),(1220,122,90),(1270,136,99),(1330,154,100),(1378,190,85),(1394,181,76),(1429,72,63),(1463,78,69),(1481,84,73)]
def coat(z,a):
 i=next((i for i,r in enumerate(sections) if r[0]>=z),len(sections)-1)
 A,C=sections[max(0,i-1)],sections[i]
 t=(z-A[0])/max(.1,C[0]-A[0]);w,d=[u+t*(v-u) for u,v in zip(A[1:],C[1:])]
 fold=(5*sin(6*a+.033*z)+3*sin(9*a-.045*z))*g((z-1144)/79)+2*cos(7*a)*g((z-1290)/100)
 return V(((w+fold)*sin(a),-(d+fold)*cos(a),z))
def gap(z):
 return asin(min(1,max(0,(z-1260)/80))*(38+max(0,z-1429)*.13)/coat(z,pi/2).x)
def ribbon(name,grid,mat,delta=(0,3,0)):
 rows=[r+[V(p)+V(delta) for p in reversed(r)] for r in grid]
 return loft(name,rows,mat)
levels=sorted(set([t[0] for t in sections]+list(range(1065,1479,12))+[1260,1368,1471]))
def jacketrow(z):
 a=gap(z)
 row=[coat(z,a+(2*pi-2*a)*i/52) for i in range(53)]
 if a==0:row=row[:-1]
 return row
# closed lower torso, upper band follows clavicle with an open V
loft('Tunic',[jacketrow(z) for z in levels if z<=1260],'Jade','spine_01')
def band(z,start,end,offset=0):
 return [coat(z,a)+V((sin(a),-cos(a),0))*offset for a in [start+(end-start)*i/48 for i in range(49)]]
def shell(name,heights,mat,offset=0):
 rows=[]
 for z in heights:
  a=max(.002,gap(z))
  rows.append(band(z,a,2*pi-a,offset)+band(z,2*pi-a,a,offset-5))
 loft(name,rows,mat)
shell('Collar',[z for z in levels if z>=1250],'Jade')
shell('CollarLip',[1470,1474,1482],'Silk',2)
for s in [-1,1]:
 grid=[]
 for z in levels:
  if z<1260:continue
  a=gap(z)
  grid.append([coat(z,s*(a+u))+V((s*sin(a),-cos(a),0))*3 for u in (-.018,.032,.074,.105)])
 ribbon('Lapel',grid,'Silk',(0,6,0))
for i in range(4):
 z=1242+25*i
 body('Wrap',[(z,83,63,0,-29),(z+23,89,65,0,-29),(z+26,88,64,0,-29)],'Silk',32)
grid=[]
for z in range(1082,1269,4):
 a=(z-1260)*.0042
 grid.append([coat(z,a+u)+V((sin(a),-cos(a),0))*5 for u in (-.082,-.04,0,.04,.082)])
ribbon('CrossBinding',grid,'Silk',(3,8,0))
# Pendant and cord
for s in [-1,1]:
 stroke('Cord',[(s*43,-12,1450,2),(s*42,-57,1412,2),(s*33,-80,1395,2),(s*6,-89,1375,2)],'Black')
bead('Knot',0,-90,1375,6,4,6,'Black')
loft('Ring',[[(sin(a)*(11+3.6*cos(b)),-92+3.6*sin(b),1362+cos(a)*(11+3.6*cos(b))) for b in angles(10)] for a in angles(32)],'Black',wrap=True)
bone='pelvis'
def hem(t,a,offset=0):
 w=104+87*t**.83;d=84+43*t**.83
 crease=(sin(8*a+2*t)+cos(5*a-4*t))*4*sin(pi*t)
 return V(((w+crease+offset)*copysign(abs(sin(a))**(.99-.37*t),sin(a)),-(d+crease+offset)*copysign(abs(cos(a))**(.99-.37*t),cos(a)),1080-t*(183+56*(1-abs(sin(a)))**3)))
loft('Peplum',[[hem(t/12,a) for a in angles(48)] for t in range(13)],'Jade')
loft('Hem',[[hem(t,a,o) for a in angles(48)] for t,o in [(.855,2),(.87,3),(.99,3),(1.005,1),(1.005,-3),(.855,-3)]],'Silk',wrap=True)
ribbon('FrontEdge',[[hem(t/16,-.79+.084*j,3) for j in range(3)] for t in range(17)],'Silk',(4,5,0))
loft('Girdle',[[(w*sin(a),-d*cos(a),z+4*cos(2*a)+3*sin(a)) for a in angles(40)] for z,w,d in [(1063,109,86),(1066,115,93),(1074,115,94),(1094,115,95),(1103,115,95),(1105,114,94)]],'Gold')
bead('SashKnot',111,-10,1074,19,28,23,'Amber')
def tail(t):
 x=115+116*t+38*sin(t*pi);y=-15-50*t-28*sin(t*pi);z=1078-545*t
 w=10+12*t
 return [(x+w*u,y-u*13,z+35*t**5*u) for u in [-1,-.45,0,.45,1]]
ribbon('SashTail',[tail(j/24) for j in range(25)],'Gold',(3,5,0))
ribbon('SashChevron',[[(x,y-2,z+abs(j-2)*8) for j,(x,y,z) in enumerate(tail(t))] for t in [.80,.82,.85]],'Silk',(2,3,0))

# QY_01 joint centres. Sleeve and wrist sections normal to the limb.
for s,side in [(1,'_l'),(-1,'_r')]:
 bone='upperarm'+side
 def arm(name,prof,mat,fold=0):
  rows=[]
  for t,w,d in prof:
   y=12*t/282 if t<=282 else 12-28*(t-282)/256
   row=[]
   for a in angles(24):
    f=fold*(.55*sin(5*a+.033*t)+.45*cos(3*a-.043*t))
    r=(w+f)*sin(a)
    row.append((s*(166+.5*t+.866*r),y-(d+f)*cos(a),1382-.866*t+.5*r))
   rows.append(row)
  loft(name+side,rows,mat)
 arm('Sleeve',[(-32,20,32),(-18,38,54),(1,54,67),(26,59,73),(58,58,70),(95,56,66),(130,53,60),(158,59,62),(178,54,61),(197,53,59),(217,58,62),(242,61,59),(259,52,55),(270,47,51),(282,49,52),(297,46,48),(316,39,41)],'Jade',6)
 bone='lowerarm'+side
 arm('Forearm',[(256,34,38),(288,41,42),(314,43,43),(347,40,42),(378,38,40),(410,34,36),(458,27,31),(510,21,26),(540,20,25),(557,21,25)],'Skin')
 arm('Turnback',[(247,54,60),(251,62,68),(263,63,69),(283,58,65),(304,55,59),(313,54,58),(317,48,52),(318,39,41)],'Silk',3)
 bone='hand'+side
 arm('Palm',[(519,19,23),(539,21,26),(561,22,35),(590,21,39),(612,18,38),(624,12,33)],'Skin')
 def finger(name,seq):
  stroke(name+side,[(s*(166+.5*t+.866*r),y,1382-.866*t+.5*r,w,w*.94) for t,r,y,w in seq],'Skin',(0,1,0),10,2)
 for i,L in enumerate([75,82,75,58]):
  y=-46+i*19
  finger('Finger'+str(i),[(601,1,y,9),(625,2,y,9),(625+L*.34,0,y,8.7),(625+L*.65,-8,y+i-1,8),(625+L*.91,-19,y+2,7),(625+L,-25,y+3,4)])
 finger('Thumb',[(553,1,-38,14),(570,-6,-49,14),(589,-16,-57,12),(608,-23,-61,10),(626,-26,-60,9),(632,-27,-58,5)])
 bone='thigh'+side
 def leg(name,prof,mat,fold=0):
  rows=[]
  for z,w,d,y in prof:
   x=138-(z-88)*.055
   row=[]
   for a in angles(24):
    f=fold*(sin(5*a+.02*z)+.5*cos(3*a-.028*z))
    row.append((s*(x+(w+f)*sin(a)),y-(d+f)*cos(a),z+fold*1.3*sin(2*a+.016*z)))
   rows.append(row)
  loft(name+side,rows,mat)
 leg('Trouser',[(979,44,51,0),(941,60,67,0),(896,70,81,0),(840,75,85,-3),(754,70,78,-8),(660,61,69,-16),(583,54,62,-24),(554,56,59,-25),(532,61,63,-25),(512,55,57,-25),(491,54,56,-24),(468,49,54,-21)],'Pant',3.5)
 bone='calf'+side
 leg('Calf',[(524,51,55,-25),(498,57,59,-24),(475,53,54,-22),(449,58,62,-13),(420,53,60,-8),(365,60,70,4),(318,57,65,7),(294,60,60,6),(271,51,53,4),(251,49,54,3),(230,43,46,2)],'Pant',4)
 leg('BootTop',[(199,48,53,0),(204,53,57,0),(233,57,61,1),(268,68,71,3),(279,66,70,3),(280,54,55,3)],'Suede',3)
 leg('BootLeg',[(61,44,54,1),(98,42,50,1),(118,46,51,2),(132,41,46,1),(186,45,51,2),(217,48,50,0)],'Boot',2)
 bone='foot'+side
 def shoe(name,prof,mat):
  rows=[]
  for z,w,d,y in prof:
   row=[]
   for a in angles(32):
    h=sin(a);k=cos(a)
    row.append((s*(138+w*copysign(abs(h)**.75,h)+max(0,k)*13),y-d*copysign(abs(k)**.78,k),z))
   rows.append(row)
  loft(name+side,rows,mat)
 shoe('Sole',[(0,48,125,-65),(4,52,129,-65),(14,52,129,-65),(19,50,126,-65)],'Suede')
 shoe('Shoe',[(16,50,127,-65),(23,51,127,-65),(41,49,125,-64),(53,46,117,-59),(64,43,88,-37),(85,42,66,-14),(110,41,51,0)],'Boot')

# Validate before release, and check the persisted properties on disk.
path=D/'XiaoYan_Teen_QingYi_v01.blend'
B.ops.wm.save_as_mainfile(filepath=str(path))
B.ops.wm.open_mainfile(filepath=str(path))
objects=list(B.context.scene.objects)
allowed={'head','neck','pelvis','spine_01','spine_02'}|{p+'_'+s for p in ['upperarm','lowerarm','hand','thigh','calf','foot'] for s in 'lr'}
audit=dict(parts={},materials={},vertices=0,triangles=0,boundary_or_nonmanifold=0,degenerate=0)
zs=[]
for o in objects:
 assert o['bone'] in allowed and o.matrix_world.is_identity
 m=o.data
 bm=bmesh.new();bm.from_mesh(m)
 bad=sum(not e.is_manifold for e in bm.edges)
 volume=bm.calc_volume(signed=True)
 bm.free()
 m.calc_loop_triangles()
 tiny=sum(t.area<1e-13 for t in m.loop_triangles)
 if bad or tiny or volume<=0:print('INSPECT',o.name,bad,tiny,volume)
 audit['parts'][o.name]=[o['bone'],o.active_material.name,len(m.loop_triangles)]
 audit['vertices']+=len(m.vertices)
 audit['triangles']+=len(m.loop_triangles)
 audit['boundary_or_nonmanifold']+=bad
 audit['degenerate']+=tiny
 zs.extend(v.co.z for v in m.vertices)
 mat=o.active_material
 audit['materials'][mat.name]=dict(srgb=palette[mat.name[3:]],linear=list(mat.diffuse_color)[:3],roughness=mat.roughness)
audit['z_m']=[min(zs),max(zs)]
print(len(objects),len(audit['materials']),{k:v for k,v in audit.items() if k not in ['materials','parts']})
(D/'audit.json').write_text(json.dumps(audit,indent=2,sort_keys=True)+'\n',encoding='utf8')

