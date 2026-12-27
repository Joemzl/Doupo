"""Blender 5.3 background. Stage the approved QY_01 reference experiment only."""
from pathlib import Path
from hashlib import sha256
import json
import math
import os
import runpy
import bpy
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
WORK = BASE/"Saved/TA10"
OUT = Path(os.environ.get("TA10_STAGE",WORK/"QYTest")).resolve()
assert __debug__ and OUT.name=="QYTest" and OUT.is_relative_to(WORK)
Q = Path("SourceArt/Characters/XiaoYan/Teen/QingYi")
PROTO = BASE.parent/"WutanPrototype"/Q
ANI = BASE.parent/"ANIM-03"/Q/"Animation/ANIM03"
FIT = os.environ.get("TA10_FIT")=="1"
SK = "SK_QY_FitA" if FIT else "SK_XiaoYan_Teen_QingYi"
FPS = 60
api = runpy.run_path(str(HERE/"motion_check.py"))
sources = [
    (ANI/"QY_TA10_ANIM03.blend", "00ce5f2aeeedc6f017cab7239d47d175b84bde191cdb9ed25129c32104a944b6",
     "Dodge DodgeBack DodgeLeft DodgeRight Jump Land AirPunch1 AirPunch2 AirPunch3 AirPull AirBurst RunStart RunStop"),
    (PROTO/"Animation/V03/XiaoYan_Teen_QingYi_ANIM02_v03.blend",
     "99a0b22791eb6f7edb7bdd5c8e560eeb97d376d3f6482e2559336c2458c7db36", "Idle Run Punch1 Punch2 Punch3 Pull Burst"),
    (PROTO/"Animation/Travel/XiaoYan_Teen_QingYi_Travel.blend",
     "7389695f59ed79c9fc357307a2bbf99ff2d22467730f3bfbaefd285325518b60", "RunLeft RunRight RunBack")]
TAKE = os.environ.get("TA10_TAKE","A")
EXPECTED = {"A":23,"B":24,"C":30,"C2":30}[TAKE]
if TAKE in ("B","C","C2"):
    path,checksum,labels = sources[0]
    sources[0] = (path,checksum,labels.replace(" DodgeBack "," "))
    sources.append((ANI/"Back_B.blend",
                    "af150308d6be6773f4bb60c8a76275d72b7ce0757f5d40cc5af6ba21b13d03e6",
                    "DodgeBack DodgeBackSettle"))
if TAKE.startswith("C"):
    sources = [
        (ANI/"Ground_JumpB.blend","1173b2297ab824fec39b3eb70d17e35d1f8b6bd924d400230882bdac31a31258",
         "Idle Run RunLeft RunRight RunBack RunStart RunStop RunLeftStart RunLeftStop RunRightStart "
         "RunRightStop RunBackStart RunBackStop Punch1 Punch2 Punch3 Pull Burst Jump Land"),
        (*sources[0][:2],"Dodge DodgeLeft DodgeRight AirPunch1 AirPunch2 AirPunch3 AirPull AirBurst"),
        (*sources[-1][:2],"DodgeBackSettle"),
        (ANI/"Back_C.blend","992faca71537c6f1f9f49ff438dc95c4139fbfe9ab7986ed0f6c2a39bf775c61","DodgeBack")]
if TAKE=="C2":
    manifest = ANI/"take.json"
    plan = json.loads(manifest.read_text("utf8"))
    assert sha256(manifest.read_bytes().replace(b"\r\n",b"\n")).hexdigest()=="72a9ba95f587a8f8ddfc8a492a6090bc701613f4461abcb0a53d51b25ef2a584"
    assert plan["bones"]==22 and plan["fps"]==FPS and plan["frame_zero"]==1
    sources = sources[:2]
    sources.append((ANI/"Back_C2.blend", plan["sha256"]["Back_C2.blend"],
                    "DodgeBack DodgeBackSettle"))
SHORT = os.environ.get("TA10_SHORT")=="1"
if SHORT:
    assert FIT and TAKE=="C2"
    spec = json.loads((ANI/"shorttakes.json").read_text("utf8"))
    assert spec["mask"]=="spine_01+" and spec["blend_s"]==.085
    assert spec["ground_sha256"]==sources[0][1] and spec["rig"]==plan["rig"]
    assert spec["nodes_cm"]==[66,82,95,108,112]
    names = [f"Close{i}_{d:03}" for i in range(1,4) for d in spec["nodes_cm"]]
    assert set(spec["clips"])=={"A_QY_"+k for k in names}
    assert spec["sha256"]=="c26e4d18d4681e232a404fe0c4315a50097607626e2fdc2cf5764e63383f10ae"
    sources.append((ANI/"ShortStudy.blend",spec["sha256"]," ".join(names)))
    EXPECTED = 45
    for name,v in spec["clips"].items():
        base = v["base"]
        assert base=="A_QY_Punch"+name[10] and int(name[-3:])==v["d_cm"]
        plan["clips"][name] = dict(file="ShortStudy.blend",duration_s=v["duration_s"],samples=v["samples"],
                                    last_frame=1+v["duration_s"]*FPS,contact_s=v["hit_s"])
    plan["sha256"]["ShortStudy.blend"] = spec["sha256"]
ARC = os.environ.get("TA10_ARC")=="1"
if ARC:
    assert SHORT
    manifest = ANI/"Arc/fixed.json"
    fixed = json.loads(manifest.read_bytes())
    assert fixed["rig"]==plan["rig"] and fixed["nodes_cm"]==[66,79,82,92,95,105,106,107,108]
    names = [f"Arc{i}_{d:03}" for i in range(1,4) for d in fixed["nodes_cm"]]
    assert set(fixed["clips"])=={"A_QY_"+k for k in names}
    assert fixed["sha256"]["Fixed.blend"]=="b0ac6e67a6028cbd3194d93e6b4fd0aec5456462c39e49e212d3929776bdfe1a"
    sources.append((manifest.parent/"Fixed.blend",fixed["sha256"]["Fixed.blend"]," ".join(names)))
    EXPECTED = 72
    for k,s in fixed["clips"].items():
        i = s["punch"]
        assert k==f"A_QY_Arc{i}_{s['node_cm']:03}" and i in (1,2,3)
        assert s["duration_s"]==(.62,.62,.88)[i-1] and s["samples"]==(38,38,54)[i-1]
        assert s["contact_s"]==(.22,.20,.32)[i-1]
        assert abs(s["ue_hit_s"]-s["contact_s"]/s["duration_s"]*(s["samples"]-1)/FPS)<1e-7
        plan["clips"][k] = dict(s,last_frame=1+s["duration_s"]*FPS)
    plan["sha256"].update(fixed["sha256"])
model = PROTO/"Model/V04/XiaoYan_Teen_QingYi_v04.blend"
exporter = PROTO/"Rig/export.py"
hands = PROTO/"Animation/hands.py"


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def script_id(p):
    return sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def save(obj, name, mesh=None, *, tangents=False):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if mesh:
        mesh.select_set(True)
    result = bpy.ops.export_scene.fbx(filepath=str(OUT/(name+".fbx")), use_selection=True,
        object_types={'ARMATURE','MESH'}, axis_forward='-Y',axis_up='Z',add_leaf_bones=False,
        bake_anim=mesh is None,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,
        bake_anim_step=1,bake_anim_simplify_factor=0,bake_anim_force_startend_keying=True,
        use_custom_props=False,use_mesh_modifiers=False,use_triangles=True,mesh_smooth_type="FACE",
        colors_type="SRGB",prioritize_active_color=True,use_tspace=tangents)
    assert result=={'FINISHED'}, name


def bake(rig,action):
    scene = bpy.context.scene
    seconds = action["duration_s"]
    n = round(seconds*FPS)
    scene.frame_start,scene.frame_end = 1,n+1
    ad = rig.animation_data_create()
    for p in rig.pose.bones:
        p.matrix_basis = Matrix.Identity(4)
    ad.action = action
    ad.action_slot = action.slots[0]
    frames = []
    for j in range(n+1):
        f = 1+j*seconds*FPS/n
        scene.frame_set(int(f), subframe=f%1)
        assert rig.pose.bones["root"].matrix_basis.is_identity
        frames.append({p.name:(p.rotation_quaternion.copy(),p.location*100) for p in rig.pose.bones})
    ad.action = bpy.data.actions.new("Bake_"+action.name)
    for j,row in enumerate(frames,1):
        for key,(q,v) in row.items():
            p = rig.pose.bones[key]
            p.rotation_quaternion,p.location = q,v
            p.keyframe_insert("rotation_quaternion",frame=j)
            p.keyframe_insert("location",frame=j)
    nodes = []
    for j in range(n+1):
        scene.frame_set(j+1)
        nodes.append({p.name:[p.head.x,-p.head.y,p.head.z] for p in rig.pose.bones})
    scene.frame_set(1)
    save(rig,action.name)
    return dict(seconds=seconds,steps=n,contact=action.get("contact_s",-1),poses=nodes)


def main():
    assert not OUT.exists(), "use a fresh sandbox"
    assert not OUT.is_symlink() and OUT.resolve()==OUT
    assert digest(api["FILE"]) == "477d83b3450b896a8e63bf945ae1a471404f9b526f7db3edf7154f44cf70e8c4"
    if FIT:
        assert TAKE=="C2"
        fit = runpy.run_path(str(HERE/"fit_mesh.py"))
        inputs = {fit["FILE"].name:fit["SHA"],api["FILE"].name:digest(api["FILE"])}
    else:
        assert digest(model) == "b117d8270ed3c8e40958743429cfa801ea26031422a24c30575f8240ab52dfaf"
        assert script_id(exporter) == "fba4e889fdf1586b3bc612c46e3b7b89a9118daf4a630c17a281ea32744b0f92" and script_id(hands) == "915e64f6d204acaa70a078667ac03db204566761d4cc7357cf8065b3240165e0"
        assert script_id(PROTO/"Rig/rig.py")==script_id(api["api"]["DIR"]/"rig.py")
        inputs = {model.name:digest(model),api["FILE"].name:digest(api["FILE"])}
    owners = {"A_QY_"+k:path.name for path,_,labels in sources for k in labels.split()}
    assert len(owners)==sum(len(labels.split()) for _,_,labels in sources)==EXPECTED
    for path,expected,labels in sources:
        assert digest(path)==expected, path
        checked = api["check"](path)
        assert all("A_QY_"+k in checked["actions"] for k in labels.split())
        inputs[path.name] = expected
    if TAKE.startswith("C2"):
        assert plan["rig"]==inputs[api["FILE"].name]
        assert set(owners)==set(plan["clips"])
        for k,v in plan["clips"].items():
            assert owners[k]==v["file"] and inputs[owners[k]]==plan["sha256"][owners[k]]
    OUT.mkdir(parents=True,exist_ok=True)
    if FIT:
        rig,mesh,info = fit["assemble"](OUT)
        scene = bpy.context.scene
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.fps = FPS
        rig = runpy.run_path(str(HERE/"trial.py"))["load_rig"]()
        # Only reuse the pinned prototype assembly in memory. Point its sidecar at our scratch project.
        assemble = runpy.run_path(str(exporter))["assemble"]
        assemble.__globals__["OUT"] = OUT
        mesh,info = assemble(model,rig)
    turn = Matrix.Rotation(math.pi/2,4,'Z') @ Matrix.Scale(100,4)
    rig.data.transform(turn)
    mesh.data.transform(turn,shape_keys=True)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.object.mode_set(mode='OBJECT')
    scene.unit_settings.scale_length = .01
    bpy.context.view_layer.update()
    rest = {p.name:[p.head.x,-p.head.y,p.head.z] for p in rig.pose.bones}
    parents = {b.name:b.parent.name if b.parent else None for b in rig.data.bones}
    save(rig,SK,mesh)
    clips = {}
    for path,_,labels in sources:
        names = ["A_QY_"+s for s in labels.split()]
        with bpy.data.libraries.load(str(path),link=False) as (_,lib):
            lib.actions = names[:]
        for a in lib.actions:
            assert a.name in names and a.name not in clips
            clips[a.name] = bake(rig,a)
            if TAKE.startswith("C2"):
                v = plan["clips"][a.name]
                assert abs(a["duration_s"]-v["duration_s"])<1.e-6 and len(clips[a.name]["poses"])==v["samples"]
                assert abs(1+a["duration_s"]*FPS-v["last_frame"])<.001
                if a.name.startswith(("A_QY_Close","A_QY_Arc")) and clips[a.name]["contact"]<0:
                    clips[a.name]["contact"] = v["contact_s"]
                assert abs(clips[a.name]["contact"]-v["contact_s"])<1.e-6
    assert len(clips)==EXPECTED and set(clips)==set(owners)
    info.update(take=TAKE,owners=owners,inputs=inputs,rest=rest,parents=parents,clips=clips,
                fbx={k:digest(OUT/(k+".fbx")) for k in [SK,*clips]})
    if SHORT:
        import shutil
        src = fit["FILE"].parent/"UE"
        info["existing"] = json.loads((src/("ue_short.json" if ARC else "ue_fit.json")).read_text("utf8"))["packages"]
        assert len(info["existing"])==(52 if ARC else 37)
        target = OUT/"Content"/fit["DEST"]
        target.mkdir(parents=True)
        for k,h in info["existing"].items():
            path = src/"Content"/fit["DEST"]/(k+".uasset")
            assert digest(path)==h
            shutil.copyfile(path,target/path.name)
    (OUT/"reference.json").write_text(json.dumps(info,allow_nan=False),encoding="utf8")
    for d in ("Content","Config"):
        (OUT/d).mkdir(exist_ok=True)
    plugins = [dict(Name=n,Enabled=True) for n in ("PythonScriptPlugin","EditorScriptingUtilities")]
    (OUT/"QYTest.uproject").write_text(json.dumps(dict(FileVersion=3,EngineAssociation="5.8",Plugins=plugins)),encoding="utf8")
    print("TA10 BATCH PASS",len(clips))


if __name__=="__main__":
    main()
