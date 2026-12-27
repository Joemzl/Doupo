"""QA-02 后山证据索引。只读 CL-12 单批目录，适配 b6df0c4 的 39 段格式。
python -X utf8 -B Tools/QA/M1/index.py <批次目录> --build <候选完整提交> --receipt <Build-ID.json> --rig <TA冷读.json> --content <Content>
同目录附实时与普通入口各自的 Receipt-Editor-运行号.json。自动化和固定步长仅核构建和日志。
--player <独立 -game 日志> 或 --pie <普通编辑器单场日志> 另核完整教学，不能代签真人操作。
--slate <专用窗口日志> --frames <Saved/QA02/场次号> 只核编辑器自动键鼠，不能签普通操作。
--play-only 为 A 零输入有渲染窗口，--slate-offscreen 为 B 离屏自动教学。各配 --frames，分场核对。
可省略批次目录单核普通入口。旧 11 项及更早证据需显式 --history。
可加 --recordings <同版实时双档目录>，沿用 live.py。不递归拼接其他版本。
--params <本批 combat_params.json 原件> 强制整批核对集成版，禁止用重排 JSON 代替原字节。
退出 0 仅表示已列原始规则与固定步长记录自洽，缺证单独列出，不出验收签字。
"""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import math
from pathlib import Path
import re

import audit as qa
from audit import close, one, point, require
import batch
import live
import proof


# 同一目录内的定位。数字指 Motion 的 slot，字符串指 Automation 的日志行。
CASES = {
    "A1": ("M1World", [36], "单人单靶与解锁。有渲染的出生遮挡、随动锁点和解锁恢复待看"),
    "A2": ("M1Lap", [13,14,24,25], "通路和截停。补旧靶位穿越、贴岩缩臂及离开恢复画面"),
    "A3": ("", [24], "首拉 330。补同一轮第二拉的前后坐标与命中号"),
    "A4": ("M1Retry", [12,27,30,31,32,33], "六态两模式摘要。补原桩位及闪避中逐帧、清场后对象计数"),
    "B1": ("M1Limits", [16,19], "教学三击与挥空。补超时重回首拳及分笔气量"),
    "B2": ("M1Boundary", [23,35,38], "拒闪与后摇取消。补无敌、冷却、清缓存的边沿帧"),
    "B3": ("M1Path", [24,25,26], "成功、途中卡岩、近身。补 220/221/800/801、25/26°、视线阻挡逐例起止与气量冷却"),
    "B4": ("", [2], "拉近接崩。核同靶和唯一 Chain，见自由轮"),
    "B5": ("M1Boundary", [], "最早接招见自由轮。补 1.00/1.01 战斗秒，0.01/0.20 真实秒、顿帧替换与 Expired 的双钟和按键"),
    "B6": ("M1Practice", [26,34,35], "近身、背向空崩与插闪。补直接空放及各空招冷却"),
    "B7": ("M1Limits", [], "阈值摘要。补冷却、缺气拒绝前后余额与计时、提示及恢复重试"),
    "B8": ("M1Practice", [24,35], "牵引中 H、同帧打断。补走近绕岩、锁定 H→H→侧移、提示清除、背向纠错和同局补练"),
    "B9": ("M1Cross", [2,3,4,5,13,14,15], "跨落地和空闪。补实衣拳带与接触画面"),
    "C1": ("", [25,34], "补同版原速、有效手、空招与断线、特效逐帧和位移来源"),
    "C2": ("M1PIE session", [], "固定回放只证明顺序。实时原片同版性见下，真人另验"),
    "C3": ("M1Case case=C3", [16,17,18,19], "规则初筛。另核实触与实衣侧视和越肩间隙、偏角、贴桩和教学起距"),
    "C4": ("", [20,21,22,36], "三距离六机位。补实拍分辨率、接触点及 HUD 可读性"),
    "C5": ("M1Retreat", [6,7,8,9,10,11,23,28,29,37], "补侧面与越肩原速遮键对照、三拳后接闪、蹬离峰速落脚"),
    "C6": ("M1PIE Ctrl", [0,1], "补两模式起跳、承重和续行原速画面，真人另验"),
}


FOLLOW_UP = (
    "B8 走近｜教学 F5→H，鼠标不动，D 2/3s、W 7/6s，松开，点 Tab、H，再 W。"
    "30/60/120 Hz 分别为 20/40/80 和 35/70/140 帧。右岩顶住 2.5s 后 d≈396.58，"
    "另留 10s 终点 (345.78,-394.20)。缓慢贴岩滑动仍须提示 A，A 半秒再 W 应进三拳。",
    "B8 反侧｜起手 D 换 A，左中夹角 (-194.03,-375.45) d≈261.60。"
    "D 0.5s 再 W 0.6s 仍堵，不能撤提示。改 A 0.5s 再 W 1.5s，另测持续 A 到提示切回 W 后再 W。",
    "B8 中岩｜自由 D 0.2s、W 1.5s、A 0.2s。点 Tab、H 后直按 W 可滑过，不能误报。"
    "另从同点不锁、控制 yaw≈102.78° 对准中岩背面，H 返回再 W，约 (-12.65,-494.16)。"
    "先引导 Tab，锁定后不重复教锁定，恢复通路再走近。偏离靶向及中线直走不报绕岩。",
    "B8 提示｜普通入口录按键、轮号、位置、d、锁定、步骤和 HUD，对齐 ApproachBlocked / ApproachClear。"
    "顶住、错误侧移、松键不靠超时清除。可达后恢复走近，进三拳后不残留。"
    "受阻时 H→H 分测松键与持续 W，保留锁和场面，回教学重新检测，贴靶重入先侧移。"
    "两模式 F5 清旧提示并保留模式，脱困后完成五步。H/F5 重置提示可无 Clear 事件。",
    "B2/C5 按键边沿｜真实 Controller 在三拳后记录按键先后、Space 按下瞬间方向与实际闪避轴。"
    "预按 S→Space 同帧松 S、同帧 S↓→Space↓→S↑ 均须后闪。对照无方向、斜键、正常走停、同帧 F5、空中拒闪。回放摘要不能替代。",
    "B8 漏闪｜三拳后只步退到约 5 m，提前按 1 后接 2。连招真实生效但教学仍欠后闪，"
    "上下提示不同时催两键，明确已命中和缺步。补后闪、吸掌、崩至完成，另测提前单招、H 自由、返回和两模式 F5。",
    "B8 绕岩｜锁定 d66 三拳收招，D 0.40s 后 S+Space 持续 S。保留 (-153.54,-288.55) d177.24 附近失败点、10s 停留与 1.8s 后 HUD，D 脱困续练及普通直退对照。",
    "B5/B8 落空｜F5 后 0s 按 1，0.20s 起按住 S，1.10s 按 2。查 d430→380 与 346 上限，记录提示、空招成本，同刻不按 S 对照 85。",
    "B5/B8 晚一帧｜到位后 60Hz 1.350s 或 30Hz 1.367s 按 2，查 Interrupted→Start、85 无 Chain、提示持续与新一轮清除。时间从按 1 算。",
    "C4/C6 转镜｜锁定 d66，D 1s 和 D+Ctrl。逐帧取实际视图 yaw 解绕、时间差、眼位和掠靶帧，仅观察，不能拿控制 yaw 当画面或设硬阈值。",
    "C4/C5 候选｜保留 R584、Sight02 对照。近裁 8 cm，108 内锁定/自由目标侧偏 66°/50°，"
    "到 170 连续回归原构图。只限大角度跟随峰值 255°/s，勿用作常规或右闪转速。"
    "复看左岩髋部遮挡抬升缩臂和脱离还原、窄窗、解锁 W/斜移/鼠标、连续左闪反向和斜闪交还。"
    "同帧对应 M1Sight 的 axis/optical/bearing/hipRay/rise、M1Sample 的眼位臂长和 M1Projection 实际投影，"
    "新值随配置原件及实读日志交接，旧版缺字段不推定生效。",
)


DEFAULTS = {"reach=110", "stop=66", "shoulder=45", "arm=480", "lockarm=580",
            "height=170", "pitch=-14", "far=0", "close=0"}


def approach(raw):
    """CloseOrbit 两侧走近。只验两次采样，首个提示及解除帧仍需逐帧记录。"""
    # 1.5→2.5 秒的切向漂移与 10 秒终点分开。按三岩轮廓、40 cm 胶囊和滑移独立复算。
    right = {30:(346.442,-393.019,5.0548),60:(346.475,-392.960,5.1742),
             120:(346.492,-392.930,5.2333)}
    expected = {(hz,sign) for hz in right for sign in (1,-1)}
    pairs = {}
    for line,text in enumerate(raw.splitlines(),1):
        m = re.search(r"LogTemp: Display: (M1Approach(?:Exit)?) (.*)",text)
        if not m:
            continue
        kind,body = m.groups()
        r = qa.fields(re.findall(r"(\w+)=(\S+)",body))
        key = int(r["hz"]),int(r["side"])
        require(key in expected, f"B8 L{line} 未识别的走近档位或方向")
        if kind=="M1Approach":
            require(key not in pairs and r["blocked"]=="1", f"B8 L{line} 重复或漏报受阻")
            if "bypass" in r:
                require(r["bypass"]=="-1",f"B8 L{line} 未引导 A 绕行")
            x,y,drift = right[key[0]] if key[1]==1 else (-194.034,-375.452,0.)
            p = point(r["p"])
            close(math.dist(p,(x,y)),0,.02)
            close(r["d"],math.dist(p,(0,-200)),.002)
            close(r["drift"],drift,.02)
            pairs[key] = [line]
        else:
            require(len(pairs.get(key,()))==1 and r["blocked"]=="0" and r["step"]=="2",
                    f"B8 L{line} 脱困顺序、提示或步骤错误")
            close(r["d"],66)
            pairs[key].append(line)
    require(set(pairs)==expected and all(len(v)==2 for v in pairs.values()),"B8 双侧三档走近记录缺失")
    return pairs


def lesson(tags):
    """找出同轮内一次完整教学。失误后的非标准轮次留给人工定位。"""
    steps = tags["Lesson"]
    for i in range(len(steps)-4):
        group = steps[i:i+5]
        if [v["step"] for v in group]!=list("23456"):
            continue
        frames = [v["frame"] for v in group]
        events = [e for e in tags["Event"] if frames[0]<=e["frame"]<=frames[-1]]
        if not events or any(e["event"] in ("Reset","Mode") for e in events):
            continue
        hits = [e for e in events if e["event"]=="Hit"]
        chain = [e for e in events if e["event"]=="Chain"]
        if [h["action"] for h in hits]!=["Punch1","Punch2","Punch3","Pull","Burst"]:
            continue
        markers = [e["event"] for e in events if e["event"] in ("Hit","DodgeEnd","Arrive","Chain")]
        if markers!=["Hit"]*3+["DodgeEnd","Arrive","Hit","Hit","Chain"]:
            continue
        require(len(set(e["round"] for e in events))==1 and frames==sorted(set(frames))
                and [e["frame"] for e in events]==sorted(e["frame"] for e in events)
                and [hits[2]["frame"],hits[3]["frame"],hits[4]["frame"]]==[frames[1],frames[3],frames[4]]
                and chain[0]["frame"]==frames[-1] and chain[0]["id"]==hits[-1]["id"],
                "教学跨轮或步骤错位")
        require([(h["hits"],h["damage"]) for h in hits]==list(enumerate([25,55,100,130,185],1)),
                "教学累计击数或伤害错误")
        return hits[-1]["round"],frames
    raise ValueError("未定位同轮五步 5 击 185 标准教学，失误补练另看")


def ordinary(raw, tags, *, pie=False):
    cmd = one(tags["engine"],"启动行")
    require(not re.search(r"SlatePlay|\bQA02(?:Window|Slate|Origin|Viewport|Pointer|Input|Result)\b",raw,re.I),
            "编辑器自动键鼠不能签普通操作")
    require(not re.search(r"-(?:usefixedtimestep|fixedfps|benchmark|renderoffscreen|nullrhi|unattended|nosound|"
                          r"execcmds|testexit|automation\w*|m1(?:replay|realtime|fixture|editor\w*|pie\w*))\b"
                          r"|automation\s+runtests",cmd)
            and not re.search(r"LogAutomationController:.*(?:Test Started|Test Completed|M1\w+)|"
                              r"\bM1(?:Entry|Mouse|World|PIE|Realtime|Case|Motion|Walk)\b",raw),
            "自动输入、离屏、回放或测试入口不得签普通操作")
    require(("-game" in cmd.split())!=pie,"-game 与普通编辑器 PIE 须分开核验")
    start = one(tags["Start"],"入口")
    require(re.fullmatch(r"UEDPIE_\d+_L_Training" if pie else "L_Training",start["map"]),
            "普通入口与训练场地图不匹配")
    if pie:
        require(not re.search(r"(?:^|\s)-m1",cmd),"普通 PIE 不能混入采证参数")
    return cmd


def slate_input(raw, tags, folder, role="Slate"):
    """核对外置 Slate 链。与普通 PIE 分证，不生成 unassisted 回执。"""
    cmd = one(tags["engine"],"启动行")
    token = one(re.findall(r"(?:^|\s)-qa02slate=([0-9a-f]{32})\b",cmd),"编辑器驱动标记")
    flags = re.findall(r"(?:^|\s)-([^\s=]+)",cmd)
    passive,isolated = role=="PlayOnly",role=="SlateOffscreen"
    routes = {"Slate":{"qa02window"},"PlayOnly":{"qa02window","qa02observeonly"},
              "SlateOffscreen":{"qa02isolated","renderoffscreen","unattended"}}
    common = {"plugin","enableplugins","qa02slate","qa02exitowned","abslog","nop4",
              "nosplash","nolivecoding","norestoreopenassets","noanalytics"}
    require(role in routes and set(flags)-common==routes[role]
            and all("-"+flag in cmd.split() for flag in routes[role])
            and not re.search(r'(?:^|\s)"?/(?:game|engine)/|\.umap\b',cmd)
            and len(flags)==len(set(flags))
            and "-enableplugins=slateplay" in cmd.split()
            and re.search(r'-plugin=[^"]*[/\\]slateplay\.uplugin(?:\s|$)',cmd)
            and raw.count("Mounting External plugin SlatePlay")==1
            and not re.search(r"Automation RunTests|LogAutomationController:.*Test Started|"
                              r"\bM1(?:Entry|Mouse|World|PIE|Realtime|Case|Motion|Walk)\b",raw,re.I),
            "专用窗口外置插件、普通渲染或输入来源不符")
    rows = [(i,m[1]) for i,line in enumerate(raw.splitlines(),1)
            if (m:=re.search(r"LogTemp: Display: QA02((?:Origin|Viewport|Passive|Input|Result)\b.*)",line))]
    mode,result,step = ("ObserveOnly","PLAY_ONLY step=0 walk=0",0) if passive else ("EditorSlate","PASS step=20 walk=1",20)
    require(len(rows)==(3 if passive else 21) and rows[0][1]==f"Origin id={token} mode={mode} host=0 null=0"
            and rows[-1][1]==f"Result id={token} {result}","编辑器记录缺失、重复或跨场")
    probes = [(i,line.split("QA02Main ",1)[1]) for i,line in enumerate(raw.splitlines(),1)
              if "LogTemp: Display: QA02Main " in line]
    if isolated:
        require(not probes,"离屏场混入桌面窗口")
    else:
        state = "[01]" if passive else "1"
        require(probes and probes[-1][0]<rows[0][0] and re.fullmatch(
                rf"id={token} wait=\d+\.\d+ process={state} native={state} slate={state} active={state} top={state} passive={int(passive)}",
                probes[-1][1]) and all(line.startswith("id="+token+" ") and
                line.endswith(f" passive={int(passive)}") for _,line in probes),"缺活动系统主窗或混入其他分验")
    suffix = raw.splitlines()[rows[-1][0]:]
    require(tags["closed"] and not re.search(r"Fatal error|Unhandled Exception|QA02Unclosed|"
            r"Assertion failed|QA02Inactive|QA02Hold|LogWindows: Error:",raw,re.I)
            and raw.count("QA02EndPIE ")==raw.count("QA02Stopped ")==1
            and re.search(rf"QA02EndPIE id={token} step={step}\b.*QA02Stopped id={token} end=1 active=0\b"
                          r".*LogExit: Exiting\..*Log file closed,", "\n".join(suffix),re.S)
            and raw.count("QA02Focus ")<=1 and ("QA02Focus " not in raw or
                f"QA02Focus id={token} initial=1" in "\n".join(raw.splitlines()[rows[0][0]:rows[1][0]-1])),
            "专窗异常、重复聚焦或缺 EndPIE 后正常退出")
    start = one(tags["Start"],"入口")
    if "qa02exitowned" in flags:
        require(raw.count("QA02Close ")==1 and re.search(
                rf"QA02Stopped id={token} end=1 active=0.*QA02Close id={token} owned=1.*LogExit: Exiting",
                "\n".join(suffix),re.S),"专有实例未在 EndPIE 后走正常关窗流程")
    else:
        require("QA02Close " not in raw,"未请求专有实例关窗")
    if passive:
        require(not re.search(r"QA02(?:Input|Pointer|Focus|Viewport) ",raw) and not tags["Lesson"]
                and all(e["event"]=="Reset" for e in tags["Event"]),"零输入混入操作或教学")
        view = re.fullmatch(rf"Passive id={token} map={re.escape(start['map'])} size=X=(\d+) Y=(\d+) focus=[01] input=0",rows[1][1])
        require(view and rows[0][0]<start["_line"]<rows[1][0] and folder.name==token,"无输入游戏视口来源不符")
        width,height = map(int,view.groups())
        read = one([(i,line) for i,line in enumerate(raw.splitlines(),1) if "QA02Readback " in line],"定向游戏视口取帧")
        event = re.search(rf"QA02Readback id={token} viewport=game age=(\d+\.\d+) size=X={width} Y={height}$",read[1])
        path = folder/"Frame0.png"
        image = batch.cv2.imread(str(path)) if path.is_file() else None
        require(event and float(event[1])>=2 and rows[1][0]<read[0]<rows[2][0]
                and sorted(folder.glob("*.png"))==[path] and image is not None
                and min(width,height)>=100 and image.shape[:2]==(height,width) and image.std()>1,
                "零输入原帧错序、过早、尺寸或内容异常")
        return cmd
    view = re.fullmatch(rf"Viewport id={token} map={re.escape(start['map'])} size=X=(\d+) Y=(\d+)",rows[1][1])
    require(view and rows[0][0]<start["_line"]<rows[1][0] and folder.name==token,
            "自动输入视口、地图或原帧场次不符")
    keys = ["Tab","W"]+["LeftMouseButton"]*3
    edges = [(key,edge) for key in keys for edge in (0,1)]
    edges += [("S",0),("SpaceBar",0),("SpaceBar",1),("S",1),("One",0),("One",1),("Two",0),("Two",1)]
    for i,(key,edge) in enumerate(edges,1):
        require(rows[i+1][1]==f"Input id={token} step={i} key={key} edge={edge}",f"视口输入 {i} 错序或错键")
    width,height = map(int,view.groups())
    hashes = []
    for n,lo,hi in [(0,1,2),(19,19,20)]:
        trace = f'Tracing Screenshot "Frame{n}" taken with size: {width} x {height}'
        at = one([i for i,line in enumerate(raw.splitlines(),1) if trace in line],"原帧记录")
        path = folder/f"Frame{n}.png"
        image = batch.cv2.imread(str(path)) if path.is_file() else None
        require(rows[lo][0]<at<rows[hi][0] and image is not None and image.shape[:2]==(height,width)
                and min(width,height)>=100 and image.std()>1,"原帧缺失、错序或视口尺寸不符")
        hashes.append(qa.hash_file(path))
    require(hashes[0]!=hashes[1],"两张原帧重复")
    print("编辑器自动键鼠",token,"原帧",*hashes)
    return cmd


def player(raw, build, *, hill_court=False, params=None, pie=False, history=False, receipt=None, slate=None, role="Slate"):
    """单场 -game、普通 PIE 或显式外置 Slate，各自独立。"""
    tags = qa.read_log(raw)
    if slate is not None:
        require(pie and not history and params is not None,"自动键鼠仅核当前 PIE 及实读参数")
        cmd = slate_input(raw,tags,slate,role)
    else:
        cmd = ordinary(raw,tags,pie=pie)
    run = one(tags["Run"], "单场运行")
    current = hill_court or params is not None or live.integrated(raw)
    flags = re.findall(r"(?:^|\s)-m1(\S+)", cmd)
    plain = not flags
    require(len(flags)==len({v.split("=")[0] for v in flags})
            and all(re.fullmatch(r"build=[0-9a-f]{40}|runid=[0-9a-f]{32}|branch=\S+|trace", v)
                    or (re.fullmatch(live.CONFIG_FLAG,v) if current else v in DEFAULTS) for v in flags),
            "普通入口混入辅助、离屏或参数覆盖")
    require(run["dirty"]==run["nullrhi"]==run["fixed"]=="0" and tags["closed"]
            and re.fullmatch(r"[0-9a-fA-F]{32}",run["run"]), "入口未正常退出、版本或渲染不符")
    start = one(tags["Start"],"入口")
    # LogRun 在所有 !Replay 入口重新生成场次号，不能拿启动 token 代替它。
    if plain:
        require(not history and (run["build"],run["branch"])==("unversioned","local"),
                "无参数入口与运行身份不符，须核同场构建回执")
    else:
        require(run["build"]==build==one(re.findall(r"-m1build=(\S+)",cmd),"启动版本")
                and one(re.findall(r"-m1branch=(\S+)",cmd),"启动分支")==run["branch"].lower(),
                "入口版本或分支错误")
    qa.check_setup(tags)
    require(start["replay"]=="0" and one(live.rows(raw,"Ready"),"就绪")["replay"]=="0"
            and not tags["Motion"] and not tags["Case"],"来源混入回放")
    assets = one(tags["Assets"],"资产")
    if current:
        if not plain:
            require(re.fullmatch(r"[a-f0-9]{32}",one(re.findall(r"-m1runid=(\S+)",cmd),"启动场次")),
                    "缺启动场次")
        passive = slate is not None and role=="PlayOnly"
        framing = live.court_source(raw,tags,False,params,plain=plain,play_only=passive)
        require(framing["current"]!=history,"历史 11 项仅可用 --history 复核，候选须 16 项")
        if slate is not None:
            live.provenance(raw,tags,build,framing,receipt,pie=True,realtime=False,slate=slate,editor_role=role)
        elif not history:
            live.provenance(raw,tags,build,framing,receipt,pie=pie,realtime=False)
        if passive:
            print("A 普通渲染窗口零输入，仅核启动和视口原帧，教学未验")
        else:
            number,frames = lesson(tags)
            label = ("B 离屏" if role=="SlateOffscreen" else "前台专窗")+"编辑器自动键鼠，非真人" if slate is not None else "普通 PIE" if pie else "-game"
            print(label,"标准教学",number,"五步完成帧",frames,"实际输入者未核")
    else:
        require(history,"早期样本仅可用 --history 复核")
        close(start["shoulder"],45)
        live.source(raw,False)
        ready = one(live.rows(raw,"Ready"),"就绪信息")
        require(ready["shading"]=="ready", "普通入口未就绪")
        for key,value in dict(reach=110,stop=66,shoulder=45,free=480,lock=580,height=170,close=0).items():
            close(ready[key],value)
    require(all(assets[k]=="1" for k in ("environment","target","skin","line","wave"))
            and assets["effects"]=="6" and one(live.rows(raw,"Takes"),"动作") ==
            dict(total="30",edges="8",backPair="1"),"未见三十段实衣和完整场景特效")
    return run["run"].lower()


def entry(raw, build, english, *, params=None, receipt=None):
    tags = qa.read_log(raw)
    cmd = one(tags["engine"], "启动参数")
    # 仅允许本批常规元数据与默认值。未知辅助也要显式复核。
    options = re.findall(r'(?<!\S)-m1(\S+)', cmd)
    current = params is not None or live.integrated(raw)
    if current:
        framing = live.configuration(raw,tags,params,automation=True)
        live.official(raw,3)
        if framing["current"]:
            test_build(raw,tags,build,framing,receipt,"AutoPIE")
        permitted = {"trace","volume=0"} | {v for v in options if re.fullmatch(live.CONFIG_FLAG,v)}
    else:
        framing = dict(reach=110,shoulder=45,stop=66)
        permitted = DEFAULTS | {"fixture"}  # 仅旧规则夹具，普通入口始终拒绝。
    branch = one(re.findall(r"-m1branch=(\S+)", cmd), "分支")
    token = one(re.findall(r"-m1runid=([a-f0-9]{32})\b", cmd), "自动化场次")
    permitted.update(("build="+build, "branch="+branch, "runid="+token))
    require(set(options) <= permitted and len(set(options)) == len(options)
            and not re.search(r"-(usefixedtimestep|benchmark|fixedfps)\b", cmd),
            "PIE 启动混入测试辅助、非基线参数或重复开关")
    require(len(tags["Start"]) == len(tags["Contact"]) == len(tags["Assets"]) == 3, "PIE 场次不齐")
    for r,s,c in zip(tags["Run"], tags["Start"], tags["Contact"], strict=True):
        require(r["fixed"] == s["replay"] == "0" and r["branch"].lower() == branch
                and re.fullmatch(r"UEDPIE_\d+_L_Training", s["map"]), "PIE 不是正常训练输入")
        for row,key in ((s,"reach"),(s,"shoulder"),(c,"reach"),(c,"stop")):
            close(row[key],framing[key])
    ready = live.rows(raw, "Ready")
    require(len(ready)==5 and all(s["replay"]=="0" for s in ready), "流送或输入来源不符")
    if current:
        shading = "NullRHI" if "-nullrhi" in cmd.split() else "ready"
        require(all(s["shading"]==shading for s in ready),"自动化就绪状态与渲染入口不一致")
    for i,(e,r) in enumerate(zip(qa.telemetry(raw,"M1Entry"), (2,3,5), strict=True)):
        require((int(e["trial"]),int(e["round"]),e["viewport"]) == (i,r,"1")
                and int(e["hidden"]) >= 6, "首帧或长按跨模式记录不符")
    world = qa.telemetry(raw,"M1World")
    require([(int(s["session"]),int(s["round"])) for s in world] ==
            [(i,r) for i in (1,2) for r in range(2,6)] and all(
                s["players"] == s["targets"] == s["levels"] == "1"
                and s["residue"] == "0" and s["fx"] == "6" for s in world), "复位后对象数异常")
    mouse = one(qa.telemetry(raw,"M1Mouse"), "视口")
    require(all(r["nullrhi"] == str(int("-nullrhi" in cmd)) for r in tags["Run"])
            and mouse["render"] == str(int("-nullrhi" not in cmd))
            and mouse["offscreen"] == str(int("-renderoffscreen" in cmd)), "视口来源异常")
    with redirect_stdout(StringIO()):
        ids = batch.rules(raw, build, english, retry=True, entry=True, hill_court=current)
    print("  C3 正面首拳 24 组明细已核" if "LogTemp: Display: M1C3 " in raw
          else "  C3 自动化仅初筛，Contact 无实触明细，不能以测试名签实触")
    if "M1Proof" in raw:
        proof.proofs(raw)
        print("  B3/B5 逐例事件与双钟已核，不能替代对应画面")
    else:
        print("  旧样本仅有边界摘要，缺 M1Proof 和 M1ProofEvent")
    return [token]+ids


def orbit_view(part,hz):
    """C4-Orbit。220 cm 处的光轴含肩侧偏，控制朝向才是 ±90°。"""
    def smooth(u):
        u = max(0.,min(u,1.))
        return u*u*(3-2*u)

    start,end = (math.floor(t*hz+.5) for t in (.65,1.65))
    side = 0.
    for i,s in enumerate(part):
        require(s["lock"]==str(int(start<=i<end)) and s["keys"][5]==int(i in (start,end)),
                "绕桩锁定或解除错帧")
        close(math.dist(qa.vector(s["p"],3)[:2],point(s["target"])),220)
        # 先匀速转背，再以 8/s 追靶。解锁保持控制方向，光轴以 4/s 继续跟随。
        turn = 180*min((i+1)/(.6*hz),1)*math.exp(-8*max(0,min(i+1,end)-start)/hz)
        goal = 25*(1-smooth((220-115)/375))*smooth((math.cos(math.radians(turn))-.36)/.52)
        side += (goal-side)*(1-math.exp(-4/hz))
        close(s["yaw"],-90+turn-side,.003)


def motion(tags, hz):
    qa.motion(tags, hz, retry=True, entry=True)
    batch.repeat(tags, hz)
    samples = tags["Sample"]
    for i in (6,7,8,9,10,11,23,28,29,30,31,32,33,34,35,36,37,38):
        a = i*2*hz
        part = samples[a:a+2*hz]
        events = [e for e in tags["Event"] if a<=e["frame"]<a+2*hz]
        case = tags["Case"][i]["case"]
        if case.startswith("C5"):
            locked = i in (7,9,11,28,29)
            for e in events:
                if e["action"]=="Dodge" and e["event"]=="Start":
                    require(int(samples[e["frame"]]["lock"]) == locked, f"{case} 锁定模式错")
            require(sum(bool(s["keys"][5]) for s in part)==locked, f"{case} 锁定键错")
            for s in part:
                if s["action"]=="Dodge":
                    require(int(s["lock"])==locked, f"{case} 闪避途中切锁")
                    if i in (6,7,11,37):
                        require(point(s["face"])[1]<-.999, f"{case} 后闪中途转身")
        if 30<=i<=33:
            reset = one([e for e in events[1:] if e["event"]=="Reset"], case)
            f = reset["frame"]
            prev = samples[f-1]
            qa.reset_state(reset)
            require(reset["source"]=="F5" and reset["round"]==events[0]["round"]+1
                    and (prev["action"],prev["stage"],prev["air"]) ==
                    (("Pull","1","0"),("Pull","3","0"),("Burst","3","0"),("Idle","0","1"))[i-30],
                    f"{case} 复位前状态错误")
            before = events[1:events.index(reset)]
            require(" ".join(e["event"] for e in before) ==
                    ("Start","Start PullStart Arrive Hit","Start Hit","Jump")[i-30], case)
            if i==31:
                require(0<=float(prev["real"])-before[-1]["real"]<.05, "不在吸掌顿帧")
            post = events[events.index(reset)+1:]
            require(" ".join(e["event"] for e in post) ==
                    "Start PullStart Arrive Hit"+(" Interrupted" if i in (30,33) else "")
                    and post[0]["frame"]==f+1 and samples[f+1]["keys"][4]==6
                    and post[3]["action"]=="Pull" and point(post[3]["target"])==(0,130), f"{case} 下一帧复练错")
            close(post[3]["t"],.283125,.00001)
        if i==34:
            reset,start,miss = events
            require(start["action"]==miss["action"]=="Burst" and miss["event"]=="Miss"
                    and start["d"]==220 and miss["d"]==270 and miss["hits"]==0, "背向空崩错误")
        if i in (35,38):
            denied = [e for e in events if e["event"]=="DodgeDenied"]
            expected = (.5,.60) if i==35 else (.73333,)
            for e,t in zip(denied,expected,strict=True):
                require(e["frame"]==a+round(t*hz) and samples[e["frame"]]["keys"][3], f"{case} 拒闪时刻错")
            dodge = one([e for e in events if e["action"]=="Dodge" and e["event"]=="Start"],case)
            f = dodge["frame"]
            require(f == a+round((.92 if i==35 else .90)*hz) and samples[f]["keys"][3]
                    and events[-1]["event"]=="DodgeEnd" and events[-1]["damage"]==(30 if i==35 else 55),
                    f"{case} 取消错帧")
            if i==35:
                prev = events[events.index(dodge)-1]
                require(prev["event"]=="Interrupted" and prev["frame"]==f, "未同帧打断")
            else:
                require(.68<=denied[0]["t"]<.80<=dodge["t"] and samples[f]["keys"][1]==1, "崩生效期与后摇混淆")
        if i==36 and tags.get("HillCourt"):
            orbit_view(part,hz)
        elif i==36:
            require([s["lock"] for s in part if s["keys"][5]]==["1","0"]
                    and float(part[round(.6*hz)-1]["yaw"])>89 and abs(float(part[-1]["yaw"])+90)<1,
                    "解锁回正错误")
        if i==37:
            end = one([e for e in events if e["event"]=="DodgeEnd"],case)
            pull = one([e for e in events if e["event"]=="Start" and e["action"]=="Pull"],case)
            require(end["frame"]==pull["frame"] and end["t"]==pull["t"]==.48
                    and end["d"]==516 and part[round(.2*hz)]["keys"][:4]==(-1,0,0,1)
                    and part[round(.44*hz)]["keys"][4]==6 and events[-2]["event"]=="Hit", "后闪接吸掌错误")


def replay(tags, hz):
    n = round(15.2*hz)
    require(len(tags["Sample"])==n and not tags["Motion"] and not tags["Case"], "C2 截断或混入专项")
    # 固定步长只取输入与两钟，不能把推算的 dt 填进实时间隔或 PTS。
    sim = [{"at":i/hz, "delta":1/hz, "round":s["round"]} for i,s in enumerate(tags["Sample"])]
    live.gameplay(tags, sim, hz)
    ev = tags["Event"]
    for r in (1,3,4,5):
        seq = [e for e in ev if e["round"]==r]
        if r==1:
            start,end = [e for e in seq if e["action"]=="Dodge" and e["event"] in ("Start","DodgeEnd")]
            require(end["d"]-start["d"]==450 and all(s["lock"]=="1" and point(s["face"])[1]<-.999
                    for s in tags["Sample"][start["frame"]:end["frame"]+1]), "三拳后锁定后闪错误")
        else:
            cast = seq[1]
            burst = one([e for e in seq if e["action"]=="Burst" and e["event"]=="Start"], "起崩")
            close(burst["t"]-cast["t"],.383125,.000005)
            close(burst["real"]-cast["real"],.430625,.000005)
            require(point(cast["p"])==(0,350) and point(cast["target"])==(0,-200)
                    and all(point(e["p"])==(0,350) for e in seq if e["action"]=="Pull"), "出生拉近移人")
    return " ".join(f"R{e['round']} f{e['frame']} L{e['_line']} {e['hits']}/{e['damage']}"
                    for e in ev if e["event"]=="Chain")


def test_build(raw,tags,build,framing,receipt,role):
    live.bind_build(raw,tags,live.build_record(receipt,build,framing),receipt)
    ids = [r["run"] for r in tags["Run"]]
    auto = role=="AutoPIE"
    if auto:
        # 三次独立建场，禁止把不同场次的动作拼为一套。
        lines = raw.splitlines()
        for run,start in zip(tags["Run"],tags["Start"],strict=True):
            part = "\n".join(lines[run["_line"]-1:start["_line"]])
            live.source(part,False,court=True)
    for name in ("Sources","SourcePolicy","Start","HillCourt","Ready"):
        tokens = [r.get("run") for r in live.rows(raw,name)]
        if auto and name=="HillCourt":
            tokens = tokens[1:]  # 独立配置测试在三个建场之前。
        expected = [ids[0]]*2+ids if auto and name=="Ready" else ids
        require(tokens==expected,f"{name} 测试场次错配")
    for origin,start in zip(live.rows(raw,"Origin"),tags["Start"],strict=True):
        require(origin["role"]==role and origin["map"]=="/Game/Doupo/Maps/"+start["map"]
                and origin["pie"]==origin["auto"]==str(int(auto))
                and origin["replay"]==str(int(not auto)),"自动化或回放入口不符")


def review(root, build, recordings=None, normal=None, *, params=None, pie=False, history=False, receipt=None):
    require(re.fullmatch("[a-f0-9]{40}", build), "候选必须为完整提交")
    ids, versions, assets = [], set(), set()
    formats = set()
    lines, refs, errors = [], {k:[] for k in CASES}, []
    print("QA-02", root, build, "｜ 规则及固定步长预演，无真人与画面结论")
    for name in ("Automation","EnglishCI","Replay-30","Replay-60","Motion-30","Motion-60"):
        try:
            path = root/(name+".log")
            raw = path.read_text(encoding="utf-8-sig")
            tags = qa.read_log(raw)
            formats.add(live.integrated(raw))
            require(len(formats)==1,"历史与后山集成版混批")
            require(history!=any(set(live.NEAR).intersection(r) for r in tags["HillCourt"]),
                    "历史证据仅可用 --history，候选须 16 项")
            print(path.name, qa.hash_file(path))
            if "-" not in name:
                if "Display: M1Approach" in raw:
                    print("  B8 (Hz,侧) 受阻/脱困行号",approach(raw),"｜解除时点与 HUD 另验")
                else:
                    print("  B8 缺双侧走近原始记录")
                ids.extend(entry(raw, build, name=="EnglishCI",params=params,receipt=receipt))
                print("  自动化视口", qa.telemetry(raw,"M1Mouse")[0], "仅模拟按键，夹具", "-m1fixture" in tags["engine"][0])
                if name=="Automation":
                    lines = raw.splitlines()
            else:
                kind, rate = name.split("-")
                hz = int(rate)
                qa.verify_identity(tags, build)
                run = one(tags["Run"],"M1Run")
                cmd = one(tags["engine"],"启动参数")
                require(run["fixed"]==tags["Start"][0]["replay"]=="1" and "-m1replay" in cmd
                        and ("-m1motion" in cmd)==(kind=="Motion") and run["build"]==build
                        and run["dirty"]=="0" and int(run["fps"])==hz and run["source"]=="FPlatformTime",
                        "固定步长、模式、档位或来源错误")
                ids.append(run["run"].lower())
                if params is not None or live.integrated(raw):
                    framing = live.court_source(raw,tags,True,params,motion=kind=="Motion")
                    if framing["current"]:
                        test_build(raw,tags,build,framing,receipt,"Replay")
                if kind=="Replay":
                    print("  ", replay(tags,hz))
                else:
                    qa.verify_run(tags,build,hz)
                    batch.ledger(tags)
                    motion(tags,hz)
                    print("  C3 首拳 127/140/168/169", "实触 中中空空" if qa.physical(tags) else "历史初筛 中中中空")
                    for key,(_,slots,_) in CASES.items():
                        if slots:
                            refs[key].append(rate+"帧档 f"+",".join(tags["Case"][i]["first"] for i in slots))
            for r in tags["Run"]:
                versions.add((r["branch"],r["engine"]))
            for a in tags["Assets"]:
                assets.add(tuple(a[k] for k in ("environment","target","skin","animations","effects")))
            if "TravelStep skipped" in raw:
                print("  行走动作检查跳过，须补验")
        except (OSError,ValueError,KeyError,IndexError,ArithmeticError,TypeError) as ex:
            errors.append(f"{name} {ex}")
    if len(ids)!=len(set(ids)) or len(versions)!=1 or len(assets)!=1:
        errors.append("场次号复用或分支、引擎、资产不一致")
    print("分支、引擎", sorted(versions), "场景/木桩/角色/动作/特效", sorted(assets))
    print("L 为 Automation.log 行号，f 为 Motion-30/60.log 片段首帧，每段两秒。自由轮和教学见 Replay 行号。")
    for key,(marker,_,note) in CASES.items():
        line = next((i for i,s in enumerate(lines,1) if marker and marker in s), None)
        if marker and not line:
            errors.append(f"{key} 缺 {marker}")
        print(key, "L"+str(line) if line else "", *refs[key], note)
    print("待补反例，以下是复现条件与预期，均未计入本批实测")
    for item in FOLLOW_UP:
        print(item)
    print("B8 原因｜保留三例及 30/60 晚按。另试 0.90 跳、1.00 按 2 与 0.60 闪、0.70 按 2，"
          "0.88 缓存起崩。主动插招不报超时。普攻、挥空、H 和 F5 分开查。")
    print("C1/C3 试装待验｜Yield 66 三拳和骨链成对切换，66→79 插值正面及 ±3°，"
          "Guard66 f40–42 对照 30 Hz 奇偶帧与 60 Hz，查回架蹭桩和二拳既有顿帧。")
    print("C5/C6 试装待验｜C3 后撤与回架、Jump C3 加原 Land。450 cm/280 ms、200 ms 可取消回架、"
          "105 ms 转掌、滞空 550 ms。场边、三岩、桩预判只改落脚，不延迟输入。"
          "复看 Review60 突停 f274–277 和低帧抽脚，另查 F5 中止。")
    if True in formats and params is None:
        params = live.PARAMS
    if normal:
        token = player(normal.read_bytes().decode("utf-8"),build,params=params,pie=pie,history=history,receipt=receipt)
        require(token not in ids, "普通入口复用了自动化场次")
        print("普通入口日志", token, qa.hash_file(normal), "须另看完整教学与正常操作")
    else:
        print("缺独立普通入口单场日志，模拟 PIE 不能替代")
    if recordings is not None or any(root.glob("Realtime-*-*.*")):
        errors.extend(live.audit(recordings or root,build,params=params,history=history,proof=receipt))
    else:
        print("C2 缺同版实时套件。无渲染分辨率、实测间隔和影片。")
    return errors


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,nargs="?")
    parser.add_argument("--build",required=True)
    parser.add_argument("--recordings",type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--player",type=Path,help="独立 -game 单场原始日志")
    source.add_argument("--pie",type=Path,help="普通编辑器 PIE 单场原始日志")
    source.add_argument("--slate",type=Path,help="专用窗口自动键鼠，独立复核，非真人")
    source.add_argument("--play-only",type=Path,help="A 窗口零输入")
    source.add_argument("--slate-offscreen",type=Path,help="B 离屏自动键鼠")
    parser.add_argument("--frames",type=Path,help="自动输入同场原帧目录，目录名为 QA02Slate 运行号")
    parser.add_argument("--history",action="store_true",help="只复查旧版，不能签当前候选")
    parser.add_argument("--receipt",type=Path,help="干净构建回执")
    live.asset_options(parser)
    parser.add_argument("--params",type=Path,help="本批 combat_params.json 原件，强制后山集成版")
    args = parser.parse_args()
    try:
        driver = args.slate or args.play_only or args.slate_offscreen
        role = "PlayOnly" if args.play_only else "SlateOffscreen" if args.slate_offscreen else "Slate"
        require(bool(driver)==bool(args.frames) and not (driver and (args.root or args.history)),
                "专用入口与 --frames 仅可成对单独核验")
        normal = args.player or args.pie or driver
        require(not args.history or not (args.receipt or args.pie),"历史复查不核现行回执或普通 PIE")
        evidence = live.release(args)
        if args.root is None:
            require(normal and not args.recordings and re.fullmatch("[a-f0-9]{40}",args.build),
                    "单独复核请传 --player 或 --pie 和 --build")
            run = player(normal.read_bytes().decode("utf-8"),args.build,hill_court=True,params=args.params,
                         pie=bool(args.pie or driver),history=args.history,receipt=evidence,slate=args.frames,role=role)
            print("入口日志",run,qa.hash_file(normal),"｜ 画面、实际输入者及手感待验")
            raise SystemExit(0)
        issues = review(args.root,args.build,args.recordings,normal,params=args.params,
                        pie=bool(args.pie),history=args.history,receipt=evidence)
    except (OSError,ValueError,KeyError,IndexError,TypeError) as ex:
        parser.error(str(ex))
    for problem in issues:
        print("异常",problem)
    print("索引含异常" if issues else "所列日志自洽", "｜ 预演不签署 19 项，缺证见各行")
    raise SystemExit(int(bool(issues)))
