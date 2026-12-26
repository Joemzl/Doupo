import bpy as B, json
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path(__file__).parent
def geometry():
 return {o.name:(o['bone'],tuple(row[:] for row in o.matrix_world), [v.co[:] for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]) for o in B.context.scene.objects}
B.ops.wm.open_mainfile(filepath=str(D/'V02/XiaoYan_Teen_QingYi_v02.blend'))
base=geometry()
B.ops.wm.open_mainfile(filepath=str(D/'XiaoYan_Teen_QingYi_v02.blend'))
other=geometry()
for n in base:
 if base[n]!=other[n]:print('DIFF',n,[i for i in range(4) if base[n][i]!=other[n][i]])
assert base==other
report={}
for o in B.context.scene.objects:
 m=o.data
 if not m.shape_keys:continue
 basis,k=m.shape_keys.key_blocks
 assert k.value==0 and k.relative_key.name=='Basis' and all(v.co==b.co for v,b in zip(m.vertices,basis.data))
 if k.name.startswith('Fist'):assert o['bone']=='hand_'+k.name[-1].lower()
 report.setdefault(k.name,{})[o.name]=len(k.data)
 m.calc_loop_triangles()
 tris=[tuple(f.vertices) for f in m.loop_triangles]
 for h in range(11):
  p=[a.co.lerp(b.co,h/10) for a,b in zip(basis.data,k.data)]
  tree=BVHTree.FromPolygons(p,tris,all_triangles=True)
  bad=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(tris[i])&set(tris[j])]
  if bad:raise AssertionError('BVH',o.name,h,len(bad),[(tris[a],tris[b]) for a,b in bad[:1]])
assert {k:sum(v.values()) for k,v in report.items()}=={'Blink':2980,'Fist_L':694,'Fist_R':694}
print({k:sum(v.values()) for k,v in report.items()})
(D/'morph_parts.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')

