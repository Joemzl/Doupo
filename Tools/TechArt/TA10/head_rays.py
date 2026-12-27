"""Offline orthographic first-hit regression for ART-28. Run after head_trial.prepare."""
from pathlib import Path
from math import radians, sin, cos
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
import json
import runpy

trial = runpy.run_path(str(Path(__file__).with_name("head_trial.py")))
dest = trial["dest"]


def tree():
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    points,faces,ids = [],[],[]
    for obj in bpy.context.scene.objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        o = obj.evaluated_get(deps)
        mesh = o.to_mesh()
        start = len(points)
        points.extend(o.matrix_world @ v.co for v in mesh.vertices)
        for face in mesh.polygons:
            faces.append(tuple(start+i for i in face.vertices))
            ids.append((obj.name,mesh.materials[face.material_index].name))
        o.to_mesh_clear()
    return BVHTree.FromPolygons(points,faces),ids


def inspect(acc,deg,step=1):
    bvh,ids = acc
    a = radians(deg)
    d = Vector((-sin(a),cos(a),0))
    right = Vector((cos(a),sin(a),0))
    def hit(x,y):
        p = origin+right*((x+.5-448)*unit)+Vector((0,0,(447.5-y)*unit))
        at,normal,i,t = bvh.ray_cast(p,d)
        return ids[i] if i is not None else ("","")
    origin = Vector((0,center_y,z))-d*1.25
    side = abs(deg)==90
    x0,x1 = (105,315) if deg==90 else (581,791) if deg==-90 else (75,821)
    eyes = {"QY_white","QY_navy","QY_light","QY_iris"}
    region = {}
    for y in range(456,649,step):
        for x in range(x0,x1,step):
            obj,mat = hit(x,y)
            if mat in eyes:
                region[x,y] = mat
    result = dict(samples_step=step,eye_hits=len(region),white=sum(k=="QY_white" for k in region.values()),
                  iris=sum(k=="QY_iris" for k in region.values()))
    if side:
        x = 241 if deg==90 else 654
        result["probe"] = hit(x,546)
        result["row"] = []
        for i in range(x0,x1):
            obj,mat = hit(i,546)
            if mat.startswith("tripo_"):
                mat = "head"
            if not result["row"] or result["row"][-1][2:]!=[obj,mat]:
                result["row"].append([i,i,obj,mat])
            result["row"][-1][1] = i
        seen = set()
        queue = [(x,546)]
        while queue:
            u,v = queue.pop()
            if (u,v) not in region or (u,v) in seen:
                continue
            seen.add((u,v))
            queue.extend(((u-1,v),(u+1,v),(u,v-1),(u,v+1)))
        result["probe_island"] = len(seen)
        if seen:
            result["bounds"] = [min(i) for i in zip(*seen)]+[max(i) for i in zip(*seen)]
    return result


def collar(scene):
    import numpy as np
    obj = bpy.data.objects["QY_Head_H35"]
    rest = trial["xyz"](obj.data.vertices)[:39883]*100
    x,y,z = rest.T
    groups = dict(chin=(y<-6)&(abs(x)<3.7)&(z<150.5),
                  nape=(y>4.1)&(z<152.5),neck=(z<145.5)&(abs(x)<3)&(abs(y)<3))
    result = {}
    for f in (0,54,81,101,114,143,170):
        scene.frame_set(f*2+1)
        o = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        points = trial["xyz"](o.data.vertices)[:39883]*100
        row = {}
        for key,mask in groups.items():
            vs = points[mask]
            v = vs[vs[:,2].argmin()]
            # ART-29 natural pose section AABBs, not a replacement garment.
            lo,hi = ((-5.917,3.41),(5.608,5.487)) if key=="nape" else ((-8.478,-9.215),(8.27,5.301))
            limit = 146.8 if key=="nape" else 145.3
            inside = vs[((vs[:,:2]>=lo)&(vs[:,:2]<=hi)).all(axis=1)]
            row[key] = dict(low_xyz_cm=v.tolist(),sample_size=len(vs),
                            max_shift_cm=float(np.linalg.norm(vs-rest[mask],axis=1).max()),
                            window_low_cm=float(inside[:,2].min()) if len(inside) else None,
                            below=int((inside[:,2]<limit).sum()),raised2=int((inside[:,2]<limit+2).sum()))
        result[f] = row
    return result


def sweep(scene):
    """Scan both bound eyes independently, excluding hair, skin of the face and the opposite eye."""
    obj = bpy.data.objects["QY_Head_H35"]
    scene.frame_set(1)
    shapes = obj.data.shape_keys
    shapes.animation_data_clear()
    states = [(0,0,0),(0,15,0),(0,-15,0),(0,0,10),(0,0,-10),(.5,0,0),(1,0,0),
              (1,-15,10),(1,15,-10),(0,0,0),(0,-15,10),(0,15,-10),(.5,15,10),(.5,-15,-10)]
    angles = [-90,-75,-60,-38,0,38,60,75,90]
    report = dict(angles=angles,states=states,counts={},extra=[],closed_visible=[])
    targets = [trial["weights"](*state) for state in states]
    ue = json.loads((dest/"ue.json").read_text())["compressed"]["closed"]
    report["compressed_frames"] = list(ue)
    for idx,values in enumerate(targets+list(ue.values())):
        closed = idx>=len(states) or states[idx][0]==1
        for name,w in values.items():
            shapes.key_blocks[name].value = w
        bpy.context.view_layer.update()
        dep = bpy.context.evaluated_depsgraph_get()
        mesh = obj.evaluated_get(dep).data
        points = [v.co.copy() for v in mesh.vertices]
        groups = {"L":([],[],set()),"R":([],[],set())}
        for poly in mesh.polygons:
            mat = mesh.materials[poly.material_index].name
            if mat in ("QY_brow","QY_lip") or not mat.startswith("QY_"):
                continue
            face = tuple(poly.vertices)
            faces,mask,materials = groups["L" if points[face[0]].x>0 else "R"]
            materials.add(mat)
            faces.append(face)
            mask.append(mat in ("QY_white","QY_iris","QY_navy","QY_light"))
        for side,(faces,mask,materials) in groups.items():
            assert materials=={"QY_skin","QY_white","QY_iris","QY_navy","QY_light","QY_ink","QY_lower"},materials
            assert len(faces)==len(groups["L"][0])
            acc = BVHTree.FromPolygons(points,faces)
            center = Vector((.038 if side=="L" else -.038,-.076,1.559))
            counts = []
            for deg in angles:
                a = radians(deg)
                d = Vector((-sin(a),cos(a),0))
                right = Vector((cos(a),sin(a),0))*unit
                origin = center-d*.4
                pixels = set()
                for y in range(156):
                    start = origin+Vector((0,0,(77.5-y)*unit))
                    for x in range(190):
                        i = acc.ray_cast(start+right*(x-94.5),d)[2]
                        if i is not None and mask[i]:
                            pixels.add((x,y))
                counts.append(len(pixels))
                if closed and pixels:
                    report["closed_visible"].append([idx,side,deg,len(pixels)])
                areas = []
                while pixels:
                    stack = [pixels.pop()]
                    n = 0
                    while stack:
                        i,j = stack.pop()
                        n += 1
                        for x in range(i-1,i+2):
                            for y in range(j-1,j+2):
                                if (x,y) in pixels:
                                    pixels.remove((x,y))
                                    stack.append((x,y))
                    areas.append(n)
                if len(areas)>1:
                    report["extra"].append([idx,side,deg,sorted(areas,reverse=True)])
            report["counts"][str(idx)+side] = counts
            print("SWEEP",idx,side,counts,flush=True)
    return report


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(trial["source"]),use_scripts=False,load_ui=False)
    scene = bpy.context.scene
    z = scene.camera.location.z
    unit = scene.camera.data.ortho_scale/896
    center_y = .009307623840868473  # ART-28 review.register depth * scale
    out = dict(center_y=center_y,z=z,mm_px=1000*unit)
    acc = tree()
    for degree in (90,-90,38,-38):
        row = inspect(acc,degree)
        print("SOURCE",degree,row,flush=True)
        out["source"+str(degree)] = row
    del acc
    bpy.ops.wm.open_mainfile(filepath=str(dest/"Trial.blend"),use_scripts=False,load_ui=False)
    scene = bpy.context.scene
    out["neck"] = collar(scene)
    for frame in (0,10,13,20,26,38,54,60,81,84,126,143,170,188):
        scene.frame_set(frame*2+1)
        acc = tree()
        rows = {}
        for degree in ((0,38,-38,60,-60,75,-75,90,-90) if frame in (0,10,13,20,26,38) else (0,)):
            row = inspect(acc,degree,1 if degree or frame in (13,60,84,143,170) else 2)
            rows[degree] = row
            print("TRIAL",frame,degree,row["eye_hits"],row.get("probe_island"),flush=True)
        out[str(frame)] = rows
    if trial["revision"]=="01":
        assert out["source90"]["probe"][0]=="Sclera_L" and out["13"][90]["probe_island"]>0
    else:
        assert out["source90"]["probe"][0]=="OrbitalWall_L"
        out["isolated"] = sweep(scene)
    assert all(out[str(f)][0]["eye_hits"]==0 for f in (13,60,84,143,170))
    (dest/"rays.json").write_text(json.dumps(out,indent=2))
    if "isolated" in out:
        assert all(out["13"][d]["eye_hits"]==0 for d in out["13"])
        test = out["isolated"]
        assert not test["closed_visible"],test["closed_visible"]
        assert not test["extra"],test["extra"]
        for side in "LR":
            assert test["counts"]["0"+side]==test["counts"]["9"+side]
    print("RAYS DONE")
