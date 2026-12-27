"""669a74d 的固定帧 FitA 诊断。输入目录含 Hits30/60、Side30/60、PIE 与 Editor.log。
python -X utf8 -B Tools/QA/M1/fit.py <目录> --build <完整提交>
只核来源、事件时钟、投影和图帧对应关系，不签署接触、普通入口或实时 C2。
"""
import argparse
import math
from pathlib import Path
import re

import cv2
import audit as qa
from audit import close, one, point, require
import batch
import live
from live import rows

TAKES = set("""Idle Run Dodge Punch1 Punch2 Punch3 Pull Burst DodgeBack DodgeLeft DodgeRight
Jump Land AirPunch1 AirPunch2 AirPunch3 AirPull AirBurst DodgeBackSettle RunStart RunLeftStart
RunRightStart RunBackStart RunStop RunLeftStop RunRightStop RunBackStop RunLeft RunRight RunBack""".split())


def source(raw, trial):
    """独立核实装载路径，不能只看命令行。普通入口也必须有来源。"""
    src = one(rows(raw,"Sources"),"M1Sources")
    require(src["fixture"]=="0" and src["trial"]==str(int(trial)) and src["short"]=="0"
            and src["takes"]=="30", "替身、试装或取段混用")
    loaded = [s for s in rows(raw,"Asset") if "requested" in s]
    actual = set()
    for item in loaded:
        package = item["requested"]
        require(item["actual"]==package+"."+package.rsplit("/",1)[-1], "资产缺失或替换 "+package)
        actual.add(item["actual"])
    require(src["skin"] in actual and src["target"] in actual
            and src["target"]==src["court"]+"/SM_TrainingTarget.SM_TrainingTarget", "角色或木桩来源缺失")
    takes = [p for p in actual if "/A_QY_" in p]
    require(len(takes)==30 and {p.rsplit("/",1)[-1].split(".")[0][5:] for p in takes}==TAKES,
            "三十段实装来源不全")
    if trial:
        folder = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01/"
        require(src["skin"]==folder+"SK_QY_FitA.SK_QY_FitA" and all(p.startswith(folder) for p in takes),
                "试身错版或混用动作")
    else:
        require(all("/trials/" not in p.lower() and "fita" not in p.lower() for p in actual),
                "普通入口载入试件")
    return src


def projections(raw, side, size):
    data = rows(raw,"Projection")
    w,h = size
    require(data, "缺投影")
    for f,r in enumerate(data):
        require((int(r["frame"]),int(r["width"]),int(r["height"]))==(f,w,h), f"f{f} 投影帧或画幅错")
        close(r["input"],68)
        close(r["aspect"],1.33333,.00001)
        vertical = math.tan(math.radians(34))/float(r["aspect"])
        for k,v in [("horizontal",vertical*w/h),("vertical",vertical)]:
            close(r[k],math.degrees(2*math.atan(v)),.0002)
        post = point(r["post"])
        point(r["palm"])
        if post!=(-1,-1):
            require(0<=float(r["delta"])<=.001, f"f{f} 桩顶两路投影不同")
        if side:
            close(abs(float(r["yaw"])),180,.002)
    return data


def picture(path, size):
    img = cv2.imread(str(path))
    require(img is not None and img.shape[:2]==size[::-1] and img.std()>1, f"{path.name} 空图或尺寸错")


def shot(root,name,build):
    hz = int(name[-2:])
    side = name.startswith("Side")
    raw = (root/(name+".log")).read_text(encoding="utf-8-sig")
    tags = qa.read_log(raw)
    qa.verify_identity(tags,build)
    cmd = tags["engine"][0]
    run = tags["Run"][0]
    require(run["build"]==build and run["dirty"]=="0" and int(run["fps"])==hz
            and run["fixed"]=="1" and run["nullrhi"]=="0" and run["source"]=="FPlatformTime"
            and all(flag in cmd.split() for flag in ("-m1replay","-m1hits","-m1fita","-m1trace"))
            and ("-m1side" in cmd)==side and "-m1fixture" not in cmd, name+" 来源或机位错误")
    require(one(tags["Timing"],"计时")["capture"]=="1" and one(tags["Start"],"启动")["replay"]=="1",
            "非固定截图")
    source(raw, True)
    ready = one(rows(raw,"Ready"),"就绪")
    require(("-m1clean" in cmd)==side, "侧面清屏开关错误")
    for field,value in dict(stop=108,reach=82,shoulder=45 if side else 85,free=480,lock=580,
                            height=170,close=0 if side else 25).items():
        close(ready[field],value)
    require(ready["shading"]=="ready" and ready["replay"]=="1", "试装或材质未就绪")
    contact = one(tags["Contact"],"接触参数")
    close(contact["reach"],82)
    close(contact["stop"],108)
    qa.validate_events(tags)
    qa.verify_trace(tags,run,hz)
    qa.continuous(tags,trace=True)
    batch.ledger(tags,trial=True)
    sm = tags["Sample"]
    require(len(sm)==round(15.2*hz) and all(s["bones"]=="1" for s in sm), "骨点或逐帧记录不全")
    live.verify_inputs(tags,[dict(at=f/hz,delta=1/hz,round=s["round"]) for f,s in enumerate(sm)],side=side)
    size = (1280,720)
    views = projections(raw,side,size)
    require(len(views)==len(sm), "缺末帧投影")
    hits = [e for e in tags["Event"] if e["event"]=="Hit"]
    expected = set()
    # UE FVector prints X= Y= Z= twice, once per wrist.
    poses = [qa.fields(re.findall(r"(\w+)=(\S+)",line.split(" wristL=")[0]))
             for line in re.findall(r"LogTemp: Display: M1HitPose (.*)",raw)]
    for e,pose in zip(hits,poses,strict=True):
        f = e["frame"]
        require(f==int(pose["frame"]) and pose["action"]==e["action"], "击中与骨点错位")
        close(pose["d"],e["d"],.006)
        for j in range(f,f+3):
            expected.add(f"M1_{hz}_{j:05}.png")
            v = views[j]
            require(all(0<=x<bound for k in ("post","palm") for x,bound in zip(point(v[k]),size)),
                    f"{name} f{j} 桩顶或掌心出画")
    require(expected=={p.name for p in (root/name).glob("*.png")}, name+" 图帧错漏")
    for filename in expected:
        picture(root/name/filename,size)
    print(name,run["run"],"输入",len(sm),"图",len(expected),"命中",[e["frame"] for e in hits],
          "首帧桩顶",views[0]["post"],"实际视角",views[0]["horizontal"],views[0]["vertical"])
    return run["run"],[(e["frame"],e["round"],e["id"],e["event"],e["action"],e["t"],e["real"],
                        e["p"],e["target"],e["damage"]) for e in tags["Event"]]


def pie_reset(tags, views):
    samples = tags["Sample"]
    require(len(samples)==len(views) and all(s["frame"]==i for i,s in enumerate(samples)),
            "PIE 输入与视图帧错位")
    keys = [qa.vector(s["input"],8) for s in samples]
    resets = [e["frame"] for e in tags["Event"] if e["event"]=="Reset" and e["round"]>1]
    require(resets==[f for f,k in enumerate(keys) if k[7]], "PIE F5 与复位轮次不符")
    # 复位时桩直立、震屏清零。由名义机位独立复算，不拿首个已移动的样本当出生。
    angle = math.radians(14)
    depth = 430+550*math.cos(angle)-20*math.sin(angle)
    focal = 275*1.33333/math.tan(math.radians(34))
    dx = 85*focal/depth
    dy = (550*math.sin(angle)+20*math.cos(angle))*focal/depth
    for f in resets:
        s = samples[f]
        close(s["pitch"],-14)
        close(s["arm"],430)
        close(views[f]["yaw"],-90)
        x,y = point(views[f]["post"])
        close(x,394.5-dx,.01)
        close(y,275-dy,.01)
    for e in tags["Event"]:
        k = keys[e["frame"]]
        if e["event"] in ("Jump","Mode"):
            require(k[2 if e["event"]=="Jump" else 6]==1,"PIE 跳跃或切换输入错位")
        if e["event"]=="Start" and e["action"]=="Dodge":
            require(k[3]==1 and k[0]==(-1 if e["round"] in (4,8) else 0),"PIE 后闪输入错误")
    print("复位",resets,"桩顶距画面中心横差",round(dx,2),"px")


def pie_events(tags, frames):
    """669a74d 每个教学 PIE 内连续执行两遍，逐轮复核自由连招、起跳与教学。"""
    steps = tags["Lesson"]
    require([int(t["step"]) for t in steps]==[0,1,2,3,4,5,6,1]*2, "PIE 教学不全")
    events = tags["Event"]
    for e,detail in zip(events,tags["Detail"],strict=True):
        require((e["frame"],e["round"],e["event"])==
                (detail["frame"],int(detail["round"]),detail["event"]), "PIE 事件与明细错位")
    require([e["round"] for e in events if e["event"]=="Reset"]==list(range(1,10)),
            "PIE 复位错轮")
    require(all(0<=e["frame"]<frames for e in events+steps)
            and all(a["frame"]<=b["frame"] and a["round"]<=b["round"]
                    for a,b in zip(events,events[1:])), "PIE 帧错序")
    for n in range(1,10):
        seq = [e for e in events if e["round"]==n]
        require(seq[0]["event"]=="Reset" and seq[0]["t"]==seq[0]["real"]==0
                and seq[0]["qi"]==50 and seq[0]["d"]==550, "PIE 初态错误")
        expected = ["Reset"]
        attacks = []
        if n in (1,5):
            expected += ["Mode","Start"]
            attacks = ["Punch1"]
        if n in (3,7):
            expected += ["Jump","Apex","Land","Start"]
            attacks = ["Dodge"]
        if n in (4,8):
            expected += ["Mode"]+["Start","Hit"]*3+["Start","DodgePush","DodgePlant","DodgeEnd"]
            attacks = ["Punch1","Punch2","Punch3","Dodge"]
            require(seq[-1]["frame"]==steps[6 if n==4 else 14]["frame"], "完成帧与连招错位")
        if n in (2,4,6,8):
            expected += ["Start","PullStart","Arrive","Hit","Start","Hit","Chain"]
            attacks += ["Pull","Burst"]
        require([e["event"] for e in seq]==expected and
                [e["action"] for e in seq if e["event"]=="Start"]==attacks, f"PIE 第 {n} 轮事件错误")
        if n in (3,7):
            close(seq[2]["t"],.275)
            close(seq[3]["t"],.55)
        hits = damage = action = 0
        delay = 0.
        for e in seq:
            action += int(e["event"]=="Start")
            if e["event"]=="Chain":
                require(e["t"]==seq[-2]["t"] and e["real"]==seq[-2]["real"], "连招双钟错位")
            else:
                close(e["real"]-e["t"],delay,.000003)
            if e["event"]=="Hit":
                require(e["action"]==attacks[action-1], "PIE 命中动作错误")
                hits += 1
                damage += qa.DAMAGE[e["action"]]
                delay += .95*dict(Punch1=.04,Punch2=.05,Punch3=.08,Pull=.05,Burst=.09)[e["action"]]
            if e["event"]=="Chain":
                require(e["frame"]==seq[-2]["frame"] and e["action"]=="Burst", "连招与崩未对齐")
            require((e["hits"],e["damage"],e["id"])==(hits,damage,action), "PIE 命中或动作编号错误")
            close(math.dist(point(e["p"]),point(e["target"])),e["d"],.003)


def editor(root,build):
    raw = (root/"Editor.log").read_text(encoding="utf-8-sig")
    cmd = one(qa.read_log(raw)["engine"],"PIE 命令")
    require("-m1build="+build in cmd and "-m1fita" in cmd and "-m1dirty" not in cmd
            and "-m1fixture" not in cmd and "-m1replay" not in cmd,"Editor 来源")
    require(re.findall(r"Test Completed. Result=\{(\w+)\} Name=\{PIE\}",raw)==["Success"]
            and "RequestExitWithStatus(1, 0," in raw,"Editor 退出或 PIE 结果")
    sessions = re.split(r"(?=LogTemp: Display: M1Run )",raw)[1:]
    require(len(sessions)==3, "应有一次加载测试与两场教学")
    ids = []
    for i,part in enumerate(sessions):
        tags = qa.read_log(part)
        run = one(tags["Run"],"PIE 场次")
        qa.check_setup(tags)
        start = one(tags["Start"],"PIE 地图")
        require(start["map"].startswith("UEDPIE_") and start["replay"]=="0"
                and re.fullmatch(r"[0-9a-fA-F]{32}",run["run"])
                and "-m1branch="+run["branch"].lower() in cmd, "PIE 地图、场次或分支错误")
        close(start["shoulder"],85)
        require(run["build"]==build and run["dirty"]==run["fixed"]==run["nullrhi"]=="0","PIE 错版")
        ids.append(run["run"].lower())
        source(part,True)
        ready = rows(part,"Ready")
        require(len(ready)==(1 if i else 3), "PIE 就绪次数")
        for r in ready:
            require(r["replay"]=="0" and r["shading"]=="ready","PIE 非预期来源")
            for key,val in dict(reach=110,stop=66,shoulder=85,free=430,lock=485,height=140,close=25).items():
                close(r[key],val)
        if i:
            size = (789,550)
            views = projections(part,False,size)
            pie_events(tags,len(views))
            pie_reset(tags,views)
            for label in ("Spawn","Complete"):
                picture(root/"PIE"/f"PIE_{i}_{label}.png",size)
            complete = [t["frame"] for t in tags["Lesson"] if t["step"]=="6"]
            print("PIE",i,ids[-1],"投影",len(views),"f0 桩顶",views[0]["post"],"教学完成",complete,
                  "水平/垂直",views[0]["horizontal"],views[0]["vertical"])
    require(re.findall(r"M1PIE session=(\d+) steps=5 hits=5 damage=185 chains=1",raw)==["1","2"],
            "缺两场教学汇总")
    return ids


def review(root,build):
    require(re.fullmatch("[0-9a-f]{40}",build),"需完整提交")
    ids = []
    for hz in (30,60):
        base = None
        for prefix in ("Hits","Side"):
            token,ev = shot(root,prefix+str(hz),build)
            if base is not None:
                require(ev==base, "同档双机位事件不一致")
            base = ev
            ids.append(token)
    ids.extend(editor(root,build))
    require(len(set(ids))==7, "重复场次")
    print("仅 FitA 试身，固定截图 82/108，窄窗模拟 PIE 110/66。不能证明普通入口、实时间隔或拳面接触。")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--build",required=True)
    args = parser.parse_args()
    review(args.root,args.build)
