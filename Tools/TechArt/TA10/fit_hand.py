"""Transfer only the twelve bff74f6 hand pieces to the 65af085 rig, preserving indexing."""
import bpy, json, runpy
from hashlib import sha256
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
base = runpy.run_path(str(here/"fit_mesh.py"))
fit = runpy.run_path(str(here/"fit_bind.py"))
d = Path.cwd()/"Saved/TA10/HandAudit"
assert Path.cwd()==here.parents[2] and Path.cwd().name=="TA-10"
assert d.resolve().is_relative_to(here.parents[2]/"Saved/TA10")
src = d/"Hands02.blend"
source_sha = "fb99489b5445e932d6bb5a94a938e5c8334118a64433dfdebb0f6584e8a2a0d8"
output = d/"QY_01_FitA_Hand02.blend"
assert __debug__ and d.resolve()==d


def field(seq,name,n,dtype=np.float32):
    values = np.empty(len(seq)*n,dtype=dtype)
    seq.foreach_get(name,values)
    return values


def read(obj):
    m = obj.data
    vertices = field(m.vertices,"co",3)
    keys = {} if not m.shape_keys else {k.name.replace("Flex_","Fist_"):field(k.data,"co",3)
                                       for k in m.shape_keys.key_blocks}
    return vertices,keys,field(m.polygons,"vertices",3,np.int32),field(m.uv_layers.active.data,"uv",2)


def signatures():
    result = {}
    for obj in fit["scene_parts"]():
        p,keys,indices,uv = read(obj)
        state = sha256()
        coord = sha256(p.tobytes())
        for a in keys.values():
            coord.update(a.tobytes())
        state.update(indices.tobytes()+uv.tobytes())
        state.update(repr((list(keys),list(obj.vertex_groups.keys()),list(obj.data.materials.keys()),
                           list(obj.matrix_world),[(g.group,g.weight) for v in obj.data.vertices for g in v.groups])).encode())
        if obj.data.shape_keys:
            state.update(repr([(c.data_path,c.driver.type,c.driver.variables[0].targets[0].data_path)
                               for c in obj.data.shape_keys.animation_data.drivers]).encode())
        result[obj.name] = state.hexdigest(),coord.hexdigest()
    return result


def build():
    assert not output.exists() and not (d/"transfer.json").exists()
    assert sha256(src.read_bytes()).hexdigest()==source_sha
    assert sha256(base["FILE"].read_bytes()).hexdigest()==base["SHA"]
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    new = {o.name:read(o) for o in fit["scene_parts"]()}
    assert len(new)==12 and all(k.startswith(("Digit_","QY_Palm_")) for k in new)
    bpy.ops.wm.open_mainfile(filepath=str(base["FILE"]),load_ui=False,use_scripts=False)
    original = signatures()
    for name,(p,shapes,idx,uv) in new.items():
        o = bpy.data.objects[name]
        _,existing,tri,old_uv = read(o)
        assert np.array_equal(idx,tri) and np.array_equal(uv,old_uv) and set(shapes)==set(existing),name
        o.data.vertices.foreach_set("co",p)
        for k,v in shapes.items():
            o.data.shape_keys.key_blocks[k].data.foreach_set("co",v)
        o.data.update()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(output),load_ui=False,use_scripts=False)
    result = fit["check"]()
    final = signatures()
    assert original.keys()==final.keys()
    for k,(s,h) in original.items():
        assert final[k][0]==s,k
        if k not in new:
            assert final[k][1]==h,k
        else:
            p,shapes,_,_ = read(bpy.data.objects[k])
            assert np.array_equal(p,new[k][0]) and all(np.array_equal(v,new[k][1][key]) for key,v in shapes.items())
    for i in range(21):
        fit["set_face"](i/20,0,0,i/20,i/20)
        for name in new:
            if name.startswith("Digit_"):
                o = bpy.data.objects[name]
                assert abs(o.data.shape_keys.key_blocks[1].value-i/20)<1.e-5
    result.update(base=base["SHA"],hand=source_sha,changed=sorted(new),unchanged=48,
                  sha256=sha256(output.read_bytes()).hexdigest())
    (d/"transfer.json").write_text(json.dumps(result,indent=2))
    print("HAND02 PASS",result["sha256"])


if __name__=="__main__":
    build()
