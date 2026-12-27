"""Measure the new weighted hand against ENV-03 UE01 from cold UE component poses."""
import math
import struct
import json
from hashlib import sha256
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def post_bvh(batch,latest=False):
    path = batch["BASE"].parent/"ENV-03/SourceArt/Environments/XiaoFamily/HillCourt/Moonlit/UE01/SM_TrainingTarget.glb"
    if latest:
        path = batch["OUT"]/"UE03.glb"
    blob = path.read_bytes()
    sha = sha256(blob).hexdigest()
    if latest:
        assert sha=="5c7ec6b2bff349bf2094826bec6e53b64f48984b1070ae9e11b045ffd8f5e385"
    else:
        assert sha=="1cde721d453ed6e58ae69754111bfd061eabba48b038ca6bbdc9228b3e65350b"
    end = 20+struct.unpack_from("<I",blob,12)[0]
    gltf = json.loads(blob[20:end])
    def load(i,fmt):
        spec = gltf["accessors"][i]
        view = gltf["bufferViews"][spec["bufferView"]]
        offset = end+8+view.get("byteOffset",0)+spec.get("byteOffset",0)
        return struct.iter_unpack(fmt,blob[offset:offset+view["byteLength"]])
    verts = [(-z*100,x*100,y*100) for x,y,z in load(0,"<fff")]
    faces = list(load(4,"<III"))
    assert len(verts)==3*len(faces) and len(faces)==(5364 if latest else 8676)
    return sha,BVHTree.FromPolygons(verts,faces,all_triangles=True)


def measure(ctx,latest=False):
    ref,batch,data = [ctx[k] for k in ("ref","batch","packed")]
    pose,skin = ctx["pose"],ctx["skin"]
    sha,post = post_bvh(batch,latest)
    nodes = batch["spec"]["nodes_cm"]
    parents = ref["parents"]
    top = [k for k in parents if k.startswith(("spine_","clavicle","upperarm","lowerarm","hand")) or k in ("head","neck")]
    assert len(top)==12
    results = []
    for i in (1,2,3):
        side = "r" if i==2 else "l"
        base = "Punch"+str(i)
        hit = ref["clips"]["A_QY_"+base]["contact"]
        for d in (66,74,82,89,95,100,108,110,112):
            a = max(x for x in nodes if x<=d)
            b = min(x for x in nodes if x>=d)
            w = (d-a)/(b-a) if a!=b else 0
            p = pose(data,base,hit)
            x,y = [pose(data,f"Close{i}_{k:03}",hit) for k in (a,b)]
            for bone in top:
                parent = parents[bone]
                mx,my = [frame[parent].inverted() @ frame[bone] for frame in (x,y)]
                q = mx.to_quaternion().slerp(my.to_quaternion(),w)
                p[bone] = p[parent] @ Matrix.LocRotScale(mx.translation.lerp(my.translation,w),q,None)
            pts = skin("hand_"+side,p,1.)
            values = []
            for pt in pts:
                point = post.ray_cast(Vector((-60,pt.y,pt.z)),Vector((1,0,0)),120)[0]
                if point is not None:
                    values.append((d+point.x-pt.x,pt.z,pt.y))
            assert values
            gap,z,ypos = min(values)
            results.append(dict(index=i,d_cm=d,pair=[a,b],w=w,hit_s=hit,ray_samples=len(values),
                                gap_cm=gap,z_cm=z,y_cm=ypos,reach_cm=max(v.x for v in pts)))
    return dict(source="ANIM-03 0f521e3",target_sha256=sha,mask=top,transition_s=.085,contacts=results)
