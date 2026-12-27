"""QA-02 只读核对 CL-12 Realtime 游戏窗口自动回放（167e22f 起）。

python -X utf8 -B Tools/QA/M1/live.py <单批目录> --build <40 位候选提交> --receipt <Build-ID.json>
构建原件旁保留每场 Receipt-Editor-运行号.json。按日志原字节校验，不能重存或截取。
正式双档核对 JSON、同场模块、实装来源与终点。旧样本需显式 --history，不能签当前候选。
--params 指定拍摄时原样归档的 combat_params.json，默认用本工作树文件。换行和 BOM 均计入摘要。
每档各一套 Realtime-档位-32位场次号.log/.csv/.json/.mp4。忽略轮转日志。
依赖 ffprobe、OpenCV、NumPy。只用日志、影片和既有规则复算，不运行客户端。
退出 0 仅说明双档数据自洽。打印的 SHA256 用于后续比对，不能证明二进制来源。
平台时间为游戏线程采样，present 为渲染回调。均不代表屏幕扫描或真人操作。
"""
import argparse
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

import audit as qa
from audit import close, one, require
import batch


STOPS = dict(Punch1=.04, Punch2=.05, Punch3=.08, Pull=.05, Burst=.09)
SUITE = re.compile(r"Realtime-(30|60)-([0-9a-f]{32})\.(log|csv|json|mp4)")
COLUMNS = "video_index frame round game_start delta wall present pts_90k".split()


def rows(text, name):
    return [qa.fields(re.findall(r"(\w+)=(\S+)", line))
            for line in re.findall(r"LogTemp: Display: M1"+name+r" (.*)", text)]


TAKES = set("""Idle Run Dodge Punch1 Punch2 Punch3 Pull Burst DodgeBack DodgeLeft DodgeRight
Jump Land AirPunch1 AirPunch2 AirPunch3 AirPull AirBurst DodgeBackSettle RunStart RunLeftStart
RunRightStart RunBackStart RunStop RunLeftStop RunRightStop RunBackStop RunLeft RunRight RunBack""".split())


BANDS = (66,79,82,92,95,105,106,107,108)


def source(raw, trial, *, court=False):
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
    if court:
        folder = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi/"
        require(src["skin"]==folder+"SK_XiaoYan_Teen_QingYi.SK_XiaoYan_Teen_QingYi"
                and src["court"]=="/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit"
                and all(p.startswith(folder) for p in takes), "正式青衣或场景来源不符")
        arcs = {f"A_QY_Arc{i}_{d:03}" for i in (1,2,3) for d in BANDS}
        extra = [p for p in takes if "/A_QY_Arc" in p]
        require(len(extra)==27 and {p.rsplit("/",1)[1].split(".")[0] for p in extra}==arcs,
                "缺九档三拳实装动作")
        takes = [p for p in takes if p not in extra]
    require(len(takes)==30 and {p.rsplit("/",1)[-1].split(".")[0][5:] for p in takes}==TAKES,
            "三十段实装来源不全")
    if trial:
        folder = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitA_v01/"
        require(src["skin"]==folder+"SK_QY_FitA.SK_QY_FitA" and all(p.startswith(folder) for p in takes),
                "试身错版或混用动作")
    else:
        require(all(not re.search(r"/trials/|fit[ab]|/saved/",p,re.I) for p in actual),
                "普通入口载入试件")
    return src


def contacts(raw, tags):
    """依 TrainingContact.h 的掌面位与五指位，从终点掩码复算，扫掠不能替代实触。"""
    punches = [e for e in tags["Event"] if e["event"] in ("Hit","Miss") and e["action"].startswith("Punch")]
    require(punches, "缺徒手结算")
    for e,r in zip(punches,rows(raw,"ArcEvent"),strict=True):
        require((e["frame"],e["round"],e["id"],e["event"])==
                (int(r["frame"]),int(r["round"]),int(r["id"]),r["event"]), "拳面记录错轮或错帧")
        for k in ("t","real"):
            close(r[k],e[k],.000001)
        lo,hi = int(r["low"]),int(r["high"])
        require((lo,hi) in zip(BANDS,BANDS[1:]), "插值档位不相邻")
        distance = float(r["fit"])
        require(math.isfinite(distance) and 0<=float(r["alpha"])<=1, "无效插值")
        close(lo+float(r["alpha"])*(hi-lo),max(66,min(distance,108)),.00006)
        end = int(r["end"])
        require(0<=end<64 and r["sector"] in ("0","1"), "实触掩码错误")
        hit = r["sector"]=="1" and bool(end&1 or end.bit_count()>=2)
        require(hit==(e["event"]=="Hit"), f"f{e['frame']} 徒手终点与命中不符")


COURT = dict(lock_orbit_deg_per_sec=180, free_arm_m=4.30, lock_arm_m=4.85, pivot_height_m=1.40,
             shoulder_right_m=.85, close_yaw_deg=25, pitch_deg=-14, fov_4_3_deg=68,
             punch_reach_m=1.10, post_stop_m=.66, lesson_distance_m=1.40)
NEAR = dict(near_lock_yaw_deg=66,near_free_yaw_deg=50,near_full_m=1.08,near_end_m=1.70,
            dodge_follow_deg_per_sec=255)
PARAMS = Path(__file__).resolve().parents[3]/"data/combat_params.json"
CONFIG_FLAG = r"(?:config(?:sha256=[0-9a-f]{64}|bytes=[0-9a-f]{32})|receipt=[0-9a-f]{32})"


def integrated(raw):
    return bool(re.search(r"Display: M1(?:HillCourt|SourcePolicy|Arc)\b|\s-m1config",raw,re.I))


def session(raw,tags,*,pie=False,realtime=False):
    """只接收单场原件。不在同一份多场编辑器日志里拼接配置、模块、地图或教学。"""
    run = one(tags["Run"],"M1Run")
    token = run["run"].lower()
    require(re.fullmatch("[0-9a-f]{32}",token) and tags["closed"],"运行号或退出记录缺失")
    start = one(tags["Start"],"M1Start")
    world = start["map"]
    cmd = one(tags["engine"],"启动行")
    require(("-game" in cmd.split())==bool(not pie) and ("-m1realtime" in cmd.split())==realtime
            and ("-m1replay" in cmd.split())==realtime and not (pie and realtime),
            "入口命令行与回放类型不匹配")
    require(re.fullmatch(r"UEDPIE_\d+_L_Training" if pie else "L_Training",world),"场景与入口类型不符")
    origin = one(rows(raw,"Origin"),"M1Origin")
    role = "Realtime" if realtime else "PIE" if pie else "Game"
    expected = dict(role=role,pie=int(pie),game=int(not pie),auto=0,assisted=0,replay=int(realtime),
                    offscreen=int("-renderoffscreen" in cmd.split()),map="/Game/Doupo/Maps/"+world)
    require(all(origin[k]==str(v) for k,v in expected.items()) and start["replay"]==origin["replay"],
            "M1Origin 与入口、辅助、地图或输入类型不符")
    lines = raw.splitlines()
    expected_order = ["Origin","Binary","Run","HillCourt","Sources","SourcePolicy","Start","Ready"]
    events = [(i,m[1],m[2]) for i,line in enumerate(lines,1) if (m:=re.search(
        r"LogTemp: Display: M1(Origin|Binary|Run|HillCourt|Sources|SourcePolicy|Start|Ready) (.*)",line))]
    require([kind for _,kind,_ in events]==expected_order,"同场建场记录缺失、重复或顺序错误")
    for i,kind,body in events:
        require(re.findall(r"\brun=(\S+)",body.lower())==[token],f"L{i} {kind} 运行号缺失或跨场")
    worlds = [(i,m[1]) for i,line in enumerate(lines,1) if (m:=re.search(
        r"LogWorld: Bringing World (\S+) up for play",line))]
    require(worlds and worlds[-1][1]==f"/Game/Doupo/Maps/{world}.L_Training"
            and worlds[-1][0]<events[0][0],"同场后山地图缺失或运行过程中切换地图")
    binary = one(tags["Binary"],"同场 M1Binary")
    one(tags["HillCourt"],"同场 M1HillCourt")
    require(re.fullmatch(r"[\da-fA-F]{32}",binary["md5"]) and int(binary["bytes"])>0
            and binary["module"] in ("UnrealEditor-Doupo.dll","Doupo.exe"),"模块信息错误")
    for i,line in enumerate(lines,1):
        if re.search(r"LogTemp: Display: M1(?:Asset|Assets|Sources|SourcePolicy|Ready|Lesson|Event|ArcEvent|Walk)\b",line):
            # UI 和音效在建场后、LogRun 前加载，实装清单与事件须在运行开始后。
            first = worlds[-1][0] if "M1Asset " in line else run["_line"]
            # 初次建场在 Start 之前发出 f0 Reset，随后才发布 Ready 和首帧输入。
            if re.search(r"M1(?:Lesson|Event|ArcEvent|Walk) ",line) and " event=Reset " not in line:
                first = events[-1][0]
            require(i>first,f"L{i} 证据出现在场次外")
            link = re.search(r"\brun=(\S+)",line)
            require(not link or link[1].lower()==token,f"L{i} 证据跨场")
    return binary


def build_record(path, build, framing):
    require(path is not None,"缺客户端 Build-ID.json 干净构建回执")
    record = json.loads(path.read_bytes(),object_pairs_hook=qa.fields)
    require(record["build"]==build and record["changes"]==[]
            and re.fullmatch("[0-9a-f]{32}",record["id"]),"非干净构建或版本不符")
    files = record["files"]
    packed = json.dumps(files,ensure_ascii=False,separators=(",",":")).encode()
    require(hashlib.sha256(packed).hexdigest()==str(record["digest"]).lower()
            and all(re.fullmatch("[a-fA-F0-9]{64}",x) for x in [record["sha256"],*files.values()]),
            "构建输入清单摘要不符")
    require(files["data/combat_params.json"].lower()==str(record["paramsSHA256"]).lower()==framing["sha256"]
            and str(record["paramsMD5"]).lower()==framing["md5"],"实读配置与构建不符")
    required = {"Doupo.uproject","Source/Doupo/Private/Training/TrainingTelemetry.cpp",
                "Content/Doupo/Maps/L_Training.umap",
                "Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit.umap",
                *(f"Config/Training/C3/{key}.bin" for key in ("arc","hands","target","yield"))}
    require(required<=files.keys() and not any("/trials/" in key.lower() for key in files),
            "构建缺场景、实触输入或包含试装")
    return record


def bind_build(raw, tags, record):
    """固定步长和自动化也需核对每个场次。测试入口不作为普通入口。"""
    cmd = one(tags["engine"],"启动行")
    ids = re.findall(r"(?:^|\s)-m1receipt=(\S+)",cmd)
    manual = not re.search(r"(?:^|\s)-m1",cmd)
    require(ids==([] if manual else [record["id"]]),"启动回执缺失、重复或错号")
    for asset in rows(raw,"Asset"):
        for value in asset.values():
            if value.startswith("/Game/Doupo/"):
                path = "Content/"+value[6:].split(".",1)[0]+".uasset"
                require(path in record["files"],"构建未收录实装资产 "+path)
    runs = tags["Run"]
    origins = rows(raw,"Origin")
    require(runs and len(runs)==len(origins)==len(tags["Binary"]),"场次与来源或模块数量不符")
    built = datetime.fromisoformat(record["builtUtc"])
    for run,origin,binary in zip(runs,origins,tags["Binary"],strict=True):
        require(run["run"]==origin["run"]==binary["run"] and run["dirty"]=="0"
                and run["build"]==("unversioned" if manual else record["build"])
                and origin["receipt"]==("manual" if manual else record["id"]),"场次或构建回执不一致")
        when = datetime.fromisoformat(origin["utc"])
        require(built.tzinfo and when.tzinfo and built<=when,"运行早于构建或无时区")
        require(binary["module"]==record["module"]=="UnrealEditor-Doupo.dll" and record["target"]=="Editor"
                and binary["md5"].lower()==str(record["md5"]).lower()
                and re.fullmatch("[0-9a-fA-F]{32}",binary["md5"]) and int(binary["bytes"])>0,
                "运行模块与构建回执不符")


def provenance(raw,tags,build,framing,path,*,pie=False,realtime=True):
    binary = session(raw,tags,pie=pie,realtime=realtime)
    record = build_record(path,build,framing)
    bind_build(raw,tags,record)
    token = binary["run"]
    cert = json.loads(path.with_name(f"Receipt-Editor-{token}.json").read_bytes(),object_pairs_hook=qa.fields)
    origin = one(rows(raw,"Origin"),"来源")
    require(str(cert["run"]).lower()==token.lower() and cert["receipt"]==record["id"] and cert["role"]==origin["role"]
            and cert["unassisted"] is (not realtime)
            and all(cert[k]==record[k] for k in ("build","module","md5","sha256","paramsSHA256","files")),
            "场次回执与入口、模块或构建清单不一致")
    require(str(cert["logSHA256"]).lower()==hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            "场次回执与日志原件摘要不一致")
    for key,name in (("origin","Origin"),("sources","Sources")):
        require(cert[key]==one([line for line in raw.splitlines() if "LogTemp: Display: M1"+name+" " in line],name),
                "场次回执原始行不符 "+name)
    print("  构建",record["id"],origin["role"],token,"DLL SHA256",record["sha256"])
    return record["id"],record["sha256"],binary["md5"].lower(),int(binary["bytes"]),record["digest"]


def configuration(raw, tags, params=None, *, automation=False, plain=False):
    """55524d7 的 ConfigBytes 是 MD5，不是字节计数。只测原件长度，不捏造引擎长度记录。"""
    cmd = one(tags["engine"],"启动行")
    data = params if isinstance(params,bytes) else (params or PARAMS).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    md5 = hashlib.md5(data,usedforsecurity=False).hexdigest()
    for name,digest in (("sha256",sha),("bytes",md5)):
        require(re.findall(r"(?:^|\s)-m1config"+name+r"=(\S*)",cmd)==([] if plain else [digest]),
                f"M1Config{name} 缺失、重复或与配置原件不符（{len(data)} 字节）")
    config = json.loads(data,object_pairs_hook=qa.fields)["training_hill_court"]
    require(isinstance(config,dict) and set(config) in (set(COURT),set(COURT)|set(NEAR)),
            "后山配置缺项或混入未知字段")
    current = len(config)>len(COURT)
    require(current or not re.search(r"\s-m1receipt=",cmd),"历史版不能混入新构建回执")
    baseline = COURT|NEAR if current else COURT
    for k,v in baseline.items():
        require(type(config.get(k)) in (int,float) and config[k]==v, f"后山配置偏离候选 {k}")
    loads,ready = rows(raw,"HillCourt"),rows(raw,"Ready")
    # 自动化一次 HillCourtConfig、三次建场、五次就绪（含重置）。
    require((len(loads),len(ready))==((4,5) if automation else (1,1)), "后山配置或就绪记录数量错误")
    for row in loads:
        require(row["source"]=="json" and row["sha256"].lower()==("unmeasured" if plain else sha)
                and row["bytesMatch"]==("0" if plain else "1")
                and (not (current or plain or "md5" in row) or row.get("md5","").lower()==md5),
                "M1HillCourt 非 JSON、摘要或原始字节核对失败")
        require(set(NEAR).intersection(row)==(set(NEAR) if current else set()),"新旧近桩字段混用")
        close(row["lesson"],100*config["lesson_distance_m"],1e-5)
        for k in baseline:
            close(row[k],config[k],1e-5)
    values = {key: config[name]*(100 if name.endswith("_m") else 1) for key,name in
              dict(reach="punch_reach_m",stop="post_stop_m",shoulder="shoulder_right_m",
                   free="free_arm_m",lock="lock_arm_m",height="pivot_height_m",close="close_yaw_deg",
                   orbit="lock_orbit_deg_per_sec",inputFov="fov_4_3_deg").items()}
    for row in ready:
        for k,v in values.items():
            close(row[k],v,1e-5)
    print("  后山 16 项候选" if current else "  历史 11 项，仅原版复查",
          len(data),"字节 SHA256",sha,"MD5",md5,"实读",len(loads),"就绪",len(ready))
    return dict(values,sha256=sha,md5=md5,size=len(data),current=current)


def official(raw, count=1):
    policy = rows(raw,"SourcePolicy")
    require(len(policy)==count and all(r["official"]==r["c3"]==r["arc"]==r["garment"]=="1"
            and r["root"]=="/Game/Doupo/Characters/XiaoYan/Teen/QingYi" for r in policy),
            "缺正式实装来源或混入试件")


def court_source(raw, tags, replay, params=None, *, motion=False, plain=False):
    cmd = one(tags["engine"],"启动行")
    allowed = {"trace"}
    if replay:
        allowed.update(("replay","realtime","profile","volume=0"))
    if motion:
        allowed.add("motion")
    flags = re.findall(r"(?:^|\s)-m1(\S+)",cmd)
    # Realtime 自带 Trace，启动器另传 -Trace 时会再加一次同名布尔开关。
    if replay and "realtime" in flags and flags.count("trace")==2:
        flags.remove("trace")
    require(len(flags)==len({v.split("=")[0] for v in flags})
            and all(v in allowed or re.fullmatch(r"build=[0-9a-f]{40}|runid=[0-9a-f]{32}|branch=\S+|"+CONFIG_FLAG,v)
                    for v in flags)
            and not re.search(r"(?:^|\s)-(?:fit[ab]|c3)\b",cmd)
            and not re.search(r"Display: M1(?:Trial\b|(?:Arc|Asset|Sources) .*(?:fit[ab]|[/\\]saved[/\\]))",raw,re.I),
            "混入试装、辅助开关或参数覆盖")
    framing = configuration(raw,tags,params,plain=plain)
    official(raw)
    start,ready = one(tags["Start"],"地图"),one(rows(raw,"Ready"),"就绪")
    shading = "NullRHI" if replay and "-nullrhi" in cmd.split() else "ready"
    require(start["replay"]==ready["replay"]==str(int(replay)) and ready["shading"]==shading,
            "回放来源或流送状态错误")
    qa.check_setup(tags)
    close(start["shoulder"],framing["shoulder"])
    source(raw,False,court=True)
    motion = one(rows(raw,"MotionC3"),"后撤与跳跃动作")
    require(all(motion[k]==v for k,v in dict(back="18",settle="13",jump="34",land="13",static="1").items()),
            "后撤、回架或跳跃动作与 C3 不符")
    arc = one(rows(raw,"Arc"),"实触动作链")
    require(arc["clips"]=="27" and arc["yield66"]=="1","实触链或贴身三段缺失")
    contacts(raw,tags)
    return framing


def identity(tags, hz, token, build):
    run = one(tags["Run"], "M1Run")
    cmd = one(tags["engine"], "启动行")
    require(run["build"] == build and run["run"] == token and run["fps"] == str(hz),
            "候选版本、场次号或档位不符")
    require(run["dirty"] == "0" and "-m1dirty" not in cmd, "dirty，不能归属干净候选")
    qa.verify_identity(tags, build)
    require(run["branch"].lower() == one(re.findall(r"-m1branch=(\S+)", cmd), "分支")
            and run["engine"], "分支或引擎不符")


def realtime(tags, hz):
    cmd = one(tags["engine"], "启动行")
    run, timing = one(tags["Run"], "M1Run"), one(tags["Timing"], "M1Timing")
    require(run["fixed"] == "0" and not re.search(r"-(usefixedtimestep|benchmark|fixedfps|m1movie)\b", cmd),
            "固定步长不可作实时证据")
    require(run["source"] == timing["timer"] == "FPlatformTime" and run["nullrhi"] == "0"
            and timing["rendered"] == timing["capture"] == tags["Start"][0]["replay"] == "1"
            and {"-game", "-m1replay", "-m1realtime", "-m1trace", "-m1profile"} <= set(cmd.split())
            and not re.search(r"-(nullrhi|m1(tour|practice|motion|unlocked|shots))\b", cmd),
            "缺游戏窗口实时采集或混用其他模式")
    require(one(re.findall(r"t\.maxfps\s+(\d+)\b", cmd), "t.MaxFPS") == str(hz), "帧率上限不符")


def walk_end(tags):
    """实时主回放延长 50 ms。固定步长和历史证据始终保留原窗。"""
    current = any(set(NEAR).intersection(r) for r in tags.get("HillCourt",()))
    markers = tags.get("Walk",[])
    if not current:
        require(not markers,"历史回放混入新走近时钟")
        return 2.10
    cmd = one(tags["engine"],"启动行")
    run = one(tags["Run"],"回放")
    realtime = "-m1realtime" in cmd.split()
    require(run["fixed"]==str(int(not realtime)) and "-m1replay" in cmd.split(),"走近时钟或回放入口错误")
    walk = one(markers,"M1Walk")
    if "_line" in walk:
        require(run["_line"]<walk["_line"]<tags["Sample"][0]["_line"],"M1Walk 不在同场首帧输入之前")
    require(walk["run"].lower()==run["run"].lower() and walk["realtime"]==str(int(realtime)),
            "M1Walk 场次或模式不符")
    close(walk["begin"],1.4,1e-6)
    close(walk["end"],2.15 if realtime else 2.10,1e-6)
    return 2.15 if realtime else 2.10


def inputs(at, *, end=2.10):
    # 客户端用上帧 delta 判跨点。在这里直接使用相邻两次起始时间。
    prev = -1
    for t in at:
        now = t + .00001

        def press(*times):
            return any(prev < sec <= now for sec in times)

        back = press(4.6)
        forward = -1 if back else int(1.4 <= now < end)
        attack = (3 if press(2.65, 3.22, 3.8) else 6 if press(5.5, 8.9, 11.1, 13.3)
                  else 7 if press(5.86, 9.24, 11.44, 13.64) else 0)
        yield (forward, 0, 0, back, attack, press(2.25), press(8), press(7.6, 8.5, 10.7, 12.9))
        prev = now


def gameplay(tags, sim, hz):
    qa.check_setup(tags)
    qa.validate_events(tags)
    qa.verify_trace(tags, one(tags["Run"], "M1Run"), hz)
    qa.continuous(tags, trace=True)
    batch.ledger(tags)
    verify_inputs(tags, sim)


def verify_inputs(tags, sim, *, side=False):
    rounds = 1
    elapsed = 0.
    events = tags["Event"]
    schedule = inputs((float(v["at"]) for v in sim),end=walk_end(tags))
    for f, (s, row, keys) in enumerate(zip(tags["Sample"], sim, schedule, strict=True)):
        start, dt = float(row["at"]), float(row["delta"])
        require(tuple(s["keys"]) == keys, f"f{f} 输入或时刻错，预期 {keys}")
        if keys[-1]:
            rounds += 1
            elapsed = 0.
        else:
            elapsed += dt
        require(s["round"] == row["round"] == str(rounds), f"f{f} F5 轮号不符")
        require(int(s["lock"]) == int(2.25 <= start+.00001 < 7.6), f"f{f} 锁定错")
        if side:
            close(abs(float(s["yaw"])),180)
        elif start < 1.4:
            close(s["yaw"], -88 if .75 <= start+.00001 < 1.1 else -90)
        # 顿帧按真实秒消耗，战斗钟仍以 5% 运行。F5 帧不推进新局。
        current = [e for e in events if e["round"] == rounds]

        def combat(real):
            return real - .95*sum(min(STOPS[e["action"]], max(0., real-e["real"]))
                                  for e in current if e["event"] == "Hit")

        require(abs(float(s["real"])-elapsed) < .000005 and abs(float(s["t"])-combat(elapsed)) < .000005,
                f"f{f} 轮{rounds} 真实秒或战斗秒不符")
        for e in current:
            if e["frame"] == f:
                require(elapsed-dt-.000002 <= e["real"] <= elapsed+.000002
                        and abs(e["t"]-combat(e["real"])) < .000005, f"f{f} {e['event']} 事件钟不符")
    require(rounds == 5, "缺 H 过渡或自由复练")


def stats(samples, hz):
    n = len(samples)
    return dict(intervals=n, fps=n/sum(samples), avgMs=1000*sum(samples)/n,
                p95Ms=1000*sorted(samples)[int(.95*(n-1))], maxMs=1000*max(samples),
                slowIntervals=sum(v > 1.5/hz for v in samples))


def validate_clocks(tags, sim, views, hz):
    n = int(one(tags["Result"], "M1Result")["frames"])
    require(len(sim) == len(views) == len(tags["Sample"]) == n > 1, "缺游戏帧或渲染回调")
    at = delta = stamp = present = 0.
    for i, (s, v) in enumerate(zip(sim, views)):
        require(s["frame"] == v["frame"] == v["index"] == str(i), f"f{i} 帧序重复或跳号")
        close(s["at"], at+delta, 3e-9)
        at, delta, tick, render = map(float, (s["at"], s["delta"], s["stamp"], v["present"]))
        require(all(map(math.isfinite, (at, delta, tick, render))) and delta > 0
                and tick > stamp and render >= tick and render > present, f"f{i} 时钟异常")
        close(s["wall"], tick-stamp if i else 0., 1e-8)
        stamp, present = tick, render
    require(at+.00001 < 15.2 <= at+delta+.00001, "连续回放提前截断或尾部多帧")
    require(len({float(s["delta"]) for s in sim}) > 1, "全程固定步长，需查时间来源")
    wall = sorted(float(s["wall"]) for s in sim[1:])
    p = one([r for r in tags["Profile"] if r["unit"] == "Wall"], "Wall")
    summary = stats(wall, hz)
    require(int(p["over60"]) == sum(v > 1/60 for v in wall), "超 60 帧预算计数不符")
    for key, val in [("avg", summary["avgMs"]), ("p95", summary["p95Ms"]),
                     ("p99", 1000*wall[int(.99*(len(wall)-1))]), ("max", summary["maxMs"])]:
        close(p[key], val, .000501)
    close(tags["Timing"][0]["wallFps"], summary["fps"], .00051)
    # 错档和超过一个标称帧的跨钟偏移列为人工复查项，不裁定性能合格线。
    offset = float(sim[0]["delta"])
    first = float(sim[0]["stamp"])
    drift = max(abs(float(r["at"])+float(r["delta"])-offset-(float(r["stamp"])-first)) for r in sim)
    render_span = float(views[-1]["present"])-float(views[0]["present"])
    require(drift <= 1/hz, f"游戏时间与墙钟最大偏移 {drift*1000:.3f} ms")
    require(abs(render_span-sum(wall)) <= 1/hz, "影片时长与墙钟偏差超过一帧")
    print(f"  推进与墙钟最大偏移 {drift*1000:.3f} ms")
    require(round(summary["fps"]) == hz, f"实测 {summary['fps']:.3f} FPS，需复核档位")


def mapping(sim, views):
    first = float(views[0]["present"])
    for i, (s, v) in enumerate(zip(sim, views, strict=True)):
        pts = round(90000*(float(v["present"])-first))
        yield [str(i), s["frame"], s["round"], s["at"], s["delta"], s["wall"], v["present"], str(pts)]


def check_table(table, expected):
    require(next(table, None) == COLUMNS, "CSV 表头错误")
    for f, (row, ref) in enumerate(zip(table, expected, strict=True)):
        require(row == ref, f"f{f} CSV 帧、轮或时钟与日志不符")


def receipt(raw, sim, views, hz, token):
    first, file, end = rows(raw, "Recorder")
    surface = one(rows(raw, "Surface"), "M1Surface")
    require(first == dict(window="1", slate="1", null="0") and file["file"].replace("\\", "/").split("/")[-1] == token+".raw"
            and end == dict(written=str(len(sim)), rejected="0", pending="0", saved="1"), "窗口、场次或写帧异常")
    events = rows(raw, "Event")

    def section(r):
        idx = [i for i, row in enumerate(sim) if r == 0 or row["round"] == str(r)]
        require(len(idx) > 1 and len(idx) == idx[-1]-idx[0]+1, f"轮{r} 不连续")
        frames = [sim[i] for i in idx]
        delta = [float(row["delta"]) for row in frames]
        stamps = [float(views[i]["present"]) for i in idx]
        return dict(first=idx[0], last=idx[-1], gameSeconds=sum(delta),
                    delta=stats(delta, hz), wall=stats([float(s["wall"]) for s in frames[1:]], hz),
                    present=stats([b-a for a, b in zip(stamps, stamps[1:])], hz),
                    playbackSpeed=sum(delta[1:])/(stamps[-1]-stamps[0]),
                    events=[e for e in events if e["round"] == str(r)])

    return dict(run=one(rows(raw, "Run"), "M1Run"), recorder=end, surface=surface, missing=[],
                whole=section(0), rounds={str(r): section(r) for r in range(1, 6)})


def compare(data, expected, name="JSON"):
    require(type(data) is type(expected), f"{name} 类型错误")
    if isinstance(expected, dict):
        require(data.keys() == expected.keys(), f"{name} 字段不一致")
        for key, value in expected.items():
            compare(data[key], value, name+"."+key)
    elif isinstance(expected, float):
        require(math.isclose(data, expected, rel_tol=1e-10, abs_tol=1e-9), f"{name} 统计值不符")
    else:
        require(data == expected, f"{name} 缺帧、事件或字段内容不符")


def check_pts(probe, surface, expected):
    stream = one([s for s in probe["streams"] if s["codec_type"] == "video"], "视频轨")
    require(stream["time_base"] == "1/90000" and stream["start_pts"] == 0
            and stream["codec_name"] == "h264" and int(stream["nb_frames"]) == len(expected)
            and all(stream[k] == int(surface[k]) for k in ("width", "height")), "视频时基、编码、分辨率或帧数异常")
    last = -1
    frames = [v for v in probe["frames"] if v["media_type"] == "video"]
    for f, (frame, row) in enumerate(zip(frames, expected, strict=True)):
        require(frame["pts"] == int(row[-1]) > last, f"f{f} 影片 PTS 与实际渲染回调不符")
        last = frame["pts"]
    require(len(probe["streams"]) == 1, "含额外轨道，须查原片来源与 A/V 同步")


def movie(path, surface, expected):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                             "stream=codec_type,codec_name,width,height,time_base,start_pts,nb_frames:frame=pts,media_type",
                             "-of", "json", str(path)], capture_output=True, check=True)
    require(not result.stderr, f"ffprobe 解码异常 {result.stderr[:120]}")
    check_pts(json.loads(result.stdout), surface, expected)
    batch.decode(path, len(expected))
    print("  影片逐帧解码与 PTS 相符，无音轨，实际出声与 A/V 同步未验")


def report(tags, rec, table):
    for r, part in [("全程", rec["whole"]), *rec["rounds"].items()]:
        first, last = part["first"], part["last"]
        wall, view = part["wall"], part["present"]
        print(f"  {r} f{first}–{last} 墙钟/渲染 {wall['fps']:.3f}/{view['fps']:.3f} FPS"
              f" P95 {wall['p95Ms']:.3f}/{view['p95Ms']:.3f} ms"
              f" 最慢 {wall['maxMs']:.3f}/{view['maxMs']:.3f} ms"
              f" 超1.5帧 {wall['slowIntervals']}/{view['slowIntervals']} 倍速 {part['playbackSpeed']:.6f}")
        if r == "全程":
            continue
        s = tags["Sample"][last]
        e = part["events"][-1]
        f = int(e["frame"])
        print(f"    {e['event']} {e['hits']}击/{e['damage']} f{f} 影片 {int(table[f][-1])/90000:.4f}s"
              f" 战斗/真实 {e['t']}/{e['real']}s 局末 {s['t']}/{s['real']}s")


def examine(base, hz, token, build, errors, *, hill_court=False, params=None, history=False, proof=None):
    raw = base.with_suffix(".log").read_bytes().decode("utf-8")
    tags = qa.read_log(raw)
    sim, views = rows(raw, "Realtime"), rows(raw, "Video")

    def check(label, func, *args):
        try:
            return func(*args)
        except (ValueError, KeyError, IndexError, TypeError, ArithmeticError, OSError,
                csv.Error, subprocess.SubprocessError) as ex:
            errors.append(f"{hz} {label} {ex}")

    check("版本", identity, tags, hz, token, build)
    check("采集方式", realtime, tags, hz)
    cmd = one(tags["engine"], "启动行")
    if not history or hill_court or params is not None or integrated(raw) or re.search(r"Display: M1(?:Trial|Sources)\b| -m1fit[ab]\b",raw,re.I):
        framing = check("后山实装来源与拳面", court_source, raw, tags, True, params)
        if framing:
            require(framing["current"]!=history,"证据代际错误，旧 11 项仅供 --history")
            if not history:
                framing["binary"] = check("同场构建",provenance,raw,tags,build,framing,proof)
    else:
        print("  历史回放未核后山独立配置和实触链")
        framing = qa.fields(re.findall(r"-m1(reach|stop|shoulder|arm|lockarm|height|pitch|far|close)=(\S+)", cmd))
        close(framing["reach"], 110)
        close(framing["stop"], 66)
        close(framing["shoulder"], float(tags["Start"][0]["shoulder"]))
    check("帧序与墙钟", validate_clocks, tags, sim, views, hz)
    check("输入与四局", gameplay, tags, sim, hz)
    if "M1Audio " in raw:
        check("音效与特效事件", batch.feedback, raw, tags, "Movie")
    else:
        print("  未记录声音探针，音效事件未验")
    table = list(mapping(sim, views))
    with base.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as stream:
        check("映射", check_table, csv.reader(stream), table)
    rec = receipt(raw, sim, views, hz, token)
    check("影片", movie, base.with_suffix(".mp4"), rec["surface"], table)
    check("回执", compare, json.loads(base.with_suffix(".json").read_bytes(), object_pairs_hook=qa.fields), rec)
    report(tags, rec, table)
    assets = {k: v for k, v in one(tags["Assets"], "M1Assets").items() if k != "_line"}
    print("  资产", assets)
    for dim, key in [("x", "width"), ("y", "height")]:
        require(one(re.findall(r"-res"+dim+r"=(\d+)", cmd), key) == rec["surface"][key], f"{key} 与启动行不符")
    return rec["run"]["branch"], rec["run"]["engine"], rec["surface"], assets, framing


def discover(paths, errors):
    groups = {30: {}, 60: {}}
    for path in paths:
        match = SUITE.fullmatch(path.name)
        if match:
            hz, token, ext = match.groups()
            groups[int(hz)].setdefault(token, {})[ext] = path
    if groups[30].keys() & groups[60].keys():
        errors.append("两档重复场次号")
    for hz, choices in groups.items():
        if len(choices) != 1:
            errors.append(f"{hz} 档重复或混批" if choices else f"缺 {hz} 档场次号套件")
            continue
        token, paths = next(iter(choices.items()))
        missing = {"log", "csv", "mp4", "json"} - paths.keys()
        if missing:
            errors.append(f"{hz} 缺 {sorted(missing)}")
        else:
            yield hz, token, paths


def audit(root, build, *, hill_court=False, params=None, history=False, proof=None):
    require(re.fullmatch("[a-f0-9]{40}", build), "需完整 40 位候选提交")
    require(not history or not proof,"历史复查不能传当前构建回执")
    errors, configs, hashes = [], [], set()
    for hz, token, paths in discover(root.iterdir(), errors):
        print(f"{hz} {token} 候选 {build}")
        try:
            for kind, path in sorted(paths.items()):
                sha = qa.hash_file(path)
                print(f"  {kind} SHA256 {sha}")
                if sha in hashes:
                    errors.append(f"{hz} 跨档重复文件 {kind}")
                hashes.add(sha)
            configs.append(examine(paths["log"].with_suffix(""), hz, token, build, errors,
                                   hill_court=hill_court, params=params, history=history, proof=proof))
        except (ValueError, KeyError, IndexError, TypeError, ArithmeticError, OSError) as ex:
            errors.append(f"{hz} 套件不完整或格式错误 {ex}")
    if len(configs) == 2 and configs[0] != configs[1]:
        errors.append("双档 DLL、配置、资产、分支、引擎、画幅或镜头不一致")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--build", required=True)
    parser.add_argument("--hill-court", action="store_true")
    parser.add_argument("--receipt", type=Path, help="同版干净构建回执")
    parser.add_argument("--history", action="store_true", help="仅复核历史样本")
    parser.add_argument("--params", type=Path, help="本批 combat_params.json 原件，强制后山集成版")
    args = parser.parse_args()
    try:
        issues = audit(args.root, args.build, hill_court=args.hill_court, params=args.params,
                       history=args.history,proof=args.receipt)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for issue in issues:
        print("需复核", issue)
    print("证据有缺口" if issues else "双档自动回放数据自洽", "｜ 真人、画面、实机听感与最终验收均未签署")
    raise SystemExit(int(bool(issues)))
