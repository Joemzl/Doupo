"""QA-02 | Read only CL-12 Verify.ps1 batch outputs, including -Render and -Movies.
python -X utf8 -B Tools/QA/M1/batch.py <batch-dir> --build <full Git hash>
Needs ffprobe, NumPy and OpenCV. Exit 0 = technical samples consistent, NOT M1 acceptance.
Frame numbers are zero-based per run. Media probes verify logged cues, never speaker output.
"""
import argparse
import math
from pathlib import Path
import re
import subprocess

import cv2
import numpy as np

import audit as qa
from audit import close, one, point, require, vector

# ACTUAL CL-12 shapes. Re-evaluate when new routes ship. No writes, no review.json trust.
RUNS = {"Replay-30":30,"Replay-60":60,"Movie-30":30,"Movie-60":60,
        "Motion-30":30,"Motion-60":60,"Court-45":30,"Court-90":30,
        "Small":30,"NoFX":60,"Profile":60}
COURT = (1229,1258,1289,1318,1349,1378)
STILLS = {
    "Small": (15,66,78,87,104,125,145,168,172,175,189,213,234,269,275,280,290,435),
    "NoFX": (30,131,156,174,208,250,290,336,344,350,377,426,468,537,550,559,579,870)
}
IMPACTS = {"Punch1":(3,"Tap"),"Punch2":(3,"Hook"),"Punch3":(3,"Strike"),
           "Pull":(4,"Catch"),"Burst":(2,"Burst")}


def rules(raw, build, english, retry=False, entry=False, *, hill_court=False):
    tags = qa.read_log(raw)
    require(("-language=en" in one(tags["engine"],"启动参数")) == english, "语言组错号")
    qa.check_rules(raw, court=True, build=build, retry=retry, entry=entry)
    if retry:
        retry_summary(raw)
    starts = re.findall(r"Test Started\. Name=\{(\w+)\} Path=\{(Doupo\.[^}]+)\}",raw)
    ends = re.findall(r"Test Completed\. Result=\{Success\} Name=\{(\w+)\} Path=\{(Doupo\.[^}]+)\}",raw)
    # check_rules 已逐项核基础九项，另核 Media 和集成后的三项。
    extra = ("CloseOrbit","Contact","HillCourtConfig") if hill_court else ()
    require(starts==ends and len(ends)==10+len(extra)
            and all(ends.count((k,"Doupo.M1."+k))==1 for k in extra),
            f"{10+len(extra)} 项自动化起止名称或数量不符")
    media = re.findall(r"Test Completed\. Result=\{(\w+)\} Name=\{Media\} Path=\{Doupo.M1.Media\}",raw)
    require(media==["Success"], "Media 缺失或重复")
    require(raw.count("M1Limits pull=19/20 burst=29/30 cap=100 afterMiss=140.00 missRecovery=4/130")==1,
            "B7 资源边界摘要缺失")
    recovery = one(re.findall(r"M1Recovery rates=30,60,120 samples=(\d+) hits=(\d+) resets=(\d+)",raw),"Recovery")
    require(int(recovery[0])==36000 and int(recovery[1])>=20 and int(recovery[2])>=10, "恢复压力测试缺失")
    # Signed distance to C's edge (60,-355) -> (-33,-305) after +Y40.
    seam = qa.telemetry(raw,"M1Seam")
    for f,row in zip(range(5513,5517),seam,strict=True):
        require((int(row["seed"]),int(row["frame"]),row["lock"])==(317,f,"1"),"中岩回归错号")
        x,y = point(row["p"])
        gap = (50*(x-60)+93*(y+355))/math.hypot(50,93)-40
        close(row["gap"],gap,.0001)
        require(gap>=-.001,"胶囊侵入中岩")
    first = raw.index("Sending RunTest CombatRules")
    faults = [m.start() for m in re.finditer(r"Log\w+: Error:",raw)]
    require(all(i<first and raw[i:].startswith("LogAutomationTest: Error: Condition failed")
                for i in faults) and len(faults) in ((0,) if english else (0,13)), "引擎或测试中存在错误")
    print("另核 Media、B7、Recovery 与中岩 5513–5516。项目测试前 Condition failed",len(faults),
          "条，空工程对照见 VFX03/StartupCheck.md" if faults else "条")
    return [r["run"].lower() for r in tags["Run"]]


def ledger(tags, *, trial=False):
    """Resolve costs and hit gains after subtracting the explicit passive component."""
    balance = None
    for e in tags["Event"]:
        kind, action = e["event"],e["action"]
        if kind=="Reset":
            balance = 50
        elif kind=="Start":
            balance -= {"Pull":20,"Burst":30}.get(action,0)
        elif kind=="Hit":
            balance += {"Punch1":8,"Punch2":10,"Punch3":14}.get(action,0)
        close(e["qi"]-float(e["regen"]),balance)
        close(e["regen"],3*e["t"],.002)
    if tags["Motion"]:
        return
    # C2 starts 130 cm away. The 140 cm B1 test is a separate fixture.
    punches = [e for e in tags["Event"] if e["action"].startswith("Punch")]
    for i,(start,hit) in enumerate(zip(punches[::2],punches[1::2],strict=True)):
        close(hit["d"],max(108 if trial else 66,start["d"]-(32,26,42)[i]))
        require(start["target"]==hit["target"],"拳推移木桩")
    for e in tags["Event"]:
        if e["event"]=="Arrive":
            target = (0,(138 if trial else 96) if e["round"]==1 else 130)
            close(math.dist(point(e["target"]),target),0)
        if e["event"]=="Hit" and e["action"]=="Burst":
            close(e["d"],170)
    for r in (1,3,4,5):
        ev = [e for e in tags["Event"] if e["round"]==r]
        arrive = one([e for e in ev if e["event"]=="Arrive"],"到位")
        burst = one([e for e in ev if e["event"]=="Start" and e["action"]=="Burst"],"起崩")
        close(burst["t"]-arrive["t"],.10,.00001)
        close(burst["real"]-arrive["real"],.1475,.00001)
        press = one([s for s in tags["Sample"] if int(s["round"])==r and s["keys"][4]==7],"按 2")
        age = burst["real"]-float(tags["Sample"][press["frame"]-1]["real"])
        require(0<age<=.400001,"B5 未见有效提前输入")


def feedback(raw, tags, label):
    lines = raw.splitlines()
    events = tags["Event"]
    assets = one(tags["Assets"],"M1Assets")
    fx = re.findall(r"M1FX frame=(\d+) round=(\d+) id=(\d+) index=(\d+) active=(\d+)",raw)
    states = re.findall(r"M1FXState frame=(\d+) mask=(\d+) line=(\d+) wave=(\d+)",raw)
    enabled = label!="NoFX"
    rendered = int(tags["Timing"][0]["rendered"])
    require([int(assets[k]) for k in ("effects","line","wave")]==([6,1,1] if enabled else [0,0,0]),"特效集错误")
    if not enabled:
        require("M1FX" not in raw,"关闭特效后仍有事件")
        return
    if rendered:
        names = re.findall(r"M1FX ready=1 name=NS_(\w+)",raw)
        require(sorted(names)==sorted("Qi Pull Impact Punch Palm Step".split()),"六套特效未就绪")
    audio = label.startswith(("Movie","Court","Hits")) or label=="Small"
    if audio:
        require(raw.count("M1Audio clips=13 ambient=1")==1,"音频探针未就绪")
    require(len(states)==len(tags["Sample"]), "缺帧状态")
    expected = []
    sounds = []
    by_frame = {}
    for d,e in zip(tags["Detail"],events,strict=True):
        kind,action,f = e["event"],e["action"],e["frame"]
        by_frame.setdefault(f,[]).append(kind)
        index = cue = None
        if kind=="Hit":
            index,cue = IMPACTS[action]
        elif kind=="Chain":
            cue = "Complete"
        elif kind=="Start" and action=="Pull":
            index = 0
        elif kind=="PullStart":
            index = 1
        elif kind in ("Jump","Land") or (kind in ("DodgePush","DodgePlant") and
                                           point(tags["Sample"][f]["axis"])[1]>.999):
            index = 5
        if index is not None:
            expected.append((f,e["round"],e["id"],index,rendered))
            require(int(states[f][1]) & (1<<index),f"f{f} 触发位未置位")
        if audio and cue:
            sounds.append(cue)
            chunk = "\n".join(lines[d["_line"]:e["_line"]-1])
            require(chunk.count(f"M1Audio cue={cue} ")==1,f"f{f} {cue} 未随事件发出")
    require([tuple(map(int,r)) for r in fx]==expected,"特效帧、轮、动作、类别或启用状态错误")
    if audio:
        require(re.findall(r"M1Audio cue=(Tap|Hook|Strike|Catch|Burst|Complete) ",raw)==sounds,
                "重复或漏发打击音")
    pulling = False
    for i,row in enumerate(states):
        f,mask,line,wave = map(int,row)
        require(f==i and line==int(bool(mask&64)) and wave==int(bool(mask&128)), f"f{i} 特效状态错")
        for kind in by_frame.get(i,[]):
            if kind=="PullStart":
                pulling = True
            if kind in ("Reset","Arrive","Blocked","Miss"):
                pulling = False
            if kind in ("Reset","Blocked"):
                require(mask==0, f"f{i} 残留特效")
            if kind=="Miss":
                require(not mask & 28, f"f{i} 挥空仍有命中效果")
        require(line==int(pulling),f"f{i} 牵引断线或残留")
    require(not pulling,"未结束牵引")


def camera(tags, f, shoulder):
    s = tags["Sample"][f]
    i = COURT.index(f)
    d = (550,220,170)[i//2]
    require(int(s["lock"])==i%2,"锁定机位错误")
    x,y,z = vector(s["p"],3)
    tx,ty = point(s["target"])
    close(y-ty,d)
    ex,ey,ez = vector(s["eye"],3)
    close(ex,shoulder)
    close(s["yaw"],-90)
    close(s["pitch"],-14)
    arm = float(s["arm"])
    close(arm,580 if i%2 else 480,1.1 if i%2 else .002)
    pitch = math.radians(float(s["pitch"]))
    close(ey-y,arm*math.cos(pitch))
    close(ez-z,170-arm*math.sin(pitch))
    def project(px,py,pz):
        depth = (ey-py)*math.cos(pitch)+(pz-ez)*math.sin(pitch)
        require(depth>8,"进入近裁面")
        return 960+(px-ex)*960/math.tan(math.radians(34))/depth
    return round(project(tx,ty,104)-project(x,y,z+174),2)


def inspect_images(root, label, tags):
    court = label.startswith("Court")
    ids = COURT if court else STILLS[label]
    folder = root/label
    require(sorted(p.name for p in folder.glob("*.png"))==[f"M1_{f:05}.png" for f in ids], "截图缺失或错号")
    width = 1920 if court else (960 if label=="Small" else 1280)
    delta = []
    for f in ids:
        image = cv2.imread(str(folder/f"M1_{f:05}.png"))
        require(image is not None and image.shape[:2]==(width*9//16,width) and image.std()>1,
                f"f{f} 截图损坏或无内容")
        if court:
            delta.append(camera(tags,f,int(label.split("-")[1])))
    if court:
        print(label,"550/220/170 自由、锁定，发尖与绳心横差估计 px",delta)


def decode(path,n,*,bindings=None):
    if bindings is not None:
        require(path.name==f"Realtime-{bindings['hz']}-{bindings['run']}.mp4" and n==bindings["frames"]
                and qa.hash_file(path)==bindings["mp4SHA256"],"待解码影片不属于此场")
    video = cv2.VideoCapture(str(path))
    previous = None
    count = 0
    try:
        while True:
            ok,frame = video.read()
            if not ok:
                break
            if bindings is not None:
                require(frame.shape[:2]==(bindings["height"],bindings["width"]),f"f{count} 成片尺寸错误")
            require(frame.std()>1 and not np.array_equal(frame,previous), f"f{count} 近纯色或逐像素重复，须查片")
            previous = frame
            count += 1
    finally:
        video.release()
    require(count==n,"解码不完整")


def run(root,label,fps,build):
    path = root/(label+".log")
    raw = path.read_text(encoding="utf-8-sig")
    tags = qa.read_log(raw)
    qa.verify_run(tags,build,fps)
    qa.verify_identity(tags,build)
    motion = label.startswith(("Court","Motion"))
    rendered = not label.startswith(("Motion","Replay"))
    capture = rendered and label!="Profile"
    movie = label.startswith("Movie")
    run = tags["Run"][0]
    timing = tags["Timing"][0]
    cmd = tags["engine"][0]
    for flag,value in (("-m1motion",motion),("-m1movie",movie),("-m1profile",label=="Profile"),
                       ("-m1shots",label in STILLS or label.startswith("Court")),("-m1nofx",label=="NoFX")):
        require((flag in cmd.split())==value, f"{label} 启动模式不符 {flag}")
    require((timing["rendered"],timing["capture"])==(str(int(rendered)),str(int(capture))),"采集来源不符")
    close(tags["Start"][0]["shoulder"],90 if label=="Court-90" else 45)
    n = len(tags["Sample"])
    require(n==round(fps*(56 if motion else 15.2)),"时长或帧数不符")
    if motion:
        require(len(qa.motion(tags,fps))==28,"缺四项新三岩专项")
    else:
        qa.continuous(tags)
        qa.special("C5","combo",[e for e in tags["Event"] if e["round"]==1],tags)
    ledger(tags)
    feedback(raw,tags,label)
    if label in STILLS or label.startswith("Court"):
        inspect_images(root,label,tags)
    if movie:
        qa.movie(path,build)
        video = root/f"{label}-{run['run']}.mp4"
        decode(video,n)
        require(len([e for e in tags["Event"] if e["event"]=="Hit"])==11,"非标准四轮")
    evidence = ("无渲染" if not rendered else "含截图" if capture else "固定步长无截图")
    print(label, run["run"], n, "帧", evidence, "Wall",timing["wallFps"],
          "FPS", "P95",tags["Result"][0]["wallP95Ms"],"ms")
    return run["run"].lower()


def retry_summary(raw):
    retries = qa.telemetry(raw,"M1Retry")
    expected = [(h,free,phase) for h in (30,60,120) for free in (0,1) for phase in range(6)]
    actual = []
    for r in retries:
        actual.append(tuple(int(r[k]) for k in ("hz","free","phase")))
        require(r["fresh"]==r["hits"]=="1","A4 下一帧复练失败")
        close(r["y"],130)
    require(sorted(actual)==expected,"A4 状态、模式或频率缺失")
    repeats = qa.telemetry(raw,"M1Repeat")
    expect = [(h,rim,i,v,int(v>0),int(v>0)) for h in (30,60,120)
              for rim,lengths in enumerate(((450,450),(450,0,240))) for i,v in enumerate(lengths,1)]
    require([tuple(float(r[k]) for k in ("hz","rim","id","travel","push","plant"))
             for r in repeats]==expect and all(r["round"]=="1" for r in repeats),"同轮重复闪避错误")


def repeat(tags, fps):
    for r,ys in [(31,(-380,70,520)),(32,(110,560,560,560))]:
        events = [e for e in tags["Event"] if e["round"]==r and e["event"]!="Reset"]
        for number,y in enumerate(ys[1:],1):
            y0 = 320 if number==3 else ys[number-1]
            action = [e for e in events if e["id"]==number]
            expect = {450:"Start DodgePush DodgePlant DodgeEnd",0:"Start DodgeBlock DodgeEnd",
                      240:"Start DodgePush DodgeBlock DodgePlant DodgeEnd"}[y-y0]
            require(" ".join(e["event"] for e in action)==expect,"二次闪避蹬离或制动错号")
            start,end = action[0],action[-1]
            close(end["t"]-start["t"],.28,.00001)
            close(point(start["p"])[1],y0)
            close(point(end["p"])[1],y)
            if y-y0==450:
                close(action[-2]["t"]-start["t"],14*.28/17,.00001)
            window = tags["Sample"][start["frame"]:end["frame"]+1]
            require(window[0]["keys"][:4]==(-1,0,0,1),"缺后闪按键")
            for s in window:
                x,py,z = vector(s["p"],3)
                require(point(s["face"])[1]<-.999 and s["lock"]=="1","重复后闪转身")
                close(x,115 if r==31 else 0)
                age = min(.28,max(0,float(s["t"])-start["t"]))
                close(py,min(y,y0+qa.retreat(age)),.005)
        require(all(1<=e["id"]<len(ys) and e["action"]=="Dodge" for e in events),"多出动作")


def check_retry(root,build):
    identities = rules((root/"Automation.log").read_text(encoding="utf-8-sig"),build,False,True)
    for shoulder,angle,hz in ((85,25,30),(70,34,60)):
        for kind in ("Hits","Court"):
            label = f"{kind}-{shoulder}-{angle}-{hz}"
            raw = (root/(label+".log")).read_text(encoding="utf-8-sig")
            tags = qa.read_log(raw)
            qa.verify_run(tags,build,hz)
            qa.verify_identity(tags,build)
            identities.append(tags["Run"][0]["run"].lower())
            close(tags["Start"][0]["shoulder"],shoulder)
            require(f"-m1close={angle}" in tags["engine"][0].split() and
                    tags["Timing"][0]["rendered"]==tags["Timing"][0]["capture"]=="1","机位或渲染错")
            ledger(tags)
            feedback(raw,tags,label)
            if kind=="Court":
                require(len(qa.motion(tags,hz,retry=True))==30,"缺连续闪避组")
                repeat(tags,hz)
                ids = list(COURT) if hz==30 else [2459,2518,2579,2638,2699,2758]
                ids += [e["frame"] for e in tags["Event"] if e["round"]>=26 and
                        e["event"] in ("PullStart","Hit","Blocked","DodgePush","DodgePlant","DodgeBlock")]
                files = {f"M1_{i:05}.png" for i in ids}
            else:
                qa.continuous(tags)
                hits = [e["frame"] for e in tags["Event"] if e["event"]=="Hit"]
                files = {f"M1_{hz}_{i+k:05}.png" for i in hits for k in (0,1,2)}
                print(label,"三拳帧与相机偏航",[(f,tags["Sample"][f]["yaw"]) for f in hits[:3]])
            require(files=={p.name for p in (root/label).glob("*.png")},f"{label} 截图帧不匹配")
            for name in files:
                img = cv2.imread(str(root/label/name))
                require(img is not None and img.std()>1,f"{name} 无内容")
            print(label,len(files),"帧",identities[-1])
    require(len(set(identities))==6,"补测场次重复")
    print("独立补测。A4 六态重新起手与同轮重复闪避数据相符，不回填之前构建。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--build",required=True)
    parser.add_argument("--retry",action="store_true",help="独立核对 2994944 六态与同轮多闪，不能与首批混用")
    args = parser.parse_args()
    if args.retry:
        try:
            check_retry(args.root,args.build)
        except (ValueError,OSError,IndexError,KeyError,TypeError,cv2.error) as exc:
            parser.error(str(exc))
        return 0
    ids = set()
    errors = []
    for label in ["Automation","EnglishCI",*RUNS]:
        try:
            if label in RUNS:
                tokens = [run(args.root,label,RUNS[label],args.build)]
            else:
                path = args.root/(label+".log")
                tokens = rules(path.read_text(encoding="utf-8-sig"),args.build,label=="EnglishCI")
            for token in tokens:
                require(token not in ids,"复用场次")
                ids.add(token)
        except (ValueError,KeyError,IndexError,TypeError,OSError,cv2.error,subprocess.SubprocessError) as exc:
            errors.append(f"{label} {exc}")
    for error in errors:
        print("需复核",error)
    print(f"{len(ids)} 场次，{len(errors)} 组异常。仅核联调数据，不签署画面、实机档位或真人体验。")
    return int(bool(errors))


if __name__=="__main__":
    raise SystemExit(main())
