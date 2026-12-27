"""Read-only compatibility pass against an isolated copy of ENV-03, UE03."""
import json
import unreal as u


def check(root,mesh):
    spec = json.loads((root/"env_packages.json").read_text())
    assets = {}
    target = None
    for f in spec:
        key = "/Game/"+f.rsplit(".",1)[0]
        if key.endswith("/L_Moonlit"):
            level = key
            continue
        obj = u.EditorAssetLibrary.load_asset(key)
        assert obj,key
        assets[obj.get_name()] = obj.get_class().get_name()
        if obj.get_name()=="SM_TrainingTarget":
            target = obj
    assert len(assets)==30 and target
    bounds = target.get_bounding_box()
    extent = [list(v.to_tuple()) for v in (bounds.min,bounds.max)]
    world = u.EditorLoadingAndSavingUtils.load_map(level)
    assert world
    actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    targets = []
    seen = []
    for a in actors:
        comp = a.get_component_by_class(u.StaticMeshComponent)
        if comp and comp.get_editor_property("static_mesh"):
            seen.append(comp.get_editor_property("static_mesh").get_name())
        if comp and comp.get_editor_property("static_mesh")==target:
            targets.append(dict(position=list(a.get_actor_location().to_tuple()),scale=list(a.get_actor_scale3d().to_tuple())))
    assert not targets and set(seen)>={k for k in assets if k.startswith("SM_") and k!="SM_TrainingTarget"},seen
    dummy = u.StaticMeshComponent()
    dummy.set_static_mesh(target)
    assert dummy.get_material(0).get_name()=="M_TrainingTarget"
    assert abs(extent[0][2])<.05 and abs(extent[1][2]-160)<.05,extent
    mats = {str(s.get_editor_property("material_slot_name")):s.get_editor_property("material_interface").get_name()
            for s in mesh.materials}
    out = dict(level=level,actors=len(actors),assets=assets,training=targets,bounds_cm=extent,
               triangles=target.get_num_triangles(0) if hasattr(target,"get_num_triangles") else None,
               placed=seen,dynamic_target_material=dummy.get_material(0).get_name(),materials=mats)
    (root/"compat.json").write_text(json.dumps(out))
    u.log("TA10 COMPAT "+str(out))
