"""Read-only source checks. Optional TA-09 assemble smoke test with its local export.py."""
from pathlib import Path
import bpy as b,bmesh,sys,runpy,json,hashlib
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parent
src=D.parent/'XiaoYan_Teen_QingYi_v02.blend'
target=D/'XiaoYan_Teen_QingYi_v03.blend'
def inspect(path):
 b.ops.wm.open_mainfile(filepath=str(path))
 mesh={};keys={};bad={};stats=[0,0,0,0];zs=[]
 for o in b.context.scene.objects:
  m=o.data
  mesh[o.name]=(o['bone'],tuple(row[:] for row in o.matrix_world),len(m.vertices),[tuple(f.vertices) for f in m.polygons])
  zs.extend(v.co.z for v in m.vertices)
  if m.shape_keys:
   keys[o.name]=[(k.name,k.value,[p.co[:] for p in k.data]) for k in m.shape_keys.key_blocks]
  m.calc_loop_triangles()
  bm=bmesh.new();bm.from_mesh(m)
  stats[0]+=sum(not e.is_manifold for e in bm.edges)
  stats[1]+=sum(t.area<1e-13 for t in m.loop_triangles)
  stats[2]+=len(m.vertices);stats[3]+=len(m.loop_triangles)
  assert bm.calc_volume(signed=True)>0,o.name
  bm.free()
  t=[tuple(f.vertices) for f in m.loop_triangles]
  tree=BVHTree.FromPolygons([v.co for v in m.vertices],t,all_triangles=True)
  hits=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(t[i])&set(t[j])]
  if hits:bad[o.name]=len(hits)
 print('Mesh audit',stats,bad)
 return mesh,keys,dict(nonmanifold=stats[0],degenerate=stats[1],vertices=stats[2],triangles=stats[3],self_intersections=bad,z=[min(zs),max(zs)])
a=inspect(src);c=inspect(target)
assert a[:2]==c[:2]
assert a[2]==c[2]
report=dict(mesh=c[2],identical_topology_bones_transforms_and_morphs=True,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(target.read_bytes()).hexdigest())
if '--' in sys.argv:
 export=Path(sys.argv[sys.argv.index('--')+1]).resolve()
 sys.dont_write_bytecode=True
 api=runpy.run_path(str(export))
 assemble=api['assemble']
 tmp=Path.cwd()/'Saved'/'Art26Check'
 tmp.mkdir(exist_ok=True,parents=True)
 assemble.__globals__['OUT']=tmp
 def trial(path):
  b.ops.wm.read_factory_settings(use_empty=True)
  rig=api['API']['build_rig']()
  obj,info=assemble(path,rig)
  weights=[tuple((g.group,g.weight) for g in v.groups) for v in obj.data.vertices]
  return info,weights,json.loads((tmp/'parts.json').read_text())
 first=trial(src);last=trial(target)
 assert first[2]==last[2]
 report['assembly']=last[0]
 report['weight_changes']=sum(u!=v for u,v in zip(first[1],last[1]))
 report['export_sha256']=hashlib.sha256(export.read_bytes()).hexdigest()
 print('Weight changes',report['weight_changes'])
 assert report['weight_changes']==0 and first[0]['morphs']==last[0]['morphs']
 for name,(_,start,end) in last[2].items():
  drift=max((abs(dict(first[1][j]).get(k,0)-dict(last[1][j]).get(k,0)) for j in range(start,end) for k in set(dict(first[1][j]))|set(dict(last[1][j]))),default=0)
  if drift:print(name,drift)
(D/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
