import bpy as B,bmesh, json,sys,runpy
from pathlib import Path
from mathutils.bvhtree import BVHTree
D=Path(__file__).parent
def scan(p):
 B.ops.wm.open_mainfile(filepath=str(p))
 result={};problems={};stats=[0,0,0,0]
 for o in B.context.scene.objects:
  m=o.data
  m.calc_loop_triangles()
  bm=bmesh.new();bm.from_mesh(m)
  stats[0]+=sum(not e.is_manifold for e in bm.edges)
  stats[1]+=sum(t.area<1e-13 for t in m.loop_triangles)
  stats[2]+=len(m.vertices);stats[3]+=len(m.loop_triangles)
  if bm.calc_volume(signed=True)<=0:print('volume',o.name)
  bm.free()
  t=[tuple(f.vertices) for f in m.loop_triangles]
  tree=BVHTree.FromPolygons([v.co for v in m.vertices],t,all_triangles=True)
  bad=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(t[i])&set(t[j])]
  if bad:problems[o.name]=len(bad)
  result[o.name]=(o['bone'],[tuple(f.vertices) for f in m.polygons])
 print(stats,problems)
 return result
base=scan(D/'XiaoYan_Teen_QingYi_v01.blend')
refined=scan(D/'V02/XiaoYan_Teen_QingYi_v02.blend')
diff=[n for n in base if base[n]!=refined[n]]
assert sorted(diff)==['Peplum','SashChevron']
assert {k:v[0] for k,v in base.items()}=={k:v[0] for k,v in refined.items()}
print('Changed cap topology only:',diff)
materials={m.name:[*m.diffuse_color[:3],m.roughness] for m in B.data.materials if m.users}
(D/'V02/materials.json').write_text(json.dumps(materials,indent=2,sort_keys=True)+'\n')

