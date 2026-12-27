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
        out = work/("TrialB/Yield66" if yield66 else "TrialB/C3")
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
