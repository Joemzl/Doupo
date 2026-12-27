"""Blender 5.3 background. Import a portable snapshot and re-open a separate packed copy."""
import bpy as b
from pathlib import Path
import sys,json
import numpy as np

source, output = map(Path,sys.argv[sys.argv.index("--")+1:])
output.mkdir(parents=True,exist_ok=True)
snapshot=output/"Inspection.blend"


def measure():
    rows=[]
    for obj in sorted(b.context.scene.objects,key=lambda a:a.name):
        if obj.type!="MESH":
            continue
        m=obj.data
        chain=[]
        node=obj
        while node:
            chain.insert(0,node.name)
            node=node.parent
        xyz=np.empty(len(m.vertices)*3,dtype=np.float32)
        m.vertices.foreach_get("co",xyz)
        mat=np.asarray(obj.matrix_world)
        xyz=(xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])*[100,-100,100]
        point=mat[:3,3]*[100,-100,100]
        row=dict(path="/".join(chain),pivot=point.round(3).tolist(),
                 lo=xyz.min(0).round(3).tolist(),hi=xyz.max(0).round(3).tolist(),
                 triangles=len(m.loop_triangles),materials=[a.name if a else None for a in m.materials],
                 uv=len(m.uv_layers),colors=len(m.color_attributes))
        row["radius_from_pivot"]=round(float(np.linalg.norm(xyz[:,:2]-point[:2],axis=1).max()),3)
        row["lane_vertices"]=int(((abs(xyz[:,0])<150)&(xyz[:,1]>-250)&(xyz[:,1]<450)&
                                  (xyz[:,2]>.1)&(xyz[:,2]<=270)).sum())
        if "/Rock_" in row["path"]:
            ident=row["path"].split("/Rock_")[1][0]
            cfg=json.loads((Path(__file__).parent/"A01.request.json").read_text(encoding="utf8"))
            rock=next(r for r in json.loads(cfg["input"]["layout"])["rock_proposals"] if r["id"]==ident)
            poly=np.array(rock["outline_xy"],dtype=float)
            gap=np.full(len(xyz),np.inf)
            within=np.ones(len(xyz),dtype=bool)
            for a,bp in zip(poly,np.roll(poly,-1,axis=0)):
                u=bp-a
                q=xyz[:,:2]-a
                within&=u[0]*q[:,1]>=u[1]*q[:,0]
                w=(q@u/(u@u)).clip(0,1)
                gap=np.minimum(gap,np.linalg.norm(q-w[:,None]*u,axis=1))
            gap[within]=0
            row["max_xy_outside_design_cm"]=round(float(gap.max()),4)
            row["outer_player_margin_cm"]=round(float(520-np.linalg.norm(xyz[:,:2],axis=1).max()),4)
            row["ring_546_player_margin_cm"]=round(row["outer_player_margin_cm"]-14,4)
        rows.append(row)
    if not rows:
        raise RuntimeError("empty portable")
    return rows


b.ops.wm.read_factory_settings(use_empty=True)
status=b.ops.import_scene.gltf(filepath=str(source))
if "FINISHED" not in status:
    raise RuntimeError("glTF import failed")
before=measure()
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(snapshot))
b.ops.wm.open_mainfile(filepath=str(snapshot),load_ui=False,use_scripts=False)
rows=measure()
if rows!=before:
    raise RuntimeError("roundtrip mismatch")
report=dict(blender=b.app.version_string,packed_reopen=True,objects=len(rows),
            triangles=sum(o["triangles"] for o in rows),rows=rows)
(output/"readback.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print("ENV03 PASS",len(rows),report["triangles"])
