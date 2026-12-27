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
    parser.add_argument("--back-b",action="store_true",help="3793d10 lower body + independent settle")
    args = parser.parse_args()
    if not args.blender.is_file() or not args.ue.is_file() or args.ue.name.lower()!="unrealeditor-cmd.exe":
        parser.error("supply Blender and UnrealEditor-Cmd executables")
    if WORK.resolve()!=WORK:
        raise RuntimeError("unexpected scratch location")
    WORK.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=WORK,prefix="job_") as temp:
        stage = Path(temp)/"QYTest"
        env = dict(os.environ,TA10_TAKE="B" if args.back_b else "A",TA10_STAGE=str(stage),TEMP=temp,TMP=temp,
                   BLENDER_USER_RESOURCES=str(Path(temp)/"bluser"),PYTHONDONTWRITEBYTECODE="1")
        blender = [args.blender.resolve(),"--background","--factory-startup","--offline-mode",
                   "--disable-autoexec","--python-exit-code","1","--threads","4","-P"]
        run(env,"stage",[*blender,HERE/"batch.py"],"TA10 BATCH PASS 24" if args.back_b else "TA10 BATCH PASS 23")
        ue = [args.ue.resolve(),stage/"QYTest.uproject","-run=pythonscript",
              "-script="+str(HERE/"ue_read.py"),"-nullrhi","-NoShaderCompile","-unattended",
              "-nosplash","-nosound","-NoAudio","-nop4","-NoLiveCoding","-NoCrashDialog",
              "-NoAnalytics","-NoZenAutoLaunch","-DDC-ForceMemoryCache","-ddc=noshared",
              "-stdout","-FullStdOutLogOutput","-NoLogTimes","-NoAssetRegistryCache",
              "-NoPythonSitePackages","-NoSharedDDC","-corelimit=4"]
        phases = {}
        for label in ("import","reload"):
            text = run(env,"batch_"+label,ue,"TA10 "+label.upper()+" PASS")
            summary = re.search(r"Success - 0 error\(s\), (\d+) warning\(s\)",text)
            if not summary or not (stage/(label+".json")).exists():
                raise RuntimeError("missing commandlet evidence: "+label)
            phases[label] = dict(errors=0,warnings=int(summary.group(1)),
                bind_pose_rebuilt="Recreating bind pose succeeded" in text)
        run(env,"audit",[*blender,HERE/"readback.py"],"TA10 AUDIT PASS")
        report = json.loads((stage/"audit.json").read_text("utf8"))
        report["commandlet_nullrhi"] = phases
        out = WORK/("ue_back_b.json" if args.back_b else "ue_audit.json")
        out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print("TA10 RUN PASS",out)


if __name__=="__main__":
    main()
