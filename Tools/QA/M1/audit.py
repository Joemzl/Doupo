"""QA-02 | CL-12 离线审计。只读，不签署画面、手感或 19 项验收。

python -X utf8 -B Tools/QA/M1/audit.py --rules Saved/CL12/FirstTests.log
python -X utf8 -B Tools/QA/M1/audit.py --contact Saved/CL12/Boundary02/Suite.log
python -X utf8 -B Tools/QA/M1/audit.py --rules Saved/M1/Tests-30.log --court
python -X utf8 -B Tools/QA/M1/audit.py --logs Saved/M1 --build <客户端完整提交>
python -X utf8 -B Tools/QA/M1/audit.py --trace Replay-30.log
python -X utf8 -B Tools/QA/M1/audit.py --movie MotionMovie-30.log --build <客户端完整提交>
python -X utf8 -B Tools/QA/M1/audit.py Recordings --build <客户端完整提交>

--rules 对照 5002dc3 九项及输出，--logs 对照 b7213ee 的 Replay/Motion
双档 -Trace，--trace 仅复算单份连续事件。退出 0 仅指该范围数据自洽。
b7213ee 启动与记录 GUID 不同，--logs 保留复算但返回 1。--rules 可加 --build 校来源。
归档沿用每场 Recording.json、Run.log、原片，需 ffprobe。Standard-30/60
为连续 C2。可用 --c2-only 单独核查。录制、固定步长或 NullRHI 均不能证明
实机 FPS。--needs 列取证索引。当前缺失的专项可在日志加帧段，如
M1Case case=B5 variant=1.01 first=40 last=96。沿用 M1Detail、M1Sample，
A4 复位来源须为 F5，补复位前 from 和重练，过期缓存留 Expired。
来源为 709ebc1 回执结构与反例方法，未复用原型代码或资产。按 GD-08
首测参数独立复算。B9 高度暂按拳底相对脚底 100 cm，正式测量后须复核。
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys


# Named evidence locators, not a second set of sign-off criteria. See GD-06 §5.
NEEDS = {
    "A1": "spawn lock unlock", "A2": "rim rock former", "A3": "pull repull",
    "A4": "air travel stop windup dodge former",
    "B1": "combo miss break", "B2": "forward back windup active cancel",
    "B3": "220 221 800 801 25deg 26deg blocked obstructed",
    "B4": "chain", "B5": "earliest 1.00 1.01 buffered expired replace",
    "B6": "empty away dodge near", "B7": "cooldown empty",
    "B8": "retry free reset return",
    "B9": "idle move punch pull burst denied post rim over landAttack",
    "C1": "contact empty clear", "C2": "30 60",
    "C3": "127 140 168 169",
    "C4": "free550 lock550 free220 lock220 free170 lock170",
    "C5": "lock free combo blocked pull forward side neutral",
    "C6": "idle move attack resume",
}
VIEWS = {"C3": ("side", "shoulder"), "C5": ("side", "shoulder"), "C6": ("free", "lock")}
DAMAGE = dict(Punch1=25, Punch2=30, Punch3=45, Pull=30, Burst=55)
FINISH = "Pull.Start Pull.PullStart Pull.Arrive Pull.Hit Burst.Start Burst.Hit Burst.Chain"
TUTORIAL = ("Punch1.Start Punch1.Hit Punch2.Start Punch2.Hit Punch3.Start Punch3.Hit "
            "Dodge.Start Dodge.DodgeEnd " + FINISH)


def needed(case):
    return [name + ("." + view if view else "") for name in NEEDS[case].split()
            for view in VIEWS.get(case, ("",))]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(value, expected, eps=.002):
    require(abs(float(value) - expected) <= eps, f"{value} != {expected:g}")


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fields(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, f"重复字段 {key}")
        out[key] = value
    return out


def read_log(text):
    tags = defaultdict(list)
    for i, line in enumerate(text.splitlines(), 1):
        match = re.search(r"(?:^|Display: )M1(Run|Contact|Start|Event|Lesson|Result|Profile|Timing|Detail|Sample|Assets|Motion|Input|Case|ArcEvent|Arc|HillCourt|SourcePolicy|ContactCase|Walk|Binary)\b(.*)", line)
        if not match:
            continue
        tag, body = match.groups()
        row = fields(re.findall(r"(\w+)=(\S+)", body))
        if tag == "Result":
            require(body.startswith(" PASS "), f"L{i} 运行结果异常")
        row["_line"] = i
        if tag in ("Event", "Lesson", "Input", "Detail", "Sample"):
            row["frame"] = int(row["frame"])
        if tag == "Event":
            for key in ("round", "id", "hits", "damage"):
                row[key] = int(row[key])
            for key in ("t", "real", "d", "qi"):
                row[key] = float(row[key])
                require(math.isfinite(row[key]), f"L{i} 非有限 {key}")
        tags[tag].append(row)
    tags["closed"] = "LogExit: Exiting." in text and "Log file closed," in text
    tags["engine"] = [line.lower() for line in text.splitlines() if "LogInit: Command Line:" in line]
    return tags


def one(seq, label):
    require(len(seq) == 1, f"{label} 应有一条，实际 {len(seq)}")
    return seq[0]


def probe(video, rec):
    """Decode video timestamps instead of accepting nominal FPS or a nonempty MP4."""
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
           "stream=width,height,duration:frame=best_effort_timestamp_time", "-of", "json", str(video)]
    proc = subprocess.run(cmd, capture_output=True, timeout=180, check=True)
    require(not proc.stderr, "视频解码报错")
    info = json.loads(proc.stdout)
    stream = one(info["streams"], "视频流")
    require((stream["width"], stream["height"]) == (rec["width"], rec["height"]), "分辨率不符")
    n, fps = rec["frames"], rec["fps"]
    require(len(info["frames"]) == n, "实际帧数不符")
    close(stream["duration"], n/fps, .001)
    for i, row in enumerate(info["frames"]):
        close(row["best_effort_timestamp_time"], i/fps, .0001)


def receipt(path, build):
    rec = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=fields)
    require(rec["commit"] == build and rec["modified_input_paths"] == 0, "跨版本或有未提交输入")
    fps, n = rec["fps"], rec["frames"]
    require(type(fps) is int and fps > 0 and type(n) is int and n > 0, "帧数或编码档无效")
    close(rec["seconds"], n/fps, .001)
    folder = path.parent
    log = folder / "Run.log"
    raw = log.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == rec["log_sha256"], "日志哈希不符")
    tags = read_log(raw.decode("utf-8-sig"))
    run = one(tags["Run"], "M1Run")
    require(run["build"] == build and int(run["fps"]) == fps and run["run"] == rec.get("run", run["run"]),
            "同场版本、场次或档位不符")
    require(not any("-nullrhi" in cmd for cmd in tags["engine"]), "NullRHI 不能作实机录像凭据")
    verify_run(tags, build, fps)
    verify_identity(tags, build)
    require(tags["Timing"][0]["rendered"] == "1", "无渲染")
    result = one(tags["Result"], "M1Result")
    require(int(result["frames"]) == n, "片长与运行记录不符")
    ev = tags["Event"]
    if "reset_frames" in rec:
        require(rec["reset_frames"] == [e["frame"] for e in ev if e["event"] == "Reset"], "复位帧不符")
    if "events" in rec:
        for a, b in zip(rec["events"], ev, strict=True):
            require(all(a[k] == b[k] for k in ("round", "event", "action", "frame", "hits", "damage",
                                               "t", "real", "d", "qi")), f"L{b['_line']} 录像事件不符")
    video = (folder / rec["video"]).resolve()
    require(video.parent == folder.resolve() and hash_file(video) == rec["sha256"], "原片路径或哈希不符")
    probe(video, rec)
    return rec, tags


def check_setup(tags):
    start = one(tags["Start"], "M1Start")
    require(re.fullmatch(r"(?:UEDPIE_\d+_)?L_Training", start["map"]), "地图不符")
    close(start["reach"], 110)
    header = one(tags["Contact"], "M1Contact")
    close(header["stop"], 66)
    close(header["reach"], 110)


def validate_events(tags):
    result = one(tags["Result"], "M1Result")
    n = int(result["frames"])
    ev = tags["Event"]
    require(ev and ev[-1]["_line"] < result["_line"], "事件缺失或汇总后仍有事件")
    for name in ("Event", "Lesson", "Input"):
        frames = [e["frame"] for e in tags[name]]
        require(frames == sorted(frames) and all(0 <= f < n for f in frames), f"{name} 帧越界或倒序")
    for e in ev:
        require(e["round"] >= 1 and e["id"] >= 0 and e["hits"] >= 0 and e["damage"] >= 0
                and 0 <= e["qi"] <= 100 and 0 <= e["t"] <= e["real"]+.00001, locate(e))
        close(math.dist(point(e["p"]), point(e["target"])), e["d"], .003)
        require(e["d"] >= 65.998, locate(e))


def locate(row):
    return f"Run.log:L{row['_line']} f{row['frame']}"


def key_seen(tags, event, key):
    index = {"H": 6, "F5": 7}[key]
    return tags["Sample"][event["frame"]]["keys"][index] == 1 and (
        key == "H" or event["source"] == "F5")


def reset_state(e):
    require((e["action"], e["hits"], e["damage"], e["id"], e["t"], e["real"], e["qi"])
            == ("Idle", 0, 0, 0, 0, 0, 50), f"{locate(e)} 复位状态不净")
    close(e["d"], 550)
    require(point(e["p"]) == (0, 350) and point(e["target"]) == (0, -200), "复位坐标不符")


def reset_sample(e, s, *, run=None, mode=None):
    """只核主动 F5。开场和专项的布置 Reset 允许在同帧设置不同场地。"""
    reset_state(e)
    require(e["event"]=="Reset" and e["source"]=="F5" and e["frame"]==s["frame"]
            and e["round"]==int(s["round"]) and vector(s["input"],8)[7]==1
            and vector(s["p"],3)==(*point(e["p"]),0) and point(s["target"])==point(e["target"])
            and s["action"]=="Idle" and s["stage"]==s["id"]==s["air"]==s["lock"]=="0"
            and float(s["t"])==float(s["real"])==float(s["vz"])==0 and float(s["capsuleZ"])==90
            and point(s["face"])==(0,-1) and point(s["axis"])==(0,0)
            and float(e["regen"])==0, f"{locate(e)} F5 同帧人靶、动作或出生状态不符")
    if run is not None:
        require(mode in ("Tutorial","Free") and s.get("run")==run and s.get("mode")==mode
                and s.get("lesson")==("0" if mode=="Free" else "1")
                and s.get("buffer")=="Idle" and s.get("qi") is not None and float(s["qi"])==e["qi"]
                and all(k in s and float(s[k])==0 for k in
                        ("pullCD","burstCD","dodgeCD","hits","damage","chain")),
                f"{locate(e)} F5 同帧模式、资源、冷却、计数、缓存或场次不符")


def point(raw):
    x, y = raw.strip("()").split(",")
    return float(x), float(y)


def measure(tags, frames):
    wall = one([x for x in tags["Profile"] if x["unit"] == "Wall"], "同场 M1Profile Wall")
    avg, p95, peak = (float(wall[k]) for k in ("avg", "p95", "max"))
    require(int(wall["n"]) == frames-1 and 0 < avg <= peak and 0 < p95 <= peak
            and math.isfinite(peak), "实测帧耗缺样或异常")
    result = tags["Result"][0]
    close(result["wallAvgMs"], avg, .001)
    close(result["wallP95Ms"], p95, .001)
    stats = f"Wall n={frames-1} avg={avg:g} P95={p95:g} ms"
    fixed = any(flag in cmd for cmd in tags["engine"] for flag in ("-usefixedtimestep", "-m1movie"))
    timing, run = tags["Timing"][0], tags["Run"][0]
    reported = float(timing["wallFps"])
    require(math.isfinite(reported) and reported > 0, "帧率异常")
    # Both milliseconds and wallFps are printed to three decimals.
    require((reported-.0005)*(avg-.0005) <= 1000 <= (reported+.0005)*(avg+.0005),
            "实测 FPS 与平均帧耗不符")
    if timing["rendered"] != "1" or timing["capture"] != "0" or run["fixed"] != "0" or fixed:
        return stats + f"  渲染={timing['rendered']} 固定步长={run['fixed']} 截图={timing['capture']}，缺实机帧率"
    return stats + f" 实测 {reported:g} FPS，须人工核对档位与波动"


def combo(events, tutorial):
    """Replay clean GD-06 totals, action ownership and the two combat clocks."""
    sequence = " ".join(e["action"]+"."+e["event"] for e in events)
    require(sequence == (TUTORIAL if tutorial else FINISH), "缺招、插招、重复或错序")
    hits = damage = number = 0
    start = arrive = pull = None
    for e in events:
        kind, action = e["event"], e["action"]
        if kind == "Start":
            start = e
            number += 1
            if action == "Burst":
                require(.099997 <= e["t"]-arrive["t"] <= 1.000003, "起崩不在接招窗")
        if kind == "PullStart":
            pull = e
            close(e["t"] - start["t"], .18, .00001)
            require(220 < e["d"] <= 800, "无有效牵引行程")
        if kind == "Arrive":
            arrive = e
            close(e["d"], 220)
            close(e["t"] - pull["t"], (pull["d"]-220)/3200, .00001)
            close(math.dist(point(e["target"]), point(pull["target"])), pull["d"]-220, .01)
        if kind == "DodgeEnd":
            close(e["t"] - start["t"], .28, .00001)
            require(220 < e["d"] <= 800 and e["d"] > start["d"], "后闪未拉开")
        if kind == "Hit":
            hits += 1
            damage += DAMAGE[action]
            if action == "Pull":
                require(e["frame"] == arrive["frame"] and e["t"] == arrive["t"], "到位与命中脱节")
            else:
                duration = dict(Punch1=.22, Punch2=.20, Punch3=.32, Burst=.28)[action]
                close(e["t"] - start["t"], duration, .00001)
                if action.startswith("Punch"):
                    require(e["d"] <= 136.002, "首测拳距越界")
                else:
                    require(e["d"] <= 346.002, "崩超出作用距离")
        require((e["id"], e["hits"], e["damage"]) == (number, hits, damage),
                f"{locate(e)} 动作号或累计命中伤害不符")
    require((hits, damage) == ((5, 185) if tutorial else (2, 85)), "轮末总数不符")
    require(events[-2]["frame"] == e["frame"] and events[-2]["t"] == e["t"], "连招与崩命中不同步")
    return f"轮{e['round']} {hits}击/{damage} {locate(e)}"


def continuous(tags, *, trace=False):
    """Allow H before/after first F5. An empty H bridge is never a free chain."""
    ev, result = tags["Event"], tags["Result"][0]
    ev = [e for e in ev if e["event"] not in ("DodgePush","DodgePlant")]
    rounds = []
    for e in ev:
        if e["event"] == "Reset":
            reset_state(e)
            if rounds:
                require((trace or key_seen(tags, e, "F5")) and e["frame"] > rounds[-1][-1]["frame"],
                        f"{locate(e)} 缺独立 F5")
            else:
                require(e["frame"] == 0, "缺开场")
            rounds.append([])
        require(rounds and e["round"] == len(rounds), f"{locate(e)} 轮号断裂")
        if rounds[-1]:
            prev = rounds[-1][-1]
            require(0 <= e["t"]-prev["t"] <= e["real"]-prev["real"]+.00001, "时钟倒退或战斗时间超前")
        rounds[-1].append(e)
    require((int(result["tutorial"]), int(result["free"]), int(result["rounds"])) == (1, 3, len(rounds)),
            "汇总与轮号不符")
    mode = one([e for e in ev if e["event"] == "Mode"], "H 切自由")
    require((trace or key_seen(tags, mode, "H")) and mode["action"] == "Idle", "缺 H 输入")
    free, reports = False, []
    for i, group in enumerate(rounds):
        actions = group[1:]
        if actions and actions[0] == mode:
            require(i == 1 and mode["hits"] == mode["damage"] == 0, "错误切换时机")
            free = True
            actions = actions[1:]
            if not actions:
                continue
        if i == 0 and actions and actions[-1] == mode:
            require((mode["hits"], mode["damage"]) == (5, 185), "H 清掉战果")
            free = True
            actions = actions[:-1]
        require(not i or free, "未切自由")
        reports.append(combo(actions, i == 0))
    require(len(reports) == 4, "缺少连续一教三练")
    lesson = [(int(row["step"]), row["frame"]) for row in tags["Lesson"]]
    anchors = [x for x in rounds[0] if x["event"] in ("Hit", "DodgeEnd", "Chain")]
    steps = [s for s, _ in lesson]
    require(steps in ([2,3,4,5,6,0], [2,3,4,5,6,1,0]), "教学跳步或残留")
    require(lesson[0][1] <= rounds[0][1]["frame"] and lesson[-1][1] == mode["frame"], "走近或 H 帧不符")
    require([f for _, f in lesson[1:5]] == [anchors[i]["frame"] for i in (2,3,4,6)],
            "教学与命中、闪避、拉近、收招不同帧")
    if 1 in steps:
        require(lesson[-2][1] == rounds[1][0]["frame"] < mode["frame"], "回教学帧不符")
    return reports


C3_STARTS = (127,140,168,169)


def physical(tags):
    # 任一集成版痕迹即要求实触。丢失 ArcEvent 不得回退到历史初筛。
    return any(c["geometry"]=="1" for c in tags.get("ContactCase",())) or any(
        tags.get(k) for k in ("ArcEvent","Arc","HillCourt","SourcePolicy")) or any(
        re.search(r"\s-m1(?:config|arc\b)",cmd) for cmd in tags.get("engine",()))


def front_hit(d, geometry):
    """仅用于四个正面地面首拳对照点，不是任意角度的命中公式。"""
    require(d in C3_STARTS,"未知 C3 首拳起距")
    return d in (127,140) if geometry else d-32-26<=110


def front_parts(d, row):
    close(row["fit"],d-32,.0001)
    end = int(row["end"])
    hit = front_hit(d,True)
    require(row["sector"]==str(int(front_hit(d,False))) and 0<=end<64 and
            (bool(end&1 or end.bit_count()>=2) if hit else end==0),f"C3-{d} 初筛或终点部位错误")
    return hit


def contact_matrix(text):
    """Contact 测试可直接跳过并返回 Success。仅核有逐招日志的正面四距子集。"""
    rows = re.findall(r"LogTemp: Display: M1C3 (.*)",text)
    if not rows:
        require(not re.search(r"(?i)\s-m1contacttest\b",text),"启用 Contact 但无 M1C3 明细")
        return False
    require("C3 disabled" not in text,"混合了启用和跳过 Contact 的记录")
    pending = {(hz,lock,d) for hz in (30,60,120) for lock in (0,1) for d in C3_STARTS}
    for line in rows:
        r = fields(re.findall(r"(\w+)=(\S+)",line))
        d = int(r["start"])
        if d not in C3_STARTS or r["punch"]!="1" or float(r["angle"]) or float(r["turn"]) or float(r["jump"])!=-1:
            continue
        key = int(r["hz"]),int(r["lock"]),d
        require(key in pending,f"重复或错号的 M1C3 {key}")
        pending.remove(key)
        hit = front_parts(d,r)
        close(r["d"],d-32,.0001)
        close(r["z"],0,.0001)
        # Contact 夹具多走 10 微秒，命中进入顿帧，落空走完余量。
        close(r["real"],.220010,1e-6)
        close(r["t"],.22 if hit else .220010,1e-6)
        require((int(r["hit"]),int(r["damage"]))==(int(hit),25*hit),f"M1C3 {key} 击数或伤害错误")
    require(not pending,f"缺 M1C3 正面首拳 {sorted(pending)}")
    return True


def contact_suite(text):
    """按 TrainingContactTests 的输入组合复算，单独核试装，绝不代签普通入口。"""
    require(contact_matrix(text),"缺 Contact 原始事件，测试可能跳过")
    cmd = one([s.lower() for s in text.splitlines() if "LogInit: Command Line:" in s],"启动行")
    build = one(re.findall(r"-m1build=(\S+)",cmd),"版本")
    require("-m1contacttest" in cmd.split() and re.findall(
            r"Test Completed\. Result=\{(\w+)\} Name=\{Contact\} Path=\{Doupo\.M1\.Contact\}",text)==["Success"],
            "Contact 未启用、重复或失败")
    def rows(label):
        return [fields(re.findall(r"(\w+)=(\S+)",line))
                for line in re.findall(r"LogTemp: Display: M1C3"+label+r" (.*)",text)]

    gaps = (66,82,95,108,127,140,141,142,143,168,169)
    angles = (0,-3,3,-5,5,-10,10,-15,15)
    keys = {(1,d,a,l,-1,0) for d in gaps for a in angles for l in (0,1)}
    keys |= {(p,d,a,0,-1,0) for p in (2,3) for d in gaps for a in angles if abs(a)!=3}
    keys |= {(1,140,0,l,-1,t) for l in (0,1) for t in (-90,-15,15,90)}
    keys |= {(1,d,0,l,j,0) for d in (95,108,127,130,135,138,140) for l in (0,1)
             for j in (.055,.275,.30,.32,.35,.48,.54,.56)}
    hz = (30,60,120)
    pending = {(f,k) for f in hz for k in keys}
    masks = {}
    for r in rows(""):
        p,d,a,l = (int(r[k]) for k in ("punch","start","angle","lock"))
        j,t = float(r["jump"]),float(r["turn"])
        key = (p,d,a,l,j,t)
        item = int(r["hz"]),key
        require(item in pending,f"C3 重复或意外输入 {item}")
        pending.remove(item)
        sector,end,swept = mask = tuple(int(r[k]) for k in ("sector","end","swept"))
        require(sector in (0,1) and 0<=end<64 and 0<=swept<64 and masks.setdefault(key,mask)==mask,
                f"C3 掩码越界或跨档不一致 {item}")
        hit = int(sector and (end&1 or end.bit_count()>=2))
        require(int(r["hit"])==hit and int(r["damage"])==hit*(25,30,45)[p-1],f"C3 终点或伤害不符 {item}")
        if p==1 and a==t==0 and j==-1:
            require(hit==int(d<=141),f"正面实触临界错 {item}")
        if j==.35 and d in (108,127,140):
            require(hit==int(d==127) and (d!=108 or (swept and not end)),f"跨落地单次实触错 {item}")
    require(not pending,f"C3 缺 {len(pending)} 组实触明细")
    require(Counter((int(r["hz"]),int(r["lock"]),int(r["hits"]),int(r["damage"]),float(r["d"]))
                    for r in rows("Combo"))==Counter((f,l,3,100,66) for f in hz for l in (0,1)),
            "三档锁定、自由三拳不全")
    require(Counter((int(r["hz"]),int(r["hit"])) for r in rows("Rock"))==
            Counter((f,0) for f in hz),"缺三档隔岩落空")
    if "-m1arc" in cmd.split():
        for label,count in (("Compressed",45),("Air",18)):
            # Yield1 早于 5383206 的空中压缩回读，只作为历史试件对照。
            if label=="Air" and build=="13b817af1eb0c0100d296e8b401b9f735a3fc423" and not rows(label):
                print("历史 Yield1 缺 M1C3Air，18 组空中压缩回读未验")
                continue
            r = one(rows(label),label)
            require(int(r["count"])==count and 0<=float(r["peak"])<.01,f"C3 {label} 回读异常")
    print("C3 30/60/120 Hz 各",len(keys),"组，含正面四距、跨落地、六组三拳和三档隔岩")
    print("仅专项复算，未签普通入口、版本或画面",build,
          "dirty",int("-m1dirty" in cmd.split()))


def punch_arc(tags, event, air):
    arc = one([a for a in tags["ArcEvent"] if int(a["round"])==event["round"]
               and int(a["id"])==event["id"]],"首拳终点实触")
    require(int(arc["frame"])==event["frame"] and arc["event"]==event["event"]
            and int(arc["air"])==int(air),"实触错帧、错事件或起手状态错误")
    for k in ("t","real"):
        close(arc[k],event[k],1e-6)
    return arc


def special(case, variant, ev, tags):
    """Reject contradictions in a marked clip. Return a locator, never a visual verdict."""
    name = variant.rsplit(".", 1)[0] if case in VIEWS else variant

    def find(kind, action=None):
        return [e for e in ev if e["event"] == kind and (not action or e["action"] == action)]

    def get(kind, action=None):
        return one(find(kind, action), kind + (action or ""))

    def ordered(*rows):
        require(all(x["_line"] < y["_line"] and x["frame"] <= y["frame"]
                    for x, y in zip(rows, rows[1:])), "事件顺序不符")

    if case == "A4":
        reset = one([e for e in find("Reset") if e["frame"] > 0], "主动复位")
        require(key_seen(tags, reset, "F5"), "缺 F5")
        reset_state(reset)
        before = [e for e in ev if e["frame"] < reset["frame"]]
        require(before and before[-1]["round"] == reset["round"]-1, "缺前一轮")
        after = [e for e in ev if e["frame"] > reset["frame"]]
        require(after and after[0]["action"] == "Pull" and after[0]["event"] == "Start"
                and after[0]["id"] == 1 and after[0]["round"] == reset["round"]
                and after[0]["hits"] == after[0]["damage"] == 0, "缺复位后重新出招")
        require(not any(e is not reset and e["frame"] == reset["frame"] for e in ev), "复位同帧残留")
        require(after[0]["frame"] == reset["frame"]+1, "缺紧接 F5 的首帧重练")
        hit = one([e for e in after if e["event"] == "Hit" and e["action"] == "Pull"], "重练命中")
        arrive = one([e for e in after if e["event"] == "Arrive"], "重练到位")
        ordered(after[0], arrive, hit)
        require(hit["frame"] == arrive["frame"] and hit["id"] == arrive["id"] == 1 and
                hit["hits"] == 1 and hit["damage"] == 30, "重练结算异常")
        last = before[-1]
        pre = tags["Sample"][reset["frame"]-1]
        if name == "air":
            require(pre["air"] == "1", "缺空中快照")
        elif name in ("travel","stop","windup","dodge"):
            require(pre["action"] == dict(travel="Pull",stop="Pull",windup="Burst",dodge="Dodge")[name],
                    "复位前状态不符")
        if name == "former":
            close(math.dist(vector(pre["p"],3)[:2], (0, -200)), 0)
            require(point(last["target"]) != (0, -200), "旧桩未移开")
        else:
            expected = dict(air="Jump Apex", travel="PullStart", stop="Hit", windup="Start", dodge="Start")
            require(last["event"] in expected[name].split(), "复位前分支不符")
            if name != "air":
                require(last["action"] == dict(travel="Pull", stop="Pull", windup="Burst", dodge="Dodge")[name],
                        "复位前动作不符")
        require(reset.get("from") == name, "缺 Reset 的 from=复位前实际状态")
        return reset

    require(len({e["round"] for e in ev}) == 1 or case == "B8", "片段跨轮")
    if case == "B5":
        arrive = get("Arrive", "Pull")
        if name == "expired":
            ordered(arrive, get("Expired"))
            require(not find("Start", "Burst") and not find("Chain"), "过期仍放崩")
        else:
            start, hit = get("Start", "Burst"), get("Hit", "Burst")
            pulled = get("Hit", "Pull")
            ordered(arrive, pulled, start, hit)
            require(pulled["frame"] == arrive["frame"] and pulled["id"] == arrive["id"]
                    and start["id"] == pulled["id"]+1, "牵引与起崩错号")
            close(hit["t"]-start["t"], .28, .00001)
            gap = start["t"] - arrive["t"]
            if name in ("earliest", "1.00", "1.01"):
                close(gap, .1 if name == "earliest" else float(name), .00001)
            require(.1-.00001 <= gap and len(find("Chain")) == int(gap <= 1.000001), "接招窗口错误")
            require(hit["id"] == start["id"] and hit["hits"] == arrive["hits"]+2
                    and hit["damage"] == arrive["damage"]+85, "缺两次独立结算")
            if find("Chain"):
                require(get("Chain")["frame"] == hit["frame"], "Chain 错帧")
        if name in ("buffered", "expired", "replace"):
            inputs = [{"key": {3: "LMB", 7: "2"}[s["keys"][4]], "frame": s["frame"],
                       "real": tags["Sample"][s["frame"]-1]["real"]}
                      for s in tags["Sample"][ev[0]["frame"]:ev[-1]["frame"]+1]
                      if s["frame"] and s["keys"][4] in (3, 7)]
            press = one([e for e in inputs if e["key"] == "2"], "按 2")
            age = (get("Expired") if name == "expired" else start)["real"]-float(press["real"])
            require(age > .4 if name == "expired" else 0 < age <= .400001, "缓存真实秒不符")
            if name == "replace":
                require(any(e["key"] == "LMB" and e["frame"] <= press["frame"] for e in inputs)
                        and not find("Start", "Punch1"), "缺缓存覆盖")
        return arrive

    if case == "B8":
        if name == "retry":
            require(find("Break") or find("Interrupted") or find("Miss"), "缺失误")
            failure = next(e for e in ev if e["event"] in ("Break", "Interrupted", "Miss"))
            ordered(failure, get("Chain"))
            require(failure["round"] == get("Chain")["round"], "跨轮补练")
            return failure
        if name == "reset":
            reset = one([e for e in find("Reset") if e["frame"] > 0], "主动复位")
            require(key_seen(tags, reset, "F5"), "缺 F5")
            reset_state(reset)
            ordered(reset, get("Chain"))
            return reset
        mode = get("Mode")
        require(key_seen(tags, mode, "H") and any(x["frame"] == mode["frame"] and
                x["step"] == ("0" if name == "free" else "1") for x in tags["Lesson"]), "H 目标步骤不符")
        before = tags["Sample"][mode["frame"]-1]
        require(int(before["round"]) == mode["round"] and point(before["target"]) == point(mode["target"])
                and math.dist(vector(before["p"],3)[:2], point(mode["p"])) < .002, "H 移位")
        return mode

    if case in ("B9", "C6"):
        jump, apex, land = get("Jump"), get("Apex"), get("Land")
        ordered(jump, apex, land)
        for row, dt, z in ((jump,0,0), (apex,.275,90), (land,.55,0)):
            close(row["t"]-jump["t"], dt, .00001)
            close(row["z"], z)
        require(not find("Start", "Dodge") and not find("DodgeEnd"), "空闪或落地补闪")
        if name == "denied":
            ordered(jump, get("AirDodgeDenied"), land)
        if name in ("move", "idle"):
            moved = math.dist(point(jump["p"]), point(land["p"]))
            require(moved > 0 if name == "move" else moved == 0, "空中位移不符")
        if name == "rim":
            close(math.hypot(*point(land["p"])), 560)
        if name == "post":
            close(land["d"], 66)
        if name == "pull":
            seq = [e for e in ev if e["action"] in ("Pull","Burst") and e["event"] not in ("Apex","Land")]
            combo(seq, False)
            for e, dt in zip(seq, (.1, .28, .383125, .383125, .483125, .763125, .763125), strict=True):
                close(e["t"]-jump["t"], dt, .00001)
            ordered(seq[4], land, seq[5])
        if name in ("punch","burst","over","landAttack","attack"):
            start = get("Start")
            ordered(jump, start, land)
            action = dict(punch="Punch1", pull="Pull", burst="Burst", over="Punch1",
                          landAttack="Punch1").get(name, start["action"])
            require(start["action"] == action and action in DAMAGE, "空中动作错号")
            outcome = one(find("Hit")+find("Miss"), "单次结算")
            require(outcome["action"] == action and outcome["id"] == start["id"], "落地重起招")
            ordered(start, outcome)
            close(outcome["t"]-start["t"], .22 if action=="Punch1" else .28, .00001)
            if name in ("over","landAttack") and physical(tags):
                # 实触分支不发旧白模的 OverPost。140 空中起拳即使跨落地也不补判。
                arc = punch_arc(tags,outcome,True)
                close(start["d"],140)
                close(outcome["d"],108)
                close(arc["fit"],108)
                require(arc["sector"]=="1" and arc["end"]=="0" and outcome["event"]=="Miss"
                        and (outcome["hits"],outcome["damage"])==(start["hits"],start["damage"]),
                        "B9 空拳实触或伤害错误")
                if name=="over":
                    ordered(outcome,land)
                    require(float(outcome["z"])+100>160,"缺高位挥空")
                else:
                    ordered(land,outcome)
                    require(land["id"]==start["id"],"落地重起招")
                    close(outcome["z"],0)
            elif name == "over":
                ordered(get("OverPost"), outcome)
                require(outcome["event"] == "Miss" and float(outcome["z"])+100 > 160, "缺越顶挥空")
                ordered(outcome, land)
            elif name == "landAttack":
                ordered(land, outcome)
                require(outcome["event"] == "Hit" and land["id"] == start["id"], "缺落地命中")
            elif name in ("burst", "punch"):
                ordered(outcome, land)
                require(outcome["event"] == "Hit", "空中未命中")
                if name == "burst":
                    close(outcome["t"]-jump["t"], .38, .00001)
        return jump

    if case == "C3":
        start = get("Start","Punch1")
        contact = one(find("Hit")+find("Miss"), "首拳结算")
        ordered(start, contact)
        d = int(name)
        close(start["d"], d)
        close(contact["d"], d-32)
        close(contact["t"]-start["t"], .22, .00001)
        geometry = physical(tags)
        hit = front_hit(d,geometry)
        require(contact["id"] == start["id"] and contact["action"] == "Punch1"
                and contact["event"] == ("Hit" if hit else "Miss"), f"C3-{d} 首拳结算不符")
        if geometry:
            arc = punch_arc(tags,contact,False)
            front_parts(d,arc)
            require((contact["hits"]-start["hits"],contact["damage"]-start["damage"])==
                    (int(hit),25*hit),f"C3-{d} 结算增量错误")
        return contact

    if case == "C5":
        start, end = get("Start","Dodge"), get("DodgeEnd")
        ordered(start, end)
        require(start["id"] == end["id"], "闪避错号")
        cues = [e for e in ev if e["event"] in ("DodgePush","DodgeBlock","DodgePlant")]
        if cues or (tags["Run"] and tags["Run"][0]["build"] != "b7213ee0e64246ae47618f2b83302b957cc4603a"):
            require(all(e["id"] == start["id"] and e["action"]=="Dodge" for e in cues), "闪避事件串号")
            if name == "blocked" and math.dist(point(start["p"]),point(end["p"])) < .001:
                ordered(start, get("DodgeBlock"), end)
                require(len(cues)==1, "原地受阻仍蹬离、落脚")
            elif name != "blocked":
                push, plant = get("DodgePush"), get("DodgePlant")
                ordered(start,push,plant,end)
                require(len(cues)==2 and push["t"]-start["t"]>.28/17, "未压重心或乱序")
                close(plant["t"]-start["t"],.28*14/17,.00001)
                close(math.dist(point(plant["p"]),point(start["p"])),retreat(.28*14/17),.002)
        close(end["t"]-start["t"], .28, .00001)
        moved = math.dist(point(start["p"]), point(end["p"]))
        if name == "blocked":
            require(moved < 450, "未截短")
        elif name in ("lock","free","combo","pull"):
            close(moved, 450, .01)
            require(end["d"] > start["d"], "未后撤")
        if name in ("lock","free","combo","pull","blocked"):
            window = tags["Sample"][start["frame"]:end["frame"]+1]
            require(window[0]["keys"][:4] == (-1,0,0,1), "非 S+Space")
            previous = point(start["p"])[1]
            for s in window:
                x,y,_ = vector(s["p"],3)
                close(x, point(start["p"])[0])
                require(previous-.001 <= y <= point(end["p"])[1]+.001, "后闪倒移或过冲")
                previous = y
                require(0 <= float(s["lag"]) <= 30.001, f"f{s['frame']} 闪避跟随偏差异常")
                if name in ("lock","free"):
                    require(int(s["lock"]) == int(name=="lock"), "锁定状态错")
                require(point(s["face"])[1] < -.999 and point(s["axis"])[1] > .999,
                        f"f{s['frame']} 后闪转背或轴反向")
        if name == "combo":
            ordered(get("Hit","Punch3"), start)
        if name == "pull":
            ordered(end, get("Start","Pull"))
        return start
    return ev[0]  # Remaining cases have locators only.


def vector(raw, count):
    v = tuple(map(float, raw.strip("()").split(",")))
    require(len(v) == count and all(map(math.isfinite, v)), "无效向量")
    return v


def verify_identity(tags, build):
    """Do not join the movie written by Training.ps1 to a different LogRun GUID."""
    cmd = one(tags["engine"], "启动参数")
    run = one(tags["Run"], "M1Run")
    guid = one(re.findall(r"-m1runid=(\S+)",cmd), "启动场次")
    require(re.fullmatch("[0-9a-f]{32}",guid) and run["run"].lower()==guid,
            f"启动场次 {guid} 与 M1Run {run['run']} 不同，不能绑定原片")
    require(tags["closed"] and "-m1dirty" not in cmd and "-m1art27original" not in cmd
            and one(re.findall(r"-m1build=(\S+)",cmd),"启动版本")==build
            and one(re.findall(r"-fps=(\d+)",cmd),"启动档位")==run["fps"]
            and ("-nullrhi" in cmd)==(run["nullrhi"]=="1")
            and ("-usefixedtimestep" in cmd)==(run["fixed"]=="1"), "未正常退出或启动参数不符")


def verify_run(tags, build, fps):
    check_setup(tags)
    validate_events(tags)
    run = one(tags["Run"], "M1Run")
    require(run["build"] == build and run["dirty"] == "0" and int(run["fps"]) == fps
            and run["run"] and run["source"] == "FPlatformTime", "版本、修改、场次或档位异常")
    return verify_trace(tags, run, fps)


def verify_trace(tags, run, fps):
    n = trace_frames(tags,run,fps)
    verify_starts(tags)
    return measure(tags,n)


def trace_frames(tags, run, fps):
    """公共逐帧核验。标准回放要求每次攻击起招，B7 专项单独核逐次拒绝。"""
    n = int(tags["Result"][0]["frames"])
    timing = one(tags["Timing"], "M1Timing")
    require(int(timing["frames"]) == n and int(timing["intervals"]) == n-1
            and timing["timer"] == run["source"] and timing["capture"] in ("0","1")
            and (run["nullrhi"], timing["rendered"]) in (("1","0"), ("0","1"))
            and run["fixed"] in ("0","1"), "时钟或渲染来源不符")
    sm = tags["Sample"]
    require(len(sm) == n, "缺逐帧 -Trace")
    state = any("near_lock_yaw_deg" in row for row in tags["HillCourt"]) or any("pullCD" in s for s in sm)
    for f, s in enumerate(sm):
        s["keys"] = vector(s["input"], 8)
        x, y, z = vector(s["p"], 3)
        target = point(s["target"])
        vector(s["eye"], 3)
        require(s["frame"] == f and math.hypot(x,y) <= 560.001 and math.hypot(*target) <= 574.001
                and math.dist((x,y), target) >= 65.999 and 0 <= z <= 90.001, f"f{f} 漏帧或越界")
        close(s["capsuleZ"], 90+z)
        if f and s["round"] == sm[f-1]["round"] and run["fixed"] == "1":
            close(float(s["real"])-float(sm[f-1]["real"]), 1/fps, .00001)
    serial = Counter()
    prior = None
    for e, detail in zip(tags["Event"], tags["Detail"], strict=True):
        f, r = e["frame"], e["round"]
        serial[r] += 1
        s = sm[f]
        require(detail["event"] == e["event"] and int(detail["round"]) == r == int(s["round"])
                and detail["frame"] == f and int(detail["serial"]) == serial[r],
                f"{locate(e)} 事件与逐帧或序号不一致")
        if prior and prior["round"] == r:
            require(0 <= e["t"]-prior["t"] <= e["real"]-prior["real"]+.00001, "轮内时钟倒退")
        else:
            require(e["event"]=="Reset" and r == (prior["round"]+1 if prior else 1), "轮号不连续")
        prior = e
        if run["fixed"] == "1":
            require(-.00001 <= float(s["real"])-e["real"] <= 1/fps+.00001, "事件时刻与帧号不符")
        e.update(z=float(detail["z"]), source=detail["source"])
        if e["event"]=="Reset" and e["source"]=="F5":
            reset_sample(e,s,run=run["run"] if state else None,mode=sm[f-1].get("mode") if f else None)
            require(e["z"]==0 and point(detail["facing"])==point(s["face"]),
                    f"{locate(e)} F5 高度或朝向错位")
        if "from" in detail:
            e["from"] = detail["from"]
    for key, kind, index in (("H","Mode",6), ("F5","Reset",7)):
        require([s["frame"] for s in sm if s["keys"][index]] ==
                [e["frame"] for e in tags["Event"] if e["event"] == kind and
                 (key == "H" or e["source"] == "F5")], f"{key} 输入与事件不符")
    require(tags["Event"][0]["source"] == "entry", "非开场记录")
    return n


def verify_starts(tags):
    sm = tags["Sample"]
    if not tags["Case"] or tags["Motion"]:
        inputs = [s for s in sm if s["keys"][4]]
        starts = [e for e in tags["Event"] if e["event"]=="Start" and e["action"] in DAMAGE]
        for press, start in zip(inputs, starts, strict=True):
            code = {"Pull":6, "Burst":7}.get(start["action"], 3)
            f = press["frame"]
            require(press["keys"][4] == code and f <= start["frame"] and
                    int(press["round"]) == start["round"] and f > 0 and
                    -.00001 <= start["real"]-float(sm[f-1]["real"]) <= .40001, "攻击错键或过期")

SLOTS = ("C6-Free C6-LockMove B9-PullBurst B9-Burst B9-High B9-LandFist "
         "C5-FreeBack C5-LockBack C5-Left C5-Right C5-Neutral C5-Blocked A4-AirReset "
         "B9-Rim B9-Post B9-Deny C3-127 C3-140 C3-168 C3-169 C4-550 C4-220 C4-170 C5-Forward").split()
VARIANTS = ("idle move pull burst over landAttack free lock side side neutral blocked "
            "air rim post denied 127 140 168 169 550 220 170 forward").split()


def pull_fixture(slot, ev, part, tags):
    """Additional CL-12 case names after ART-27. H during travel must preserve the cast."""
    if slot=="B3-Pass":
        expiry = ev[-1]
        require(expiry["event"]=="Interrupted" and 1 < expiry["t"]-ev[-2]["t"] <=
                1+1/int(tags["Run"][0]["fps"])+.00001, "缺未接崩的超时事件")
        ev = ev[:-1]
    sequence = {
        "B3-Pass":"Reset Start PullStart Mode Arrive Hit",
        "B3-Clip":"Reset Start PullStart Blocked Miss",
        "B3-Near":"Reset Start Near Hit",
        "A4-ResetPull":"Reset Start PullStart Reset",
    }
    require(" ".join(e["event"] for e in ev)==sequence[slot], f"{slot} 事件缺失或额外结算")
    _, start, cast, *tail = ev
    end = tail[-1]
    require(all(e["action"]=="Pull" and e["id"]==1 for e in ev if e["event"]!="Reset"), slot)
    close(cast["t"]-start["t"],.18,.00001)
    if slot=="A4-ResetPull":
        prior = tags["Sample"][end["frame"]-1]
        reset_state(end)
        require(key_seen(tags,end,"F5") and end["round"]==start["round"]+1 and
                prior["action"]=="Pull" and -200<point(prior["target"])[1]<130, "未在牵引中复位")
        require(all(s["id"]=="0" and point(s["target"])==(0,-200)
                    for s in part if s["frame"]>=end["frame"]), "复位后仍在牵引")
        return end
    if slot=="B3-Near":
        for e in (start,cast,end):
            close(e["d"],170)
            require(e["p"]==start["p"] and e["target"]==start["target"], "近身发生位移")
        require(cast["frame"]==end["frame"], "近身错帧")
        return cast
    success = slot=="B3-Pass"
    x = 115 if success else 75
    require(point(start["p"])==(x,20) and point(start["target"])==(x,-530), "B3 起点错")
    y = -200 if success else -355+(93*15-26*math.hypot(50,93))/50
    previous = -530
    for s in part:
        tx,ty = point(s["target"])
        require(tx==x and previous-.001<=ty<=y+.001 and vector(s["p"],3)[:2]==(x,20), "穿岩、倒退或偏轴")
        previous = ty
    close(previous,y,.001)
    close(point(end["target"])[1],y,.001)
    if success:
        mode, arrive, hit = tail
        before = tags["Sample"][mode["frame"]-1]
        require(key_seen(tags,mode,"H") and point(before["target"])==point(mode["target"])
                and hit["frame"]==arrive["frame"], "H 中断或瞬移")
        close(arrive["t"]-cast["t"],330/3200,.00001)
        close(mode["qi"]-float(mode["regen"]),30)
    else:
        close(end["t"]-cast["t"],(y+530)/3200,.00001)
    return ev[-2]


def motion(tags, fps, retry=False, entry=False):
    """CL-12 fixtures. Never count a fixture reset as an F5 or a full A4."""
    sm = tags["Sample"]
    slots = SLOTS
    if len(tags["Case"])>24:
        slots = SLOTS + ["B3-Pass","B3-Clip","B3-Near","A4-ResetPull"]
    if retry:
        slots = slots + ["C5-Double","C5-RimRetry"]
    if entry:
        require(retry and len(slots)==30, "缺前 30 组")
        slots += ("A4-Qi A4-Arrive A4-Wave A4-Step B6-BackBurst B2-RefuseCast "
                  "C4-Orbit C5-InstantPull B2-BurstCancel").split()
    cuts = (12,27,30,31,32,33) if entry else (12,27)
    geometry = physical(tags)
    cases = tags.get("ContactCase",[])
    if cases:
        require([int(c["slot"]) for c in cases]==[16,17,18,19],"M1ContactCase 缺失、重复或错序")
    elif geometry:
        print("缺 M1ContactCase 槽尾对照，仅按 ArcEvent 与 Motion 复核实触")
    require(len(sm) == 2*len(slots)*fps and int(tags["Result"][0]["rounds"]) ==
            len(slots)+sum(c<len(slots) for c in cuts), "专项时长或轮数不符")
    reports = []
    for i, (slot, tag, summary) in enumerate(zip(slots, tags["Case"], tags["Motion"], strict=True)):
        a, b = i*2*fps, (i+1)*2*fps-1
        case, name = slot[:2], VARIANTS[i] if i<24 else slot[3:]
        require(tag["case"] == slot and tag["placement"] == "fixture" and tag["side"] in ("0","1")
                and (int(tag["first"]), int(tag["last"])) == (a,b), f"{slot} 缺段或错号")
        ev = [e for e in tags["Event"] if a <= e["frame"] <= b]
        part = sm[a:b+1]
        r = i+1+sum(c<i for c in cuts)
        require(ev and ev[0]["event"] == "Reset" and ev[0]["frame"] == a and
                ev[0]["source"] == ("entry" if i == 0 else "fixture") and
                int(tag["round"]) == r and all(e["round"] == r for e in ev if i not in cuts), slot)
        hits = damage = 0
        for e in ev:
            if i in (31,32) and e["event"]=="Reset":
                hits = damage = 0
            if e["event"] == "Hit":
                hits += 1
                damage += DAMAGE[e["action"]]
            require((e["hits"],e["damage"]) == (hits,damage), f"{slot} 重复或漏结算")
        expected = 2 if i==2 else int(i in (3,7,24,26,30,31,32,33,35,37,38) or (i==5 and not geometry))
        if case=="C3":
            expected = int(front_hit(int(name),geometry))
            start = one([e for e in ev if e["event"]=="Start"],slot)
            require(start["frame"]==a+round(.4*fps) and sm[start["frame"]]["keys"][4]==3,
                    f"{slot} 首拳输入错键或错帧")
            if cases:
                c = cases[i-16]
                event = one([e for e in ev if e["event"] in ("Hit","Miss")],slot)
                end = int(punch_arc(tags,event,False)["end"]) if geometry else 0
                require([int(c[k]) for k in ("geometry","sector","end","expected","actual")]==
                        [int(geometry),int(front_hit(int(name),False)),end,expected,hits],
                        f"{slot} M1ContactCase 与实触事件不符")
        require(hits == expected and
                [int(summary[k]) for k in ("slot","frame","round","hits","expectedHits","errors")]
                == [i,b,int(part[-1]["round"]),hits,hits,0], f"{slot} 汇总不符")
        close(summary["d"], math.dist(vector(part[-1]["p"],3)[:2],point(part[-1]["target"])))
        if i>=28:
            anchor = ev[0] if i==36 else ev[1]
        elif i>=24:
            anchor = pull_fixture(slot,ev,part,tags)
        elif case == "A4":
            jump, reset = ev[1:]
            require(jump["event"] == "Jump" and reset["event"] == "Reset" and reset["round"] == r+1
                    and key_seen(tags,reset,"F5") and sm[reset["frame"]-1]["air"] == "1", "空中复位错")
            reset_state(reset)
            require(all(s["air"] == "0" and s["id"] == "0" and vector(s["p"],3) == (0,350,0)
                        for s in sm[reset["frame"]:b+1]), "复位有残留")
            anchor = reset
        elif case == "C4":
            for s in part:
                close(math.dist(vector(s["p"],3)[:2],point(s["target"])), int(name))
                require(int(s["lock"]) == int(s["frame"] >= a+fps), "锁定机位不符")
            anchor = ev[0]
        else:
            anchor = special(case, name, ev, tags)
        if case in ("B9","C6"):
            require(sm[anchor["frame"]]["keys"][2] == 1 and
                    sm[anchor["frame"]]["lock"] == str(int(i in (1,3))), f"{slot} Ctrl 或锁定错")
            for s in part:
                u = max(0., min(1., (float(s["t"])-anchor["t"])/.55))
                close(vector(s["p"],3)[2], 360*u*(1-u), .005)
            if name == "denied":
                denied = one([e for e in ev if e["event"]=="AirDodgeDenied"], "拒绝")
                require(sm[denied["frame"]]["keys"][3] == 1, "无空格")
            if name in ("landAttack","over"):
                start = one([e for e in ev if e["event"]=="Start"], "首拳")
                close(start["t"], math.floor((.65 if name=="landAttack" else .355)*fps+.5)/fps, .00001)
                require(sm[start["frame"]]["keys"][4] == 3, "缺左键")
        if case == "C5" and i<28:
            end = one([e for e in ev if e["event"]=="DodgeEnd"], "闪避结束")
            dx,dy = (p-q for p,q in zip(point(end["p"]),point(anchor["p"])))
            close(dx, -450 if i==8 else 450 if i==9 else 0)
            close(dy, 450 if i in (6,7) else -450 if i in (10,23) else 0)
            expected = {8:(0,-1),9:(0,1),10:(0,0),23:(1,0)}.get(i,(-1,0))
            require(sm[anchor["frame"]]["keys"][:4] == (*expected,0,1), "闪避输入错")
            if i == 7:
                special(case, "pull", ev, tags)
                require(ev[-1]["action"]=="Pull" and ev[-1]["event"]=="Hit", "后闪未拉中")
        keyframes = " ".join(f"{e['event']}@{e['frame']}" for e in ev if e["event"]!="Reset")
        mode = (" 实触" if physical(tags) else " 历史初筛") if case=="C3" else ""
        reports.append(f"{slot} f{a}–{b} 轮{anchor['round']} {locate(anchor)} {keyframes}{mode}")
    return reports


def telemetry(text, label):
    return [fields(re.findall(r"(\w+)=(\S+)", line)) for line in text.splitlines()
            if "LogAutomationController: "+label+" " in line]


def check_court(text):
    # ART-27 2578558 +Y 40 once (03116a6). Only L's outer corner and adjacent
    # edge can be limiting. All vertices of C/R have radius below 489.
    laps = telemetry(text,"M1Lap")
    require(len(laps)==6, "缺双向三档 M1Lap")
    for hz in (30,60,120):
        for sign in (-1,1):
            lap = one([r for r in laps if int(r["hz"])==hz and int(r["sign"])==sign], "M1Lap")
            step = 600/546/hz
            margin = math.inf
            for i in range(1,math.ceil(math.tau/step)+1):
                angle = sign*min(math.tau, i*step)
                x, y = 546*math.sin(angle)+370, 546*math.cos(angle)+325
                u = min(1.,max(0.,(48*x-45*y)/(48**2+45**2)))
                margin = min(margin, math.hypot(x-48*u,y+45*u)-40)
            close(lap["margin"], margin, .001)
            close(lap["drift"],0,.01)
    # First contact with C's sloping edge (10,-448) -> (60,-355).
    stop = -355+(93*15-26*math.hypot(50,93))/50
    paths = telemetry(text,"M1Path")
    require(len(paths)==2, "缺 M1Path 正反例")
    for x in (75,115):
        row = one([r for r in paths if int(r["x"])==x], f"M1Path {x}")
        close(row["y"],stop if x==75 else -200,.001)
        require((int(row["blocked"]),int(row["hit"])) == (int(x==75),int(x==115)), "B3 穿岩或漏拉")
    print(f"A2 R546 双向三档采样余量和终点符合，B3 X=75 停 Y={stop:.5f}，X=115 停 Y=-200。")


def retreat(t):
    # GD-08 / ANIM-03 speed envelope. Integrate acceleration, cruise and braking.
    load = .28/17
    peak = 450/(.185-load/2)
    def ramp(u):
        return u**3*(1-u/2)
    if t <= load:
        return 0.
    if t < .09:
        return peak*(.09-load)*ramp((t-load)/(.09-load))
    if t < .18:
        return peak*(t-.045-load/2)
    return 450-peak*.10*ramp((.28-t)/.10)


def check_current(text):
    cross, back = telemetry(text,"M1Cross"), telemetry(text,"M1Retreat")
    require(len(cross)==15 and len(back)==2*sum(math.ceil(.28*h)+1 for h in (30,60,120)),
            "B9/C5 明细缺失或重复")
    for hz in (30,60,120):
        rows = [r for r in cross if int(r["hz"])==hz]
        for i,(row,kind,t) in enumerate(zip(rows, ("Jump","Apex","Start","Land","Hit"),
                                           (0,.275,.35,.55,.57), strict=True)):
            require((int(row["seq"]),row["kind"],int(row["id"]),int(row["hits"])) ==
                    (i,kind,int(i>=2),int(i==4)), "跨落地错序或重判")
            close(row["t"],t,.000001)
            close(row["z"],max(0,360*t/.55*(1-t/.55)),.0001)
        for lock in (0,1):
            frames = [r for r in back if int(r["hz"])==hz and int(r["lock"])==lock]
            times = sorted([.28/17,.28]+[i/hz for i in range(1,math.ceil(.28*hz))])
            for i,(r,t) in enumerate(zip(frames,times,strict=True)):
                require(int(r["frame"])==i and int(r["plants"])==int(t>=14*.28/17), "制动错帧")
                close(r["faceY"],-1,.001)
                close(r["t"],t,.000001)
                close(r["travel"],retreat(t),.001)
    print("三档跨落地顺序与受击数、锁定和自由后闪逐帧逻辑朝向及制动符合。")


def check_rules(text, court=False, build=None, retry=False, entry=False):
    exits = re.findall(r"RequestExitWithStatus\(1, (\d+), FEngineLoop::Tick.GScopedTestExit\)",text)
    require(exits == ["0"] and "LogCore: Engine exit requested" in text, "缺正常退出记录")
    tags = read_log(text)
    for ver,dirty in sorted({(r["build"],r["dirty"]) for r in tags["Run"]}):
        print(f"PIE build={ver} dirty={dirty}")
    if build:
        cmd = one(tags["engine"], "启动参数")
        require(re.fullmatch("[0-9a-f]{40}",build) and "-m1dirty" not in cmd
                and "-m1art27original" not in cmd and re.findall(r"-m1build=(\S+)",cmd)==[build]
                and len(tags["Run"])==len({r["run"] for r in tags["Run"]})==(3 if entry else 2)
                and all(r["build"]==build and r["dirty"]=="0" for r in tags["Run"]), "规则跨版本或未提交")
    tests = re.findall(r"Test Completed\. Result=\{(\w+)\} Name=\{(\w+)\} Path=\{(Doupo\.[^}]+)\}", text)
    expected = {"Doupo.Core.CombatRules"} | {"Doupo.M1."+s for s in
                "Boundaries Editor Flight PIE Practice Prompts Recovery Training".split()}
    require(all(status == "Success" and path.endswith("."+name) for status,name,path in tests)
            and all(sum(t[2] == path for t in tests) == 1 for path in expected), "九项失败、重复或缺失")
    for key, pattern in [
        ("M1Boundary", f"reset={60 if retry else 50} through=1 dodge=450 pull=8 chain=1/0 buffer=3"),
        ("M1Practice", "arcs=1 break=1 expired=1 recovered=1 resets=1 chains=2"),
        ("M1PIE Ctrl", "landed=0.550000"), ("M1PIE", "steps=5 hits=5 damage=185 chains=1")]:
        pie = key.startswith("M1PIE")
        prefix = key + (" session=" if pie else " hz=")
        rows = [line.split(prefix,1)[1].strip() for line in text.splitlines() if prefix in line]
        require(sorted(rows) == sorted(f"{h} {pattern}" for h in ((1,2) if pie else (30,60,120))), key)
    rows = re.findall(r"M1Case case=C3 hz=(\d+) reach=(\d+) d=(\d+) surface=([\d.]+) hits=(\d+)", text)
    require(Counter(rows) == Counter((str(h),str(reach),str(d),f"{d-58:.3f}",str(int(d-58<=reach)))
            for h in (30,60,120) for reach in ((70,82,108,110) if entry else (70,110)) for d in (127,140,168,169)), "C3 对照矩阵错误")
    print("C3 正面四距实触三档双模式已核" if contact_matrix(text) else "C3 仅初筛，未见 Contact 实触明细")
    if court or telemetry(text,"M1Lap") or telemetry(text,"M1Path"):
        check_court(text)
    if court or telemetry(text,"M1Retreat"):
        check_current(text)
    print(f"基础九项成功记录唯一，三档边界与补练摘要、{len(rows)} 组拳距、两场 PIE 摘要相符。")
    for flag in ("TravelStep skipped", "M1Assets environment=0", "mesh=unverified"):
        if flag in text:
            print("待验", flag)
    print("仅核输出。B9/C5/C6 汇总常量不作逐帧实证，画面及真人未核。")
    if not build:
        print("未绑定版本，正式复核须加 --build。")


def audit(root, build, c2_only=False):
    require(re.fullmatch(r"[0-9a-f]{40}", build), "请用候选完整提交")
    found, used, errors = {}, {}, []
    paths = sorted(root.glob("*/Recording.json"))
    for path in paths:
        folder = path.parent.name
        if c2_only and folder not in ("Standard-30", "Standard-60"):
            continue
        try:
            rec, tags = receipt(path, build)
            run = tags["Run"][0]["run"]
            for value in (run, rec["log_sha256"], rec["sha256"]):
                require(value not in used, f"场次或文件重复 {used.get(value)}")
                used[value] = folder
            source = f"{folder}/{rec['video']} ({run})"
            assets = one(tags["Assets"], "M1Assets")
            require(all(int(assets[k]) > 0 for k in ("environment","target","skin","animations","effects")),
                    "缺场景、人靶、动作或特效资产")
            if folder.startswith("Standard-"):
                rate = str(rec["fps"])
                require(rate in ("30", "60") and folder == "Standard-"+rate
                        and rec.get("route", "Standard") == "Standard", "C2 档位或路线不符")
                reports = continuous(tags)
                special("C5","combo", [e for e in tags["Event"] if e["round"]==1],tags)
                stats = measure(tags, rec["frames"])
                if "缺实机帧率" in stats:
                    errors.append(f"{folder} {stats}")
                found["C2", rate] = f"{source} {stats} " + " | ".join(reports)
            if tags["Motion"] and not c2_only:
                for row in motion(tags, rec["fps"]):
                    print(source, row, "仅技术定位，不能代替专项画面")
                continue
            windows = set()
            for tag in tags["Case"] if not c2_only else []:
                try:
                    case, variant = tag["case"], tag["variant"]
                    require(case != "C2" and variant in needed(case), "无效或错号的分支")
                    a, b = int(tag["first"]), int(tag["last"])
                    require(0 <= a < b < rec["frames"], "定位越界")
                    require((case,a,b) not in windows, "同一段重复标注")
                    windows.add((case,a,b))
                    ev = [e for e in tags["Event"] if a <= e["frame"] <= b]
                    require(ev, "帧段内没有事件")
                    anchor = special(case, variant, ev, tags)
                    found.setdefault((case, variant), f"{source} f{a}–{b} 轮{anchor['round']} {locate(anchor)}")
                except (ValueError, KeyError, TypeError) as exc:
                    errors.append(f"{folder} Run.log:L{tag['_line']} {exc}")
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as exc:
            errors.append(f"{folder} {exc}")
    for error in errors:
        print("异常", error)
    gaps = 0
    for case in (["C2"] if c2_only else NEEDS):
        missing = []
        for variant in needed(case):
            if (case, variant) in found:
                print(f"{case}/{variant} 定位 {found[case, variant]}")
            else:
                missing.append(variant)
        if missing:
            gaps += 1
            print(f"{case} 缺项", *missing)
    print(f"异常 {len(errors)}，有缺项的用例 {gaps}。仅核数据与定位，画面、真人、最终验收均未判。")
    return int(bool(gaps or errors))


def movie(path, build):
    """Inspect the actual Training.ps1 outputs without creating a second manifest."""
    match = re.fullmatch(r"(MotionMovie|Movie)-(30|60)",path.stem)
    require(match and re.fullmatch("[a-f0-9]{40}",build or ""), "须指定原始 Movie/MotionMovie 日志和完整版本")
    fps = int(match[2])
    tags = read_log(path.read_text(encoding="utf-8-sig"))
    stats = verify_run(tags,build,fps)
    verify_identity(tags,build)
    cmd = tags["engine"][0]
    timing = tags["Timing"][0]
    require("-m1movie" in cmd and timing["rendered"]=="1" and timing["capture"]=="1", "无原片采集记录")
    run = tags["Run"][0]["run"]
    video = path.with_name(f"{path.stem}-{run}.mp4")
    frames = len(tags["Sample"])
    rec = dict(fps=fps, frames=frames)
    for k,axis in (("width","x"),("height","y")):
        rec[k] = int(one(re.findall(r"-res"+axis+r"=(\d+)",cmd),k))
    probe(video,rec)
    if match[1]=="MotionMovie":
        reports = motion(tags,fps)
        require(len(reports)==28, "新三岩专项缺段")
    else:
        reports = continuous(tags)
        special("C5","combo",[e for e in tags["Event"] if e["round"]==1],tags)
    print(video,frames,"帧",fps,"FPS 编码",stats)
    print("SHA256",hash_file(video),path.name,hash_file(path))
    for line in reports:
        print(line.replace("Run.log:",path.name+":"))
    print("资产记录",one(tags["Assets"],"M1Assets"))
    print("仅核流、时戳与同场日志，内容与画面待对照，实机帧率和真人未核。")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("--build")
    parser.add_argument("--court",action="store_true",help="--rules 强制新三岩 R546、X75/115、跨落地和后闪明细，--logs 要求 28 段")
    parser.add_argument("--rules", type=Path, help="核查九项自动化回执")
    parser.add_argument("--contact",type=Path,help="单查 Contact 试装矩阵，不作候选归属")
    parser.add_argument("--logs", type=Path, help="核对 CL-12 两档 Replay 和 Motion 的 -Trace 记录")
    parser.add_argument("--movie",type=Path,help="单场原速采集，旁放原名 MP4，需 --build 和 ffprobe")
    parser.add_argument("--trace", type=Path, help="仅独立复算单份连续日志，始终注明证据不全")
    parser.add_argument("--c2-only", action="store_true", help="只查连续两档，其他 18 项不计入本次")
    parser.add_argument("--needs", action="store_true", help="列出 19 项证据定位名")
    args = parser.parse_args()
    if sum(map(bool, (args.needs,args.rules,args.contact,args.logs,args.trace,args.movie,args.root))) != 1:
        parser.error("请选择一种核查模式")
    if (args.needs and args.build) or ((args.needs or args.rules) and args.c2_only):
        parser.error("规则摘要和索引不合并 C2 选项")
    if args.court and args.c2_only:
        parser.error("单查 C2 不覆盖新三岩")
    if args.court and not (args.rules or args.logs):
        parser.error("--court 与 --rules 或 --logs 同用")
    if args.needs:
        for case in NEEDS:
            print(case, *needed(case))
        return 0
    try:
        if args.contact:
            require(not args.build and not args.c2_only,"专项单查不绑定候选或 C2")
            contact_suite(args.contact.read_text(encoding="utf-8-sig"))
            return 0
        if args.movie:
            require(not args.c2_only, "单场核查无需 --c2-only")
            movie(args.movie,args.build)
            return 0
        if args.rules:
            check_rules(args.rules.read_text(encoding="utf-8-sig"), args.court, args.build)
            return 0
        if args.logs:
            require(re.fullmatch(r"[0-9a-f]{40}", args.build or ""), "须用完整客户端提交")
            runs = set()
            issues = []
            for route in (["Replay"] if args.c2_only else ["Replay","Motion"]):
                for fps in (30,60):
                    path = args.logs/f"{route}-{fps}.log"
                    tags = read_log(path.read_text(encoding="utf-8-sig"))
                    stats = verify_run(tags, args.build, fps)
                    try:
                        verify_identity(tags,args.build)
                    except ValueError as exc:
                        issues.append(f"{path.name} {exc}")
                    run = tags["Run"][0]["run"].lower()
                    require(run not in runs, "场次重复")
                    runs.add(run)
                    print(path,run,stats)
                    if route=="Replay":
                        reports = continuous(tags)
                        special("C5","combo", [e for e in tags["Event"] if e["round"]==1],tags)
                    else:
                        reports = motion(tags,fps)
                        require(not args.court or len(reports)==28, "缺新轮廓 4 段")
                    for line in reports:
                        print(line.replace("Run.log:",path.name+":"))
            for issue in issues:
                print("归属异常", issue)
            print("仅核联调数据。A4 缺六态即刻重练，B5 边界、B8 失误/H 保持、B9 空中拳命中另验。")
            print("实机 FPS、同版原片、拳靶与脚点、胸向、镜头、真人均未签署。")
            return int(bool(issues))
        if args.trace:
            require(not (args.root or args.build or args.c2_only), "单日志不能代替归档")
            tags = read_log(args.trace.read_text(encoding="utf-8-sig"))
            check_setup(tags)
            validate_events(tags)
            for line in continuous(tags, trace=True):
                print(line.replace("Run.log:", args.trace.name+":"))
            print("仅复算事件。输入来源、同版、实测帧率和录像未核，C2 未验。")
            return 0
        if not args.root or not args.build:
            parser.error("需要归档目录和 --build")
        return audit(args.root, args.build, args.c2_only)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
