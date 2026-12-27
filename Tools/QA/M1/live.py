"""QA-02 只读核对 CL-12 Realtime 游戏窗口自动回放（167e22f 起）。

python -X utf8 -B Tools/QA/M1/live.py <单批目录> --build <40 位候选提交> --receipt <Build-ID.json> --rig <TA冷读.json> --content <Content>
独立验包只传 --rig <cold.json 或 Body04.json> --content <Content>，不签正式入口。
正式只认 fb9c708 CL05Nape。独立验包加 --history 可查 4cb6215 原 CL05 两份清单与实物，不接构建回执。
正式 --content 和 --rig 默认取参数文件所在工程的 Content 与 Rig/TA10/UE/Release.json。
构建原件旁保留每场 Receipt-Editor-运行号.json。按日志原字节校验，不能重存或截取。
正式双档核对 JSON、同场模块、实装来源与终点。旧样本需显式 --history，不能签当前候选。
--params 指定拍摄时原样归档的 combat_params.json，默认用本工作树文件。换行和 BOM 均计入摘要。
每档各一套 Realtime-档位-32位场次号.log/.csv/.json/.mp4，正式另需同目录 场次号.raw 和 Exit-场次号.json。
逐场回执的 engineExit 必须与启动器原件一致。--history 与 --capture-only 不能代签正式闭场。
依赖 ffprobe、OpenCV、NumPy。只用日志、影片和既有规则复算，不运行客户端。
退出 0 仅说明双档数据自洽。打印的 SHA256 用于后续比对，不能证明二进制来源。
平台时间为游戏线程采样，present 为渲染回调。均不代表屏幕扫描或真人操作。
"""
import argparse
import csv
from dataclasses import dataclass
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
ROOT = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi/"
SKIN = "SK_XiaoYan_Teen_QingYi"
ARCS = {f"Arc{i}_{d:03}" for i in (1,2,3) for d in BANDS}
SIDE = {"PassSideL","PassSideR","CircleR066","CircleL066","CircleR108","CircleL108"}
CLIPS = {"A_QY_"+name for name in TAKES | ARCS | SIDE}
# TA-10 QY_01 骨序和 Stage4 沿用的 Wear03f 形态名。试装网格本身不能签正式包。
BONES = """root pelvis spine_01 spine_02 neck head clavicle_l upperarm_l lowerarm_l hand_l
clavicle_r upperarm_r lowerarm_r hand_r thigh_l calf_l foot_l ball_l thigh_r calf_r foot_r ball_r""".split()
MORPHS = {f"{key}_{side}" for key in ("Arc25","Arc50","Arc75","Back25","Back50","Fist","Lift20",
           "Lift40","Lift60","Lift80","Lift100","Spread") for side in "LR"} | set(
    "Blink CollarFront CollarRear Collar_L HemDrop HemFold Pass_L Look00 Look01 Look02 Look10 Look11 Look12 Look21 Look22".split())


@dataclass(frozen=True)
class Release:
    path: Path
    digest: str
    skeleton: str
    engine: str


SKELETON = SKIN+"_Skeleton"
PACKAGES = {n:"Content/"+ROOT[6:]+n+".uasset" for n in CLIPS | {SKIN,SKELETON}}
MATERIALS = {f"M_QY_05_{part}" for part in ("Head","Cloth","Detail")}
TEXTURES = {f"T_QY_05_{part}_{kind}" for part in ("Arms","Portrait") for kind in ("BaseColor","Normal","ORM")}
SURFACES = {n:"Content/"+ROOT[6:]+n+".uasset" for n in MATERIALS | TEXTURES}
# 066fb1e CL05 original. CL05P2 changes the cloth even though it retains its path.
CLOTH = "ebc41b9237237d47d2b6e2abdff629c5b50d753ae7f8f4503706257762c29e57"
# 60 Hz 采样含首尾。source_s 是创作时长，UE 回读时长按采样间隔复算。
TIMING = {"Idle":(217,3.6,-1),"Pull":(45,.733125,.18),"Burst":(55,.9,.28),
          "Jump":(34,.55,-1),"Land":(13,.2,-1),"DodgeBackSettle":(13,.2,-1),
          "Punch1":(38,.62,.22),"Punch2":(38,.62,.20),"Punch3":(54,.88,.32)}


def timing(name):
    key = name.removeprefix("A_QY_").removeprefix("Air")
    if key.startswith("Arc"):
        key = "Punch"+key[3]
    if key in TIMING:
        return TIMING[key]
    if key.startswith("Run"):
        return (13,.2,-1) if key.endswith(("Start","Stop")) else (37,.6,-1)
    if key.startswith("Dodge"):
        return 18,.28,-1
    require(key in SIDE,"未知片段 "+name)
    return (31,.5,-1) if key.endswith("066") else (25,.4,-1)


def check_cold(data):
    """TA-10 Assembly04 原始 cold.json 与 TA10.1 同源交接表。"""
    missing = set("root engine bones morphs slots clips packages external dependency_checked".split())-data.keys()
    require(not missing,f"冷读字段缺项 {sorted(missing)}")
    require(data["root"]==ROOT and data["engine"],"试装路径或引擎标识错误")
    require(data["bones"]==BONES and sorted(data["morphs"])==sorted(MORPHS),
            "TA 冷读 22 骨顺序或 39 形态键不符")
    require(data["slots"]==["Slot_Head","Slot_Cloth","Slot_Detail"],"三材质槽顺序不符")
    clips = data["clips"]
    require(len(clips)!=57,"旧 57 段表，缺 PassSide 或 Circle")
    require(clips.keys()==CLIPS,f"63 段动作错漏 {sorted(CLIPS ^ clips.keys())}")
    for name,row in clips.items():
        keys,seconds,contact = timing(name)
        required = "nodes sampled_keys read_times source_s ue_s contact_s peak_cm root_cm root_deg scale_error".split()
        require(all(type(row.get(k)) in (float,int) and math.isfinite(row[k]) for k in required),
                name+" 缺冷读字段或数值无效")
        require(row["nodes"]==row["sampled_keys"]==keys and type(row["read_times"]) is int
                and row["read_times"]>=keys and abs(row["ue_s"]-(keys-1)/60)<1e-5
                and abs(row["source_s"]-seconds)<1e-6 and abs(row["contact_s"]-contact)<1e-6,
                name+" 样本数、接触点或时长不符")
        require(0<=row["peak_cm"]<.5 and 0<=row["root_cm"]<.001 and 0<=row["root_deg"]<.01
                and row["scale_error"]>=0,name+" 压缩回读或根位移异常")
    packages = data["packages"]
    require(packages.keys()==PACKAGES.keys() and data["dependency_checked"]==len(PACKAGES),
            "主包缺件或依赖检查不全，需网格、骨架及 63 段")
    require(all(re.fullmatch("[0-9a-fA-F]{64}",v) for v in packages.values())
            and len({v.lower() for v in packages.values()})==65,"包摘要重复或无效")
    acl = {"/ACLPlugin/ACLAnimBoneCompressionSettings","/ACLPlugin/ACLAnimCurveCompressionSettings"}
    require(isinstance(data["external"],list) and all(
        (p.startswith(("/Engine/","/Script/")) or p in acl)
        and not re.search("trials|fita|fitb|saved",p,re.I) for p in data["external"]),
        "外部依赖含试装或非核准包")
    keys = sum(row["sampled_keys"] for row in clips.values())
    samples = sum(row["read_times"] for row in clips.values())
    if any(k in data for k in ("schema","stage","package_paths")):
        missing = set("schema stage mesh skeleton package_paths package_count keys samples".split())-data.keys()
        require(not missing,f"TA10.1 字段缺项 {sorted(missing)}")
        require(data["stage"] in ("rehearsal","release"),"TA10.1 交接阶段未知")
        require(not any(re.search(r"(?i)(?:^|[/\\])(?:Trials|Saved)(?:[/\\]|$)",p)
                        for p in data["package_paths"].values()),"包路径含试装或 Saved 依赖")
        expected = dict(schema="TA10.1",mesh=SKIN,skeleton=SKELETON,package_paths=PACKAGES,
                        package_count=len(PACKAGES),keys=keys,samples=samples)
        require(all(data.get(k)==v for k,v in expected.items()) and data.get("stage"),
                "TA10.1 交接字段、路径或采样合计不符")
    return keys,samples


def surfaces(data):
    require(data.get("all_package_count")==data.get("all_dependency_checked")==74 and
            data.get("surface_paths")==SURFACES and set(data.get("surface_packages",{}))==SURFACES.keys(),
            "CL05 须有 74 包，三材质六贴图齐全且依赖已查")
    require(data.get("materials")=={n:ROOT+n+"."+n for n in MATERIALS}
            and set(data.get("textures",{}))==TEXTURES, "三槽或贴图清单错位")
    hashes = list(data["packages"].values())+list(data["surface_packages"].values())
    require(all(re.fullmatch("[a-fA-F0-9]{64}",h) for h in hashes) and len(set(h.lower() for h in hashes))==74
            and data["surface_packages"]["M_QY_05_Cloth"].lower()==CLOTH,"CL05 摘要错、重复或非核准原版 Cloth")
    for name, tex in data["textures"].items():
        require(tex.get("srgb") is name.endswith("_BaseColor") and tex.get("green") is name.endswith("_Normal")
                and re.fullmatch("[0-9a-fA-F]{64}",tex.get("sha","")),name+" 通道或源图摘要错误")


def package_digest(package,name,*,surface=False):
    """只查未烹饪 UE 包的路径和骨架注册标签。骨序与形态仍由同摘要的冷读负责。"""
    require(package.is_file(),"主包缺件 "+str(package))
    raw = package.read_bytes()
    require(raw.startswith(b"\xc1\x83\x2a\x9e"),f"{name} 不是 UE 包，检查 LFS 实物")
    require((ROOT+name+"\0").encode() in raw,f"{name} 包内路径不同")
    if surface and name in MATERIALS | {SKIN}:
        group = {"M_QY_05_Head":"Portrait","M_QY_05_Cloth":"Arms"}.get(name)
        required = MATERIALS if name==SKIN else {n for n in TEXTURES if n.startswith(f"T_QY_05_{group}_")}
        actual = {n for n in SURFACES if n!=name and (ROOT+n+"\0").encode() in raw}
        require(actual==required,name+" 包内材质或贴图引用不符")
    if name in CLIPS | {SKIN}:
        refs = re.findall(rb"/Script/Engine\.Skeleton'([^'\0]+)'",raw)
        require(set(refs)=={(ROOT+SKELETON+"."+SKELETON).encode()},name+" 未引用同一正式骨架")
    if name==SKIN:
        require(all((s+"\0").encode() in raw for s in BONES+sorted(MORPHS)),"网格名表缺骨或形态键")
    return hashlib.sha256(raw).hexdigest()


CL05_ARCHIVE = (
    ("58828ccb0bd3b3b10febd4565d0c817a","d833cc06027e38782f753f09868dc56ea4513eb688ed563fa569fcaea8fdc5b8"),
    ("c09391f4b59e75464bbcec232398cd7e","17f3ef32838ab6b6d13f26b0b8ad08ea820faf35e19e94be11a9a49b667862bb"))
CL05_NAPE = (
    ("4f558856f65c73000e10dca91127689f","5853c827dc7e30c86894edc947b6ff288f54ff0b0a7011519393a8894e3d2a97"),
    ("cf789825888d33094e35517771631bd1","9f9ef43ec41ad6a36c9fe824f52b22df9d6f357b35931ce1efff67c2b030d222"))
PORTRAIT = "T_QY_05_Portrait_BaseColor"
NAPE_SHA = "ba394ff338ab346abf4a0140ee6d6206dff2bd974d235de34acd6acf8b9b92f1"


def release_manifest(rig,data,*,archive=False):
    """核准 LF 原件必须成对。旧 CL05 只在显式独立查询时使用。"""
    manifest = rig.with_name("Release.sha256")
    pins = CL05_ARCHIVE if archive else CL05_NAPE
    label = "历史 CL05" if archive else "正式 CL05Nape"
    for file,(md5,sha) in zip((rig,manifest),pins,strict=True):
        buf = file.read_bytes()
        require(b"\r" not in buf and hashlib.md5(buf,usedforsecurity=False).hexdigest()==md5
                and hashlib.sha256(buf).hexdigest()==sha,file.name+" 非核准 "+label+" LF 原件")
    require(data["manifest"]==manifest.name and data["manifest_sha256"]==pins[1][1],"发布表摘要错配")
    if not archive:
        require(data["variant"]=="CL05Nape" and data["base_manifest_sha256"]==CL05_ARCHIVE[1][1]
                and data["surface_packages"][PORTRAIT]==NAPE_SHA,"后颈定版或基准表不符")
    expected = {relative:(data["packages"] | data["surface_packages"])[name]
                for name,relative in (PACKAGES | SURFACES).items()}
    found = qa.fields((name,digest) for digest,name in
                      (row.split("  ",1) for row in manifest.read_text(encoding="utf8").splitlines()))
    require(found==expected and len(found)==74,"两份 CL05 清单不一致")


def verify_assets(rig, content, path=None, *, archive=False):
    """无构建回执时仅验冷读实物，不能判为主工程发布。"""
    data = json.loads(rig.read_bytes(),object_pairs_hook=qa.fields)
    keys,samples = check_cold(data)
    stage = data.get("stage","cold")
    require(not archive or (path is None and stage=="release"),"历史 CL05 仅限独立验包，禁止签入构建")
    current = path is not None or stage=="release" or any(k in data for k in ("surface_packages","surface_paths","all_package_count"))
    if path is not None:
        require(stage=="release",f"试装或未确认发布阶段 {stage}，正式复核须 TA10.1 release")
        record = json.loads(path.read_bytes(),object_pairs_hook=qa.fields)
        packed = json.dumps(record["files"],ensure_ascii=False,separators=(",",":")).encode()
        require(hashlib.sha256(packed).hexdigest()==str(record["digest"]).lower(),"实物清单摘要不符")
    if current:
        surfaces(data)
    if stage=="release":
        release_manifest(rig,data,archive=archive)
    package_paths = PACKAGES | (SURFACES if current else {})
    for name,relative in sorted(package_paths.items()):
        package = content/relative.removeprefix("Content/")
        digest = package_digest(package,name,surface=current)
        group = "surface_packages" if name in SURFACES else "packages"
        require(digest==data[group][name].lower(),name+" 实物与 TA 冷读摘要不符")
        if path is not None:
            require(digest==str(record["files"].get(relative,"")).lower(),name+" 主构建缺包或摘要不符")
    label = "历史 CL05" if archive else "CL05Nape" if stage=="release" else stage
    print("青衣",label,"22 骨、39 键、三槽、63 段",len(package_paths),"包",keys,"采样键",samples,"回读点",qa.hash_file(rig))
    if path is not None:
        return Release(path,record["digest"],ROOT+SKELETON+"."+SKELETON,data["engine"])


def asset_options(parser):
    parser.add_argument("--rig",type=Path,help="TA 冷读或 TA10.1 回执，正式默认取 Release.json")
    parser.add_argument("--content",type=Path,help="主工程或独立验包的 Content 目录")


def release(args):
    if args.history:
        require(not (args.receipt or args.rig or args.content),"历史复查不能混入正式发布包")
        return None
    require(args.receipt,"缺同版构建回执")
    project = (args.params or PARAMS).resolve().parents[1]
    rig = args.rig or project/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.json"
    return verify_assets(rig,args.content or project/"Content",args.receipt)


def source(raw, trial, *, court=False, legacy=False):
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
        require(src["skin"]==ROOT+SKIN+"."+SKIN
                and src["court"]=="/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit"
                and all(p.startswith(ROOT) for p in takes), "正式青衣或场景来源不符")
        expected = CLIPS-{"A_QY_"+n for n in SIDE} if legacy else CLIPS
        requested = [a["requested"] for a in loaded if "/A_QY_" in a["requested"]]
        require(len(requested)==len(expected) and set(requested)=={ROOT+n for n in expected},
                f"青衣 {len(expected)} 段实装路径缺失、重复或混用")
        if not legacy:
            library(raw,src)
    else:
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


def library(raw,src):
    token = one(rows(raw,"Run"),"动作库运行号")["run"]
    require(src.get("run")==one(rows(raw,"SourcePolicy"),"来源策略").get("run")==token,"角色来源跨场")
    for tag,expected in (
        ("Library",{"run":token,"core":"30","arc":"27","pass":"2","circle":"4","official":"1"}),
        ("Takes",dict(total="30",edges="8",backPair="1")),
        ("Rig",dict(driver="307af89",valid="1")),
        ("Arc",dict(clips="27",body=SKIN,query="Hand02",post="12f3bdd",pose="6698822",yield66="1")),
        ("Pass",dict(clips="2",source="8823a89")),
        ("Circle",dict(clips="4",source="14bbe0b")),
        ("MotionC3",dict(back="18",settle="13",jump="34",land="13",static="1"))):
        row = one(rows(raw,tag),"M1"+tag)
        require(all(row.get(k)==v for k,v in expected.items()) and row.get("run",token)==token,
                "动作库字段或场次不符 M1"+tag)
        if tag=="Rig":
            require(row["skeleton"]==ROOT+SKELETON+"."+SKELETON
                    and all(row[k]==v for k,v in (("bones","22"),("morphs","39")) if k in row),
                    "M1Rig 混入其他骨架或骨骼、形态键数量不符")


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


def build_record(proof, build, framing):
    require(isinstance(proof,Release),"缺客户端构建及青衣实物核验")
    record = json.loads(proof.path.read_bytes(),object_pairs_hook=qa.fields)
    require(record["digest"]==proof.digest,"动作库与当前构建输入清单不同")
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


def bind_build(raw, tags, record, proof):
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
    rigs = rows(raw,"Rig")
    require(len(rigs)==len(runs)==len(rows(raw,"Library")) and all(
        rig["skeleton"]==proof.skeleton and run["engine"]==proof.engine for rig,run in zip(rigs,runs)),
        "运行骨架、动作库场数或引擎与 TA 冷读不符")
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


def read_cert(proof,token):
    path = proof.path.with_name(f"Receipt-Editor-{token}.json")
    return json.loads(path.read_bytes(),object_pairs_hook=qa.fields)


def exit_utc(value):
    # PowerShell 把 Exit 的 DateTime 写入回执时可能去掉末尾零。保留 .NET 第七位。
    m = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d{1,7}))?Z",str(value))
    require(m,"退出时间非 UTC")
    datetime.fromisoformat(m[1])  # 排除不存在的日期
    return m[1]+"."+(m[2] or "").ljust(7,"0")+"Z"


def engine_exit(raw, folder, run, origin, cert):
    """仅限 C2 实时场。日志可以先正常关闭，随后进程才发生异常。"""
    token = run["run"]
    require(folder is not None and re.fullmatch("[0-9a-f]{32}",token) and run["fps"] in ("30","60"),
            "实时退出记录缺目录或场次、档位错误")
    path = folder/f"Exit-{token}.json"
    observed = json.loads(path.read_bytes(),object_pairs_hook=qa.fields)
    signed = cert.get("engineExit")
    require(isinstance(observed,dict) and isinstance(signed,dict),"缺实时 engineExit 闭场回执")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    require(origin["role"]==cert["role"]=="Realtime" and token==origin["run"]==cert["run"]
            and run["build"]==cert["build"] and cert["receipt"]==origin["receipt"]
            and digest==str(cert["logSHA256"]).lower(),"实时退出记录与场次或原日志错配")
    expected = dict(invocation=token,mode="Realtime",fps=int(run["fps"]),build=run["build"],
                    receipt=origin["receipt"],code=0,logClosed=True,fatal=False,normal=True,logSHA256=digest,
                    startUtc=exit_utc(observed.get("startUtc")),endUtc=exit_utc(observed.get("endUtc")))
    for label,item in ((path.name,observed),("回执.engineExit",signed)):
        compare(dict(item,startUtc=exit_utc(item.get("startUtc")),endUtc=exit_utc(item.get("endUtc")),
                     logSHA256=str(item.get("logSHA256","")).lower()),expected,label)
    require(expected["startUtc"]<=exit_utc(origin["utc"])<expected["endUtc"],"运行时刻在进程起止区间之外")
    require(not re.search(r"Unhandled Exception|Fatal error\b|LogWindows: Error:|Assertion failed:",raw,re.I),
            "实时日志含致命错误")
    lines = raw.splitlines()
    result = one([i for i,s in enumerate(lines) if "LogTemp: Display: M1Result PASS " in s],"实时结算")
    exiting = one([i for i,s in enumerate(lines) if s.rstrip().endswith("LogExit: Exiting.")],"引擎正常退出")
    closed = one([i for i,s in enumerate(lines) if "Log file closed," in s],"引擎日志关闭")
    require(result<exiting<closed and closed>=len(lines)-40 and not any(s.strip() for s in lines[closed+1:]),
            "实时结算、退出或关日志顺序错误")
    print("  进程退出",path.name,"code=0",expected["startUtc"],expected["endUtc"])


def provenance(raw,tags,build,framing,proof,exit_dir=None,*,pie=False,realtime=True,slate=None,editor_role="Slate"):
    binary = session(raw,tags,pie=pie,realtime=realtime)
    record = build_record(proof,build,framing)
    bind_build(raw,tags,record,proof)
    token = binary["run"]
    cert = read_cert(proof,token)
    origin = one(rows(raw,"Origin"),"来源")
    role = editor_role if slate is not None else origin["role"]
    require(str(cert["run"]).lower()==token.lower() and cert["receipt"]==record["id"] and cert["role"]==role
            and cert["unassisted"] is (not realtime and slate is None)
            and all(cert[k]==record[k] for k in ("build","module","md5","sha256","paramsSHA256","files")),
            "场次回执与入口、模块或构建清单不一致")
    require(str(cert["logSHA256"]).lower()==hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            "场次回执与日志原件摘要不一致")
    if realtime:
        engine_exit(raw,exit_dir,one(tags["Run"],"实时场次"),origin,cert)
    for key,name in (("origin","Origin"),("sources","Sources")):
        require(cert[key]==one([line for line in raw.splitlines() if "LogTemp: Display: M1"+name+" " in line],name),
                "场次回执原始行不符 "+name)
    if slate is not None:
        require(pie and role in ("Slate","SlateOffscreen","PlayOnly") and origin["role"]=="PIE"
                and origin["offscreen"]==str(int(role=="SlateOffscreen")) and cert["QA02Slate"]==slate.name,
                "Slate 非专窗回执或实例号错误")
        for key in ("QA02EndPIE","QA02Stopped"):
            require(cert[key]==one([line for line in raw.splitlines() if "LogTemp: Display: "+key+" " in line],key),
                    "Slate 退出回执错位")
        frames = {f"Frame{i}.png":qa.hash_file(slate/f"Frame{i}.png") for i in ((0,) if role=="PlayOnly" else (0,19))}
        require({k:v.lower() for k,v in cert["framesSHA256"].items()}==frames,"Slate 原帧与回执不符")
    else:
        require(not cert.get("QA02Slate") and not re.search(r"QA02(?:Origin|Input|Slate|Window)\b|SlatePlay",raw,re.I),
                "自动键鼠必须单独核验")
    print("  构建",record["id"],role,token,"DLL SHA256",record["sha256"])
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


def court_source(raw, tags, replay, params=None, *, motion=False, plain=False, play_only=False):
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
    source(raw,False,court=True,legacy=not framing["current"])
    motion = one(rows(raw,"MotionC3"),"后撤与跳跃动作")
    require(all(motion[k]==v for k,v in dict(back="18",settle="13",jump="34",land="13",static="1").items()),
            "后撤、回架或跳跃动作与 C3 不符")
    arc = one(rows(raw,"Arc"),"实触动作链")
    require(arc["clips"]=="27" and arc["yield66"]=="1","实触链或贴身三段缺失")
    if play_only:
        # A 场只有建场复位。视口、外置插件和专场回执由 player 在本检查前后核对。
        require(plain and not replay and framing["current"] and "-qa02observeonly" in cmd.split()
                and not tags["Lesson"] and not tags["ArcEvent"] and not tags["Input"],
                "零输入场混入实触、教学或输入")
        reset = one(tags["Event"],"零输入场出生复位")
        require((reset["event"],reset["action"],reset["round"],reset["id"],reset["frame"],
                 reset["hits"],reset["damage"])==("Reset","Idle",1,0,0,0,0),
                "零输入场仅允许初始复位")
        for key,value in (("t",0),("real",0),("qi",50),("d",550)):
            close(reset[key],value)
    else:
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
            reset = one([e for e in events if e["frame"]==f and e["event"]=="Reset"],f"f{f} F5")
            current = any("near_lock_yaw_deg" in row for row in tags["HillCourt"]) or "pullCD" in s
            qa.reset_sample(reset,s,run=one(tags["Run"],"运行")["run"] if current else None,
                            mode="Tutorial" if rounds==2 else "Free")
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


def readback(base,raw,table,surface,hz,token,build,raw_root):
    """54f332f。逐行复算偏移与摘要，整段原件用日志及独立场次回执双向核对。"""
    source = one(rows(raw,"Raw"),"M1Raw")
    origin = one(rows(raw,"Origin"),"M1Origin")
    w,h = int(surface["width"]),int(surface["height"])
    size = w*h*4
    count = len(table)
    path = raw_root/(token+".raw")
    require(count>0 and min(w,h)>0 and token==source["run"]==origin["run"]
            and origin["role"]=="Realtime"
            and int(source["frames"])==count and int(source["bytes"])==path.stat().st_size==size*count,
            "原帧场次、构建、帧数或字节长度不符")
    digest = hashlib.sha256()
    with base.with_suffix(".csv").open(encoding="utf-8-sig",newline="") as stream, path.open("rb") as original:
        data = csv.reader(stream)
        require(next(data,None)==COLUMNS+"run time_base raw offset bytes sha256".split(),"缺原件映射列")
        for i,(actual,ref) in enumerate(zip(data,table,strict=True)):
            chunk = original.read(size)
            digest.update(chunk)
            require(len(chunk)==size and actual==ref+[token,"1/90000",path.name,str(i*size),str(size),
                    hashlib.sha256(chunk).hexdigest()],f"f{i} 同场原帧、偏移、时钟或摘要不符")
        require(not original.read(1) and digest.hexdigest()==source["sha256"].lower(),"整份 M1Raw 摘要不符")
    bindings = dict(run=token,build=build,receipt=origin["receipt"],hz=hz,width=w,height=h,
                    frames=count,first=0,last=count-1,rawSHA256=digest.hexdigest(),
                    logSHA256=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
                    csvSHA256=qa.hash_file(base.with_suffix(".csv")),mp4SHA256=qa.hash_file(base.with_suffix(".mp4")))
    return bindings


def capture_bindings(base,raw,table,surface,hz,token,build,cert):
    bindings = readback(base,raw,table,surface,hz,token,build,base.parent)
    require(cert["run"]==token and cert["role"]=="Realtime" and cert["build"]==build
            and cert["receipt"]==bindings["receipt"],"场次回执与原帧不符")
    signed = cert["bindings"].copy()
    require(signed.pop("reportSHA256","").lower()==qa.hash_file(base.with_suffix(".json")),
            "同场 JSON 与回执不符")
    compare(signed,bindings,"同场原件绑定")
    return bindings


def movie(path, surface, expected, bindings=None):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                             "stream=codec_type,codec_name,width,height,time_base,start_pts,nb_frames:frame=pts,media_type",
                             "-of", "json", str(path)], capture_output=True, check=True)
    require(not result.stderr, f"ffprobe 解码异常 {result.stderr[:120]}")
    check_pts(json.loads(result.stdout), surface, expected)
    batch.decode(path, len(expected),bindings=bindings)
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
                framing["binary"] = check("同场构建与进程退出",provenance,raw,tags,build,framing,proof,base.parent)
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
    rec = receipt(raw, sim, views, hz, token)
    if history:
        with base.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as stream:
            check("映射", check_table, csv.reader(stream), table)
    else:
        rec["bindings"] = capture_bindings(base,raw,table,rec["surface"],hz,token,build,read_cert(proof,token))
    check("影片", movie, base.with_suffix(".mp4"), rec["surface"], table,rec.get("bindings"))
    check("回执", compare, json.loads(base.with_suffix(".json").read_bytes(), object_pairs_hook=qa.fields), rec)
    report(tags, rec, table)
    assets = {k: v for k, v in one(tags["Assets"], "M1Assets").items() if k != "_line"}
    print("  资产", assets)
    for dim, key in [("x", "width"), ("y", "height")]:
        require(one(re.findall(r"-res"+dim+r"=(\d+)", cmd), key) == rec["surface"][key], f"{key} 与启动行不符")
    return rec["run"]["branch"], rec["run"]["engine"], rec["surface"], assets, framing


def resource_proof(raw,build):
    """CL-12 46 秒固定步长专项。只验独立样本，不替代正式版本或 HUD 目验。"""
    tags = qa.read_log(raw)
    run = one(tags["Run"],"B7 场次")
    hz = int(run["fps"])
    require(hz in (30,60) and tags["closed"] and run["fixed"]=="1" and run["dirty"]=="0"
            and run["build"]==build and "-m1resourceproof" in one(tags["engine"],"B7 启动行").split()
            and not re.search(r"Fatal error|Unhandled Exception|LogWindows: Error:",raw),"B7 类型、版本或退出异常")
    qa.validate_events(tags)
    require(qa.trace_frames(tags,run,hz)==46*hz,"B7 专项长度错误")
    events = tags["Event"]
    sm = tags["Sample"]
    r = 10*hz+1
    expected = {hz//10:("Start",6),int(.95*hz+.5):("Cooldown",6),round(1.3*hz):("Start",7),
                round(5.6*hz):("Exhausted",6),round(7.4*hz):("Start",6),
                r:("Start",7),r+1:("Repeat",7),r+hz:("Cooldown",7),r+7*hz-1:("Cooldown",7),
                r+7*hz:("Start",7),r+8*hz:("Exhausted",6),r+10*hz-1:("Exhausted",6),r+10*hz:("Start",6)}
    released = {}
    for begin in (22,34):
        base = begin*hz+1
        expected.update({base:("Start",7),base+7*hz-1:("Cooldown",7),
                         base+7*hz+hz//2:("Start",7),base+10*hz-1:("Exhausted",6)})
        for offset in (7*hz-1,7*hz+hz//3,10*hz-1,11*hz,12*hz-2):
            released[base+offset] = ("上次出招仍在冷却，现已就绪" if offset<8*hz else
                                     "上次斗气不足，现已就绪" if offset<12*hz-2 else "")
    require([e["frame"] for e in events if e["event"]=="Reset"]==[0,10*hz,22*hz,34*hz]
            and [e["frame"] for e in events if e["event"]=="Mode"]==[0,22*hz+1,34*hz+1]
            and {s["frame"]:s["keys"][4] for s in sm if s["keys"][4]}=={f:v[1] for f,v in expected.items()},
            "B7 主动按键、H 或 F5 不符")
    marks = [e for e in events if e["event"] in ("Start","Cooldown","Exhausted")]
    require([(e["frame"],e["event"]) for e in marks]==[(f,v[0]) for f,v in expected.items() if v[0]!="Repeat"],
            "B7 未按计划拒绝或恢复")
    actions = {e["frame"]:e for e in marks}
    free = False
    for f,s in enumerate(sm):
        if s["keys"][6]:
            free = not free
        if f==0 or s["keys"][7]:
            spent = serial = 0
            deadline = {6:0.,7:0.}
        if f in actions:
            e = actions[f]
            code = expected[f][1]
            cost = 20 if code==6 else 30
            before = 50-spent+3*e["t"]
            reason = "Cooldown" if e["t"]<deadline[code]-.00001 else "Exhausted" if before<cost-.00001 else "Start"
            require(reason==e["event"],f"f{f} 拒绝原因与战斗钟不符")
            if reason=="Start":
                require(e["action"]==("Pull" if code==6 else "Burst"),"B7 技能错误")
                deadline[code] = e["t"]+(5 if code==6 else 7)
                spent += cost
                serial += 1
            close(e["qi"],50-spent+3*e["t"])
        t = float(s["t"])
        require(s["run"]==run["run"] and s["mode"]==("Free" if free else "Tutorial")
                and int(s["id"])==serial,f"f{f} B7 模式或重复出招")
        close(s["qi"],50-spent+3*t)
        for key,code in (("pullCD",6),("burstCD",7)):
            close(s[key],max(0,deadline[code]-t))
    require([(int(s["hits"]),int(s["chain"])) for s in (sm[end*hz-1] for end in (10,22,34,46))]
            ==[(3,1),(1,0),(0,0),(0,0)],"B7 各轮结算错误")
    checkpoints = {f:reason for f,(reason,_) in expected.items() if f<10*hz and reason!="Start"}
    checkpoints.update({10*hz-1:"None",10*hz:"Reset"})
    checkpoints.update({f:reason for f,(reason,_) in expected.items() if r<=f<22*hz})
    checkpoints[22*hz-1] = "Finish"
    rows = re.findall(r"(?:^|Display: )M1Resource (.*)",raw,re.M)
    require(len(rows)==len(checkpoints)==raw.count("M1Resource "),"B7 资源检查点不全")
    for row,(f,reason) in zip(rows,checkpoints.items(),strict=True):
        item = qa.fields(re.findall(r"(\w+)=(\S+)",row))
        s = sm[f]
        require(item["expected"]==reason and item["errors"]=="0"
                and all(item[k]==str(s[k]) for k in ("frame","round","id","hits")),
                f"f{f} B7 资源检查点与事件或样本不符")
        close(item["qi"],float(s["qi"]))
        close(item["regen"],3*float(s["t"]))
        if f<10*hz:
            close(item["cd"],float(s["pullCD"]))
            require(item["chains"]==s["chain"],f"f{f} B7 连招不符")
        else:
            for key,source in (("t","t"),("real","real"),("pull","pullCD"),("burst","burstCD")):
                close(item[key],float(s[source]))
    hints = re.findall(r"M1Released frame=(\d+) free=(\d+) id=(\d+) qi=(\S+) cd=(\S+) hint=(.*?) errors=0",raw)
    require(len(hints)==len(released)==raw.count("M1Released "),"B7 就绪提示不完整")
    for (f,is_free,serial,qi,cd,hint),(at,text) in zip(hints,released.items(),strict=True):
        s=sm[at]
        require(int(f)==at and hint==text and serial==s["id"] and int(is_free)==(s["mode"]=="Free"),
                f"f{at} B7 提示、模式或清除不符")
        close(qi,float(s["qi"]))
        close(cd,float(s["burstCD"]))
    print("B7 固定步长专项",hz,run["run"],len(sm),"帧，资源、冷却、恢复和提示日志自洽，HUD 待目验")


def capture_only(root,raw_root,build):
    """只读合样。无 Release 和正式场次回执时禁止调用正式入口结论。"""
    errors = []
    identities = set()
    for hz,token,paths in discover(root.iterdir(),errors):
        base = paths["log"].with_suffix("")
        raw = paths["log"].read_bytes().decode("utf-8")
        tags = qa.read_log(raw)
        identity(tags,hz,token,build)
        realtime(tags,hz)
        binary = one(tags["Binary"],"同场模块")
        origin = one(rows(raw,"Origin"),"来源")
        require(binary["run"]==token==origin["run"] and tags["closed"],"模块或退出不符")
        identities.add((binary["module"],binary["bytes"],binary["md5"],origin["receipt"],origin["assisted"]))
        sim,views = rows(raw,"Realtime"),rows(raw,"Video")
        validate_clocks(tags,sim,views,hz)
        gameplay(tags,sim,hz)
        table = list(mapping(sim,views))
        rec = receipt(raw,sim,views,hz,token)
        rec["bindings"] = readback(base,raw,table,rec["surface"],hz,token,build,raw_root)
        compare(json.loads(paths["json"].read_bytes(),object_pairs_hook=qa.fields),rec)
        movie(paths["mp4"],rec["surface"],table,rec["bindings"])
        print(hz,token,"assisted",origin["assisted"],"帧数",len(table),"原件",rec["bindings"]["rawSHA256"])
        report(tags,rec,table)
    require(not errors and len(identities)==1,str(errors) or "两场模块或版本不同")
    print("仅合样原件链复算，未签正式资产、场次回执、普通入口或 C2",identities)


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
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("--build")
    parser.add_argument("--resource-proof",action="store_true",help="位置参数传单场 46s B7 专项日志，另传 --build")
    parser.add_argument("--capture-only",type=Path,metavar="RAW_DIR",help="独立合样原帧目录，不签正式验收")
    asset_options(parser)
    parser.add_argument("--hill-court", action="store_true")
    parser.add_argument("--receipt", type=Path, help="同版干净构建回执")
    parser.add_argument("--history", action="store_true", help="仅复核历史样本")
    parser.add_argument("--params", type=Path, help="本批 combat_params.json 原件，强制后山集成版")
    args = parser.parse_args()
    try:
        if args.root is None:
            require(args.rig and args.content and not (args.build or args.receipt or args.params
                    or args.hill_court or args.capture_only or args.resource_proof),
                    "独立验包仅传 --rig 和 --content，可加 --history 查旧 CL05")
            verify_assets(args.rig,args.content,archive=args.history)
            print("仅核对冷读与包，未核正式入口、正式发布或实机效果")
            raise SystemExit(0)
        require(args.build,"双档复核需 --build")
        if args.resource_proof:
            require(not (args.receipt or args.rig or args.content or args.params or args.hill_court or args.history or args.capture_only),
                    "B7 专项独立核对")
            resource_proof(args.root.read_bytes().decode("utf-8"),args.build)
            raise SystemExit(0)
        if args.capture_only:
            require(not (args.receipt or args.rig or args.content or args.params or args.hill_court or args.history),
                    "合样原件核算不可混入正式入口参数")
            capture_only(args.root,args.capture_only,args.build)
            raise SystemExit(0)
        issues = audit(args.root, args.build, hill_court=args.hill_court, params=args.params,
                       history=args.history,proof=release(args))
    except (OSError, ValueError, KeyError, TypeError, csv.Error, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    for issue in issues:
        print("需复核", issue)
    print("证据有缺口" if issues else "双档自动回放数据自洽", "｜ 真人、画面、实机听感与最终验收均未签署")
    raise SystemExit(int(bool(issues)))
