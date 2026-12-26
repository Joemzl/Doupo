"""No external data; verify source parity and sample individual meshes."""
import bpy as b,bmesh,json,hashlib
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path(__file__).resolve().parent
def scan(version):
 path=D.parent/('V'+version)/('XiaoYan_Teen_QingYi_v'+version+'.blend')
 b.ops.wm.open_mainfile(filepath=str(path))
 topology={};morphs={};points={};bad={};zs=[];slots=set();tri=0;errors=0;flat=0
 for o in b.context.scene.objects:
  m=o.data
  topology[o.name]=(o['bone'],tuple(row[:] for row in o.matrix_world),len(m.vertices),[tuple(f.vertices) for f in m.polygons])
  points[o.name]=[v.co[:] for v in m.vertices]
  zs.extend(v.co.z for v in m.vertices)
  slots.update(tuple(m.materials[p.material_index].diffuse_color) for p in m.polygons)
  bm=bmesh.new();bm.from_mesh(m)
  errors+=sum(not e.is_manifold for e in bm.edges)
  assert bm.calc_volume(signed=True)>0,o.name
  bm.free()
  m.calc_loop_triangles()
  t=[tuple(f.vertices) for f in m.loop_triangles];tri+=len(t)
  flat+=sum(f.area<1e-13 for f in m.loop_triangles)
  steps=[0]
  if m.shape_keys:
   base,key=m.shape_keys.key_blocks
   assert key.value==0 and key.relative_key.name=='Basis'
   morphs[o.name]=(key.name,[v.co[:] for v in base.data],[v.co[:] for v in key.data])
   steps=range(11)
  for k in steps:
   coords=[v.co for v in m.vertices] if not k else [a.co.lerp(d.co,k*.1) for a,d in zip(base.data,key.data)]
   tree=BVHTree.FromPolygons(coords,t,all_triangles=True)
   hits=sum(i<j and not set(t[i])&set(t[j]) for i,j in tree.overlap(tree))
   if hits:bad[o.name+':'+str(k)]=hits
 print('v'+version,errors,flat,bad,tri,len(slots))
 return topology,morphs,points,dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),nonmanifold=errors,degenerate=flat,triangles=tri,vertices=len(zs),parts=len(points),swatches=len(slots),self_intersections=bad,z=[min(zs),max(zs)])
old,keys,pts,a=scan('03');new,targets,xyz,c=scan('04')
assert old==new and keys==targets and a['z']==c['z']
assert not (c['nonmanifold'] or c['degenerate'] or c['self_intersections'])
moved={}
for n in pts:
 for u,v in zip(pts[n],xyz[n]):
  if u!=v:
   if old[n][0]!='head' and u[2]!=v[2]:assert n=='Chest' and min(u[2],v[2])>1.30,(n,u,v)
   moved[n]=moved.get(n,0)+1
report=dict(v03=a,v04=c,identical_topology_transforms_bones_and_shape_keys=True,moved=moved,keys={t:sum(len(v[1]) for v in keys.values() if v[0]==t) for t in ['Blink','Fist_L','Fist_R']})
(D/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
