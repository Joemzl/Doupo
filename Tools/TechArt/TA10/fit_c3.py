"""ReviewC3: use the FitA skeleton, put only three new sequences in Trials/FitB_v01."""
import os, json, runpy, sys, math, shutil, re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
base = here.parents[2]
work = base/"Saved/TA10"
qy = Path("SourceArt/Characters/XiaoYan/Teen/QingYi")
src = base.parent/"ANIM-03"/qy/"Animation/ANIM03/Arc/ReviewC3.blend"
rigdir = base/qy/"Rig/TA10"
dest = "Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v01"
old = dest.replace("FitB_v01","FitA_v01")
sha = "6ea734e98ddaa883ae0252d5dcea6330c7a769dfb2df6286a85e2a9496ba75fc"
names = {"StudyBack":("DodgeBack",.28,17),"StudySettle":("DodgeBackSettle",.2,12),"StudyJump":("Jump",.55,33)}


yield66 = "--yield66" in sys.argv or os.getenv("TA10_YIELD66")=="1"
if yield66:
    src = src.with_name("Yield.blend")
    sha = "98cff7dad5f1cf47f662ae24c8375713e7ba43bde7e20cc01fe9474aca54160a"
    names = {f"Yield{i}_066":(f"Arc{i}_066",.88 if i==3 else .62,53 if i==3 else 37) for i in (1,2,3)}



arm = os.getenv("TA10_ARM","")
if arm:
    assert not yield66 and arm in ("16","18")
    src = src.with_name("CloseArm.blend" if arm=="16" else "Swing.blend")
    sha = ("03367a3d05ce61f60170ee7bc1787cec602b18faa885e4241d879ac985e90d73" if arm=="16" else
           "fd530e1976ada4fac03fb51e0cf7e85d471cb54241f7a124a6256bfab1316a6a")
    names = {n+("CloseArm" if arm=="16" else "Clear"):(n,d,i) for n,d,i in (("RunStart",.2,12),("Run",.6,36))}

circle = os.getenv("TA10_CIRCLE")=="1"
if circle:
    assert not arm and not yield66
    src = src.with_name("Circle.blend")
    sha = "7a5ddd6247b23b5fd130b4b76d39752ef23529254265389b729e25360d2dff86"
    names = {f"Circle{s}{r:03}":(f"Circle{s}{r:03}",d,n)
             for s in "LR" for r,d,n in ((66,.5,30),(108,.4,24))}

turn_test = os.getenv("TA10_TURN")=="1"
tilt = turn_test or os.getenv("TA10_TILT")=="1"
if tilt:
    assert not arm and not yield66 and not circle
    probe = "TurnProbe" if turn_test else "NeckProbe"
    names = {probe:(probe,1.6,96)}

hem = os.getenv("TA10_HEM","")
if hem:
    assert hem in ("12","14") and not (arm or yield66 or circle or tilt)
    src = src.with_name("Hem04Arm.blend" if hem=="14" else "Hem04Twelve.blend")
    sha = ("c6f807ff245043596e3cf2ddcc9004e08959a596129fd3615a682f65792cee7e" if hem=="14" else
           "2f91352af6338f8806ad90cd3e81076b90b5a7af76cdf23c0f9343e088304b48")
    names = {"RunHem04":("Run",.6,36),"RunStopHem04":("RunStop",.2,12)}
    dest = dest.replace("FitB_v01","FitB_v02")

pass_test = os.getenv("TA10_PASS")=="1"
side_test = os.getenv("TA10_SIDE")=="1" or pass_test
if side_test:
    assert not (arm or yield66 or circle or tilt or hem)
    src = src.with_name("FreeSide.blend")
    sha = "39bd0f13c73a2689481811efb7ba79a1bdf4024b85a6162b532531678ee64ad1"
    names = {"FreeSide"+s:("FreeSide"+s,.4,24) for s in "LR"}
    dest = dest.replace("FitB_v01","FitB_v02")

if pass_test:
    src=src.with_name("PassSide.blend")
    sha="b167f87ceb2938a466dfd5cfc40d13f4c701e1609c4480c5fbbc64f33773c21a"
    names={"PassSide"+s:("PassSide"+s,.4,24) for s in "LR"}
    dest=dest.replace("FitB_v02","FitB_v03")

def neck_probe(rig):
    # Unsaved calibration sweep on the approved armature. Not a gameplay clip.
    from mathutils import Quaternion,Vector
    p = rig.pose.bones["head"]
    axis = p.bone.matrix_local.to_quaternion().inverted() @ Vector((1,0,0))
    for i in range(97):
        q = 16*math.sin(math.pi*i/48)
        p.rotation_mode = "QUATERNION"
        p.rotation_quaternion = Quaternion(axis,math.radians(-q))
        if turn_test:
            axis_z = p.bone.matrix_local.to_quaternion().inverted() @ Vector((0,0,1))
            yaw = math.radians(45)*math.sin(math.pi*i/48)
            pitch = math.radians(-18)*math.sin(math.pi*i/24+.8)
            p.rotation_quaternion = Quaternion(axis_z,yaw) @ Quaternion(axis,pitch)
        p.keyframe_insert("rotation_quaternion",frame=i+1)
    action = rig.animation_data.action
    action.name = "A_QY_"+probe
    action["duration_s"] = 1.6
    rig.animation_data_clear()

def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def stage():
    import bpy
    from mathutils import Matrix
    api = runpy.run_path(str(here/"batch.py"))
    root = api["OUT"]
    assert not root.exists() and digest(src)==sha
    api["api"]["check"](src)
    rig = bpy.data.objects["Armature"]
    rig.animation_data_clear()
    assert len(rig.data.bones)==22
    for p in rig.pose.bones:
        p.matrix_basis = Matrix.Identity(4)
    if tilt:
        neck_probe(rig)
    rig.data.transform(Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Scale(100,4))
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.unit_settings.scale_length = .01
    bpy.context.view_layer.update()
    root.mkdir()
    clips = {}
    for label,(name,d,n) in names.items():
        a = bpy.data.actions["A_QY_"+label]
        a.name = "A_QY_"+name
        assert abs(a["duration_s"]-d)<1e-6
        spec = api["bake"](rig,a)
        assert spec["steps"]==n
        if yield66:
            spec["contact"] = (.22,.20,.32)[int(label[5])-1]
        clips[a.name] = spec
    oldproof = json.loads((rigdir/"UE/ue_short.json").read_bytes())
    rootold = root/"Content"/old
    rootold.mkdir(parents=True)
    for k in ("SK_QY_FitA_Skeleton",):
        path = rigdir/"UE/Content"/old/(k+".uasset")
        assert digest(path)==oldproof["packages"][k]
        shutil.copyfile(path,rootold/path.name)
    info = dict(destination=dest,take="C2",clips=clips,bones=oldproof["bones"],source=sha,
                skeleton=oldproof["packages"]["SK_QY_FitA_Skeleton"])
    (root/"reference.json").write_text(json.dumps(info))
    (root/"Config").mkdir()
    plugins = [dict(Name=n,Enabled=True) for n in ("PythonScriptPlugin","EditorScriptingUtilities")]
    (root/"QYTest.uproject").write_text(json.dumps(dict(FileVersion=3,EngineAssociation="5.8",Plugins=plugins)))
    print("C3 STAGE PASS")


def engine():
    import unreal as u
    api = runpy.run_path(str(here/"ue_read.py"),run_name="ta_c3")
    root = api["ROOT"]
    info = api["ref"]
    assert info["source"]==sha and info["destination"]==dest
    lib = api["lib"]
    skel = lib.load_asset("/Game/"+old+"/SK_QY_FitA_Skeleton")
    assert skel
    api["load_fbx"].__globals__["DEST"] = "/Game/"+dest+"/"
    cold = (root/"import.json").exists()
    results = {}
    samples = {}
    packages = {}
    for k,spec in info["clips"].items():
        a = lib.load_asset("/Game/"+dest+"/"+k) if cold else api["load_fbx"](k,skel)
        assert a.get_editor_property("skeleton")==skel
        results[k] = dict(raw=api["sample"](a,spec,info["bones"],u.AnimDataEvalType.RAW,None))
        if cold:
            results[k]["compressed"] = api["sample"](a,spec,info["bones"],u.AnimDataEvalType.COMPRESSED,samples)
        else:
            assert lib.save_loaded_asset(a,only_if_is_dirty=False)
        packages[k] = digest(root/"Content"/dest/(k+".uasset"))
    assert digest(root/"Content"/old/"SK_QY_FitA_Skeleton.uasset")==info["skeleton"]
    if cold:
        assert packages==json.loads((root/"import.json").read_bytes())["packages"]
        (root/"c3poses.json").write_text(json.dumps(samples,allow_nan=False))
    report = dict(engine=u.SystemLibrary.get_engine_version(),source=sha,packages=packages,clips=results,
                  skeleton=info["skeleton"],destination=dest)
    (root/("reload.json" if cold else "import.json")).write_text(json.dumps(report,indent=2))
    print("C3 ENGINE PASS")
    u.log("C3 ENGINE PASS")


def execute():
    run = runpy.run_path(str(here/"run_batch.py"))["run"]
    bl,ue = [Path(s) for s in sys.argv[-2:]]
    assert bl.name.lower()=="blender.exe" and ue.name.lower()=="unrealeditor-cmd.exe"
    assert work.resolve()==work and Path.cwd()==base and base.name=="TA-10"
    with TemporaryDirectory(dir=work,prefix="move_") as temp:
        root = Path(temp)/"QYTest"
        env = dict(os.environ,TA10_YIELD66=str(int(yield66)),TA10_TAKE="C2",TA10_STAGE=str(root),TA10_ARC="0",TA10_SHORT="0",
                   TMP=temp,TEMP=temp,BLENDER_USER_RESOURCES=str(Path(temp)/"bluser"),PYTHONDONTWRITEBYTECODE="1")
        run(dict(env,TA10_REVIEW="stage"),"c3_stage",[bl,"--background","--factory-startup","--offline-mode",
            "--disable-autoexec","--python-exit-code","1","--threads","4","-P",Path(__file__).resolve()],"C3 STAGE PASS")
        counts = {}
        for label in ("import","reload"):
            log = run(dict(env,TA10_REVIEW="engine"),"c3_"+label,[ue,root/"QYTest.uproject","-run=pythonscript",
                "-script="+str(Path(__file__).resolve()),"-nullrhi","-NoShaderCompile","-unattended","-nosplash",
                "-nosound","-NoAudio","-nop4","-NoLiveCoding","-NoCrashDialog","-NoAnalytics","-NoZenAutoLaunch",
                "-DDC-ForceMemoryCache","-ddc=noshared","-stdout","-FullStdOutLogOutput","-NoLogTimes",
                "-NoAssetRegistryCache","-NoPythonSitePackages","-NoSharedDDC","-corelimit=4"],"C3 ENGINE PASS")
            counts[label] = int(re.search(r"Success - 0 error\(s\), (\d+) warning",log).group(1))
        report = json.loads((root/"reload.json").read_bytes())
        report["warnings"] = counts
        out = work/("BWear/Pass" if pass_test else "BWear/Side" if side_test else "BWear/Hem"+hem if hem else "BWear/Turn" if turn_test else "BWear/Tilt" if tilt else "BWear/Circle" if circle else "BWear/Arm"+arm if arm else "TrialB/Yield66" if yield66 else "TrialB/C3")
        out.mkdir(parents=True,exist_ok=True)
        shutil.copytree(root/"Content"/dest,out/dest)
        shutil.copyfile(root/"c3poses.json",out/"c3poses.json")
        (out/"c3.json").write_text(json.dumps(report,indent=2))
        print("C3 PASS",counts)


if os.getenv("TA10_REVIEW")=="engine":
    engine()
elif os.getenv("TA10_REVIEW")=="stage":
    stage()
elif __name__=="__main__":
    execute()
