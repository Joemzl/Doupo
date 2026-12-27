"""Run only the TA-10 experiment, in disposable directories below this checkout."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
WORK = BASE/"Saved/TA10"


def run(env, label, command, marker):
    log = WORK/(label+".log")
    with log.open("wb") as stream:
        job = subprocess.run(command,cwd=BASE,env=env,stdout=stream,stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    lines = log.read_text("utf8",errors="replace")
    if job.returncode or marker not in lines:
        raise RuntimeError(f"{label} failed ({job.returncode}), inspect {log}")
    print(marker,flush=True)
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender",required=True,type=Path)
    parser.add_argument("--ue",required=True,type=Path)
    parser.add_argument("--film", action="store_true", help="render the head proof with local ffmpeg")
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--head",action="store_true",help="prepared diagnostic head, no body mesh")
    variants.add_argument("--back-c2",action="store_true",help="d0610ba paired take.json")
    variants.add_argument("--back-c",action="store_true",help="30 clips, ground and JumpB, C guard + B settle")
    variants.add_argument("--back-b",action="store_true",help="3793d10 lower body + independent settle")
    args = parser.parse_args()
    if args.film and not args.head:
        parser.error("--film needs --head")
    take = "C2" if args.back_c2 else "C" if args.back_c else "B" if args.back_b else "A"
    if not args.blender.is_file() or not args.ue.is_file() or args.ue.name.lower()!="unrealeditor-cmd.exe":
        parser.error("supply Blender and UnrealEditor-Cmd executables")
    if WORK.resolve()!=WORK:
        raise RuntimeError("unexpected scratch location")
    WORK.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=WORK,prefix="job_") as temp:
        stage = Path(temp)/"QYTest"
        env = dict(os.environ,TA10_TAKE=take,TA10_STAGE=str(stage),TEMP=temp,TMP=temp,
                   BLENDER_USER_RESOURCES=str(Path(temp)/"bluser"),PYTHONDONTWRITEBYTECODE="1")
        blender = [args.blender.resolve(),"--background","--factory-startup","--offline-mode",
                   "--disable-autoexec","--python-exit-code","1","--threads","4","-P"]
        if args.head:
            suffix = "" if env.get("TA10_HEAD_EDIT","02")=="01" else "02"
            local = WORK/("HeadEdit"+suffix)/"HeadStudy.blend"
            if not local.exists():
                import shutil
                origin = BASE.parent/"ART-28/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01"
                if local.resolve()!=local:
                    raise RuntimeError("unsafe head scratch directory")
                local.parent.mkdir(exist_ok=True)
                shutil.copyfile(origin/("Edit"+suffix)/local.name,local)
            run(env,"head_prep",[*blender,HERE/"head_trial.py","--","prepare"],"HEAD PREP PASS")
            run(env,"head_stage",[*blender,HERE/"head_trial.py","--","export"],"TA10 HEAD FBX PASS")
        else:
            run(env,"stage",[*blender,HERE/"batch.py"],"TA10 BATCH PASS "+dict(A="23",B="24",C="30",C2="30")[take])
        ue = [args.ue.resolve(),stage/"QYTest.uproject","-run=pythonscript",
              "-script="+str(HERE/"ue_read.py"),"-nullrhi","-NoShaderCompile","-unattended",
              "-nosplash","-nosound","-NoAudio","-nop4","-NoLiveCoding","-NoCrashDialog",
              "-NoAnalytics","-NoZenAutoLaunch","-DDC-ForceMemoryCache","-ddc=noshared",
              "-stdout","-FullStdOutLogOutput","-NoLogTimes","-NoAssetRegistryCache",
              "-NoPythonSitePackages","-NoSharedDDC","-corelimit=4"]
        phases = {}
        for label in ("import","reload"):
            text = run(env,("head_" if args.head else "batch_")+label,ue,"TA10 "+label.upper()+" PASS")
            summary = re.search(r"Success - 0 error\(s\), (\d+) warning\(s\)",text)
            if not summary or not (stage/(label+".json")).exists():
                raise RuntimeError("missing commandlet evidence: "+label)
            phases[label] = dict(errors=0,warnings=int(summary.group(1)),
                bind_pose_rebuilt="Recreating bind pose succeeded" in text)
        if not args.head:
            run(env,"audit",[*blender,HERE/"readback.py"],"TA10 AUDIT PASS")
        report = json.loads((stage/("reload.json" if args.head else "audit.json")).read_text("utf8"))
        report["commandlet_nullrhi"] = phases
        if args.head:
            trial = WORK/("HeadTrial"+suffix)
            out = trial/"ue.json"
        else:
            out = WORK/dict(A="ue_audit.json",B="ue_back_b.json",C="ue_back_c.json",C2="ue_back_c2.json")[take]
        out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf8")
        if args.head:
            run(env,"rays",[*blender,HERE/"head_rays.py"],"RAYS DONE")
            if args.film:
                env["TA10_FRAMES"] = str(Path(temp)/"Frames")
                run(env,"hmovie",[*blender,HERE/"head_trial.py","--","movie"],"HEAD FILM PASS")
                frames = sorted((Path(temp)/"Frames").glob("*.png"))
                if [int(x.stem) for x in frames]!=list(range(1,378,2)):
                    raise RuntimeError("unexpected film cadence")
                manifest = Path(temp)/"frames.txt"
                manifest.write_text("".join(f"file 'Frames/{p.name}'\n" for p in frames),encoding="ascii")
                subprocess.run(["ffmpeg","-loglevel","error","-y","-r","30","-f","concat","-safe","1",
                                "-i",manifest,"-c:v","libx264","-threads","4","-crf","16",
                                "-pix_fmt","yuv420p",trial/"Eyes.mp4"],check=True,env=env,
                               creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    print("TA10 RUN PASS",out)


if __name__=="__main__":
    main()
