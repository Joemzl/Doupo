"""Blender 5.3 background. Verify ENV-03 A01 without running Genesis or source code."""
from pathlib import Path
from hashlib import sha256
import json
import shutil
from tempfile import TemporaryDirectory
import bpy
import numpy as np

BASE = Path(__file__).resolve().parents[3]
WORK = BASE/"Saved/TA10"
SRC = BASE.parent/"ENV-03/SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/ENV03"
EXPECTED = "6caa8a6ed778d829738d04e7560b85edab1377502526e9c7f313af577368d617"


def read(p):
    return json.loads(p.read_text("utf8"))


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def snapshot(path):
    src = SRC/"Portable"
    age = read(src/"age-scene.json")
    native = read(SRC/"Review/build.json")
    offline = read(SRC/"Review/OfflineSHA256.json")
    receipt = read(SRC/"A01.receipt.json")
    assert native["buildPassed"] and receipt["status"]=="succeeded"
    assert native["sourceHash"]==receipt["sourceHash"]==age["sourceVersion"]["sourceHash"]
    assert offline["app.js"]==native["appSha256"] and offline["index.html"]==native["entrySha256"]
    assert digest(SRC/"Genesis/src/scene.ts")==offline["source/src/scene.ts"]
    assert age["coordinates"]==dict(units="meters",upAxis="Y")
    assert age["collision"]["objects"]==[] and age["collision"]["source"]=="unavailable"
    files = {r["file"]:r for r in age["files"]}
    assert files["scenes/scene.gltf"]["sha256"]==EXPECTED and len(files)==9
    wanted = {"age-scene.json","sdk-export-report.json",*files}
    assert {x.relative_to(src).as_posix() for x in src.rglob("*") if x.is_file()}==wanted
    hashes = {}
    for name in sorted(wanted):
        a,b = src/name,path/name
        assert a.resolve().is_relative_to(src) and b.resolve().is_relative_to(path)
        assert a.suffix in (".bin",".gltf",".json",".png")
        if name in files:
            assert a.stat().st_size==files[name]["bytes"] and digest(a)==files[name]["sha256"]
        b.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(a,b)
        hashes[name] = digest(b)
        assert hashes[name]==digest(a)
    doc = read(path/"scenes/scene.gltf")
    assert len(doc["images"])==5 and len(doc["buffers"])==1
    for item in doc["buffers"]+doc["images"]:
        p = (path/"scenes"/item["uri"]).resolve()
        assert p.relative_to(path).as_posix() in files and p.stem==digest(p)
        assert item.get("byteLength",p.stat().st_size)==p.stat().st_size
    for v in doc["bufferViews"]:
        assert v["buffer"]==0 and v.get("byteOffset",0)+v["byteLength"]<=doc["buffers"][0]["byteLength"]
    sdk = read(path/"sdk-export-report.json")
    assert sdk["sourceVersion"]==age["sourceVersion"] and sdk["audit"]["triangles"]==149325
    export = read(path/"export-report.json")
    assert not export["omissions"] and len(doc["materials"])==51
    return dict(source=source_id,sha256=hashes,build_source=native["sourceHash"],
                offline_files_listed=len(offline),warnings=len(export["warnings"]),
                extensions=doc["extensionsUsed"],gltf_materials=len(doc["materials"]))


def hits_box(tris):
    # Clip each candidate triangle to the clearance box, including cross-face cases.
    lo,hi = np.array([-150,-250,.1]),np.array([150,450,270])
    mask = ((tris.max(1)>=lo)&(tris.min(1)<=hi)).all(1)
    count = 0
    for tri in tris[mask]:
        poly = list(tri)
        for j in range(3):
            for sign,bound in [(1,lo[j]),(-1,hi[j])]:
                out = []
                for a,b in zip(poly,poly[1:]+poly[:1]):
                    da,db = sign*(a[j]-bound),sign*(b[j]-bound)
                    if (da>=0)!=(db>=0):
                        out.append(a+(b-a)*da/(da-db))
                    if db>=0:
                        out.append(b)
                poly = out
        count += bool(poly)
    return count


def rock_check(xyz,outline):
    poly = np.array(outline,dtype=float)
    xy = xyz[:,:2]
    gap = np.full(len(xyz),np.inf)
    inside = np.ones(len(xyz),bool)
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        edge = b-a
        v = xy-a
        inside &= (edge[0]*v[:,1]-edge[1]*v[:,0])>=0
        projected = ((v@edge)/(edge@edge)).clip(0,1)
        gap = np.minimum(gap,np.linalg.norm(v-projected[:,None]*edge,axis=1))
    gap[inside] = 0
    return dict(outside_cm=round(float(gap.max()),5),
        worst_xyz=xyz[gap.argmax()].round(4).tolist(),
        exposed_outside_cm=round(float(gap[xyz[:,2]>.1].max()),5),
        margin_546_cm=round(float(506-np.linalg.norm(xy,axis=1).max()),4))


def measure():
    rows = {}
    rocks = {k:(pos,h,outline) for k,pos,h,outline in read(SRC/"Genesis/src/layout.json")["rocks"]}
    for obj in bpy.context.scene.objects:
        if obj.type!="MESH":
            continue
        names = [obj.name]
        parent = obj.parent
        while parent:
            names.insert(0,parent.name)
            parent = parent.parent
        target = obj.name=="SM_TrainingTarget"
        assert names[0]=="Moonlit_A01" and names[1]==("Preview / movable independent asset" if target else "ENV03_Environment")
        data = obj.data
        vertices = np.empty((len(data.vertices),3),dtype=np.float32)
        data.vertices.foreach_get("co",vertices.ravel())
        world = np.asarray(obj.matrix_world)
        pivot = world[:3,3]*[100,-100,100]
        xyz = (vertices@world[:3,:3].T)*[100,-100,100]+pivot
        idx = np.empty((len(data.loop_triangles),3),dtype=np.int32)
        data.loop_triangles.foreach_get("vertices",idx.ravel())
        tris = xyz[idx]
        areas = np.linalg.norm(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]),axis=1)*.5
        row = dict(pivot=pivot.round(4).tolist(),lo=xyz.min(0).round(4).tolist(),hi=xyz.max(0).round(4).tolist(),
                   triangles=len(tris),materials=[m.name for m in data.materials],uv=len(data.uv_layers),
                   colors=len(data.color_attributes),degenerate=int((areas<1e-8).sum()),
                   radius_cm=round(float(np.linalg.norm(xyz[:,:2]-pivot[:2],axis=1).max()),4),
                   lane_triangles=0 if target else hits_box(tris))
        if target:
            assert np.allclose(pivot,[0,-200,0],atol=.001) and abs(row["radius_cm"]-26)<.01
            assert abs(row["lo"][2])<.01 and abs(row["hi"][2]-160)<.01
            assert np.allclose(world[:3,:3],np.eye(3),atol=.0001)
            slots = np.empty(len(data.polygons),dtype=np.int32)
            data.polygons.foreach_get("material_index",slots)
            row["slot_bounds"] = []
            for j in range(len(data.materials)):
                piece = tris[slots==j].reshape((-1,3))-pivot
                row["slot_bounds"].append([piece.min(0).round(3).tolist(),piece.max(0).round(3).tolist()])
        if names[-2].startswith("Rock_"):
            pos,h,outline = rocks[names[-2][-1]]
            assert np.allclose(pivot,[*pos,0],atol=.01) and abs(row["hi"][2]-h)<.01
            row.update(rock_check(xyz,outline))
        if "Court / compacted blue-grey earth" in names:
            row["coplanar_cm2"] = round(float(areas[(abs(tris[:,:,2])<.001).all(1)].sum()),1)
        rows["/".join(names)] = row
    assert len(rows)==44 and sum(r["triangles"] for r in rows.values())==149325
    assert sum("outside_cm" in r for r in rows.values())==3
    assert sum("/SM_TrainingTarget" in k for k in rows)==1
    return rows


if __name__=="__main__":
    assert __debug__
    source_id = "ENV-03 1e82f7a A01"
    WORK.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=WORK,prefix="env_") as tmp:
        folder = Path(tmp)
        report = snapshot(folder/"Portable")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        assert bpy.ops.import_scene.gltf(filepath=str(folder/"Portable/scenes/scene.gltf"))=={'FINISHED'}
        initial = measure()
        bpy.ops.file.pack_all()
        copy = folder/"A01.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(copy),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(copy),load_ui=False,use_scripts=False)
        rows = measure()
        assert initial==rows
        report.update(blender=bpy.app.version_string,reopen=True,objects=len(rows),
            triangles=sum(r["triangles"] for r in rows.values()),materials=len(bpy.data.materials),
            lane_triangles=sum(r["lane_triangles"] for r in rows.values()),
            images=[(im.name,list(im.size),bool(im.packed_file)) for im in bpy.data.images if im.type=="IMAGE"],
            mesh_rows=rows)
        print("A01", {k:v for k,v in report.items() if k not in ("mesh_rows","sha256")})
        for n,r in rows.items():
            if "outside_cm" in r or "coplanar_cm2" in r or "slot_bounds" in r or r["lane_triangles"]:
                print(n,r)
        (WORK/"env_a01.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
        print("TA10 ENV PASS")
