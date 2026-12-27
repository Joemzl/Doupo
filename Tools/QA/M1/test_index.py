"""python -X utf8 -B Tools/QA/M1/test_index.py <b6df0c4 原始批次目录> [Boundary02 试装目录 [CL05Nape 正式工程根]]"""
from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
from io import StringIO
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import index as ix

BUILD = "b6df0c4834a56c4f708ff862b7e753d60964f208"
DATA = json.dumps({"training_hill_court":ix.live.COURT},indent=2).replace("\n","\r\n").encode()
SHA = hashlib.sha256(DATA).hexdigest().upper()
MD5 = hashlib.md5(DATA,usedforsecurity=False).hexdigest().upper()
FLAGS = f"-M1ConfigSHA256={SHA} -M1ConfigBytes={MD5}"
LOAD = (f"LogTemp: Display: M1HillCourt source=json sha256={SHA} bytesMatch=1 lesson=140.00 "
        "lock_orbit_deg_per_sec=180.00 free_arm_m=4.3000 lock_arm_m=4.8500 pivot_height_m=1.4000 "
        "shoulder_right_m=0.8500 close_yaw_deg=25.000 pitch_deg=-14.000 fov_4_3_deg=68.000 "
        "punch_reach_m=1.1000 post_stop_m=0.6600 lesson_distance_m=1.4000")
POLICY = ("LogTemp: Display: M1SourcePolicy official=1 c3=1 arc=1 garment=1 "
          "root=/Game/Doupo/Characters/XiaoYan/Teen/QingYi")


class Index(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def read(name):
            return (ROOT/(name+".log")).read_text(encoding="utf-8-sig")
        cls.auto = read("Automation")
        cls.motion = ix.qa.read_log(read("Motion-30"))
        ix.qa.verify_run(cls.motion, BUILD, 30)
        cls.replay = ix.qa.read_log(read("Replay-60"))

    def test_all(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(ix.review(ROOT, BUILD,history=True), [])
        self.assertEqual(len(ix.CASES), 19)
        for case in ix.CASES:
            self.assertEqual(out.getvalue().split("待补反例")[0].count("\n"+case+" "), 1)

    def test_approach(self):
        # 仅用于离线错例，不能证明普通入口提示或解除帧。
        lines = []
        for hz,x,y,d,drift in [(30,346.442,-393.019,396.583,5.0548),
                               (60,346.475,-392.960,396.583,5.1742),
                               (120,346.492,-392.930,396.584,5.2333)]:
            for side,p,gap,slide in [(1,f"({x},{y})",d,drift),(-1,"(-194.034,-375.452)",261.596,0)]:
                lines += [f"LogTemp: Display: M1Approach hz={hz} side={side} p={p} d={gap} blocked=1 drift={slide}",
                          f"LogTemp: Display: M1ApproachExit hz={hz} side={side} d=66.000 blocked=0 step=2"]
        raw = "\n".join(lines)
        self.assertEqual(ix.approach(raw)[120,-1],[11,12])
        for old,bad in [(lines[-1],""),(lines[0],lines[0]+"\n"+lines[0]),("side=-1","side=1"),
                        ("blocked=1","blocked=0"),("blocked=0","blocked=1"),("step=2","step=1"),
                        ("d=66.000","d=261.596"),("346.442","345.780"),("d=396.583","d=396.183"),
                        ("drift=5.0548","drift=0"),("blocked=1","blocked=1 bypass=1")]:
            self.assertIn(old,raw)
            with self.subTest(old=old),self.assertRaises(ValueError):
                ix.approach(raw.replace(old,bad,1))

    def test_entry(self):
        for src, bad in [("trial=1 hidden=6","trial=1 hidden=0"), ("players=1 targets=1","players=1 targets=2"),
                         ("M1Ready streamWait=7 replay=0","M1Ready streamWait=7 replay=1"),
                         ("-M1Stop=66","-M1Stop=66 -M1Motion"), ("pull=8 chain=1/0","pull=7 chain=1/0"),
                         ("reach=82 d=140","reach=82 d=141"), ("phase=5 fresh=1","phase=5 fresh=0")]:
            self.assertIn(src, self.auto)
            with self.subTest(src=src), self.assertRaises(ValueError):
                ix.entry(self.auto.replace(src,bad), BUILD, False)

    def normal_log(self):
        # 合成入口只验字段，不能当作实机。非回放的内部 GUID 独立生成。
        raw = f"""LogInit: Command Line: -game -M1Build={BUILD} -M1RunId={'a'*32} -M1Branch=play -M1Reach=110 -M1Stop=66
LogTemp: Display: M1Run build={BUILD} dirty=0 fixed=0 nullrhi=0 branch=play run={'b'*32}
LogTemp: Display: M1Start map=L_Training reach=110 shoulder=45 replay=0
LogTemp: Display: M1Contact reach=110 stop=66
LogTemp: Display: M1Assets environment=1 target=1 skin=1 effects=6 line=1 wave=1
LogTemp: Display: M1Takes total=30 edges=8 backPair=1
LogTemp: Display: M1Ready streamWait=1 replay=0 shading=ready reach=110 stop=66 shoulder=45 free=480 lock=580 height=170 close=0
LogTemp: Display: M1Sources fixture=0 trial=0 short=0 takes=30 skin=/Game/Hero.Hero target=/Game/Court/SM_TrainingTarget.SM_TrainingTarget court=/Game/Court
LogExit: Exiting.
Log file closed,"""
        for package in ["/Game/Hero","/Game/Court/SM_TrainingTarget"]+[f"/Game/A_QY_{i}" for i in ix.live.TAKES]:
            raw = f"LogTemp: Display: M1Asset requested={package} actual={package}.{package.split('/')[-1]}\n"+raw
        return raw

    def test_entry_kind(self):
        game = self.normal_log()
        pie = game.replace("map=L_Training","map=UEDPIE_0_L_Training")
        pie = re.sub(r"LogInit: Command Line: .*","LogInit: Command Line: Doupo.uproject",pie)
        ix.ordinary(game,ix.qa.read_log(game))
        ix.ordinary(pie,ix.qa.read_log(pie),pie=True)
        for raw,editor in [(game,True),(pie,False),(self.auto,True),
                           (game.replace("map=L_Training","map=UEDPIE_0_L_Training"),False),
                           (pie.replace("Doupo.uproject","Doupo.uproject -RenderOffscreen"),True),
                           (pie.replace("Doupo.uproject","Doupo.uproject -QA02Slate="+"c"*32),True),
                           (pie+"\nLogTemp: Display: QA02Origin id=removed",True),
                           (game+"\nLogPluginManager: Mounting External plugin SlatePlay",False),
                           (pie+"\nLogAutomationController: M1Entry trial=1 viewport=1",True),
                           (game.replace("-game","-game -ExecCmds=\"Automation RunTests Doupo.\""),False)]:
            with self.assertRaises(ValueError):
                ix.ordinary(raw,ix.qa.read_log(raw),pie=editor)

    def test_slate(self):
        import numpy as np
        token = "a"*32
        lines = ["LogInit: Command Line: -Plugin=D:/Probe/SlatePlay.uplugin "
                 f"-EnablePlugins=SlatePlay -QA02Slate={token} -QA02Window",
                 "LogPluginManager: Mounting External plugin SlatePlay",
                 f"LogTemp: Display: QA02Main id={token} wait=2.003 process=1 native=1 slate=1 active=1 top=1 passive=0",
                 f"LogTemp: Display: QA02Origin id={token} mode=EditorSlate host=0 null=0",
                 "LogTemp: Display: M1Start map=UEDPIE_0_L_Training",
                 f"LogTemp: Display: QA02Viewport id={token} map=UEDPIE_0_L_Training size=X=128 Y=100",
                 'Tracing Screenshot "Frame0" taken with size: 128 x 100']
        keys = "Tab Tab W W " + "LeftMouseButton "*6 + "S SpaceBar SpaceBar S One One Two Two"
        for i,(key,edge) in enumerate(zip(keys.split(),"010101010100110101",strict=True),1):
            lines.append(f"LogTemp: Display: QA02Input id={token} step={i} key={key} edge={edge}")
        lines.extend(['Tracing Screenshot "Frame19" taken with size: 128 x 100',
                      f"LogTemp: Display: QA02Result id={token} PASS step=20 walk=1",
                      f"LogTemp: Display: QA02EndPIE id={token} step=20",
                      f"LogTemp: Display: QA02Stopped id={token} end=1 active=0",
                      "LogExit: Exiting.","Log file closed,"])
        raw = "\n".join(lines)
        root = Path(__file__).resolve().parents[3]/"Saved/QA02"
        root.mkdir(exist_ok=True,parents=True)
        with TemporaryDirectory(dir=root) as tmp:
            folder = Path(tmp)/token
            folder.mkdir()
            def check(data):
                return ix.slate_input(data,ix.qa.read_log(data),folder)
            for i in (0,19):
                frame = np.zeros((100,128,3),dtype=np.uint8)
                frame[30:60+i]=255
                self.assertTrue(ix.batch.cv2.imwrite(str(folder/f"Frame{i}.png"),frame))
            check(raw)
            owned = raw.replace("-QA02Window","-QA02Window -QA02ExitOwned")
            with self.assertRaises(ValueError):
                check(owned)
            check(owned.replace("LogExit:",f"LogTemp: Display: QA02Close id={token} owned=1\nLogExit:"))
            isolated = "\n".join(line for line in lines if "QA02Main" not in line).replace(
                "-QA02Window","-QA02Isolated -RenderOffscreen -unattended")
            ix.slate_input(isolated,ix.qa.read_log(isolated),folder,"SlateOffscreen")
            for txt,bad_role in [(raw,"SlateOffscreen"),(raw,"PlayOnly"),(isolated,"Slate"),
                                 (isolated,"PlayOnly"),(isolated.replace("-unattended",""),"SlateOffscreen"),
                                 (isolated.replace("-QA02Isolated","-QA02OwnHost"),"SlateOffscreen")]:
                with self.assertRaises(ValueError):
                    ix.slate_input(txt,ix.qa.read_log(txt),folder,bad_role)
            for old,bad in [("step=8","step=9"),("key=W","key=S"),("walk=1","walk=0"),
                            ("host=0","host=1"),("QA02Window","QA02Window -M1Trace"),
                            ("QA02Window","QA02Window -RenderOffscreen"),("External","Project"),
                            ("Frame19","Frame0"),("size=X=128","size=X=129"),
                            ("end=1","end=0"),("QA02EndPIE","MissingEnd"),
                            ("native=1","native=0"),("top=1","top=0"),("passive=0","passive=1"),
                            ("QA02Window","QA02Window -QA02ObserveOnly"),("QA02Main","Missing"),
                            ("LogExit:", "Fatal error!\nLogExit:"),("active=0","active=1"),
                            ("LogExit:","QA02Focus initial=1\nQA02Focus initial=1\nLogExit:"),
                            ("PASS","FAIL"),("id="+token,"id="+"b"*32)]:
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    check(raw.replace(old,bad,1))
            (folder/"Frame19.png").write_bytes((folder/"Frame0.png").read_bytes())
            with self.assertRaises(ValueError):
                check(raw)
            with TemporaryDirectory(dir=root) as a_dir:
                first = Path(a_dir)/token
                first.mkdir()
                (first/"Frame0.png").write_bytes((folder/"Frame0.png").read_bytes())
                a = "\n".join(lines[:5]+[
                    f"LogTemp: Display: QA02Passive id={token} map=UEDPIE_0_L_Training size=X=128 Y=100 focus=0 input=0",
                    f"LogTemp: Display: QA02Readback id={token} viewport=game age=2.211 size=X=128 Y=100",
                    f"LogTemp: Display: QA02Result id={token} PLAY_ONLY step=0 walk=0"]+lines[-4:])
                a = a.replace("-QA02Window","-QA02Window -QA02ObserveOnly").replace(
                    "EditorSlate","ObserveOnly").replace("passive=0","passive=1").replace(
                    "process=1 native=1","process=0 native=0").replace("step=20","step=0")
                ix.slate_input(a,ix.qa.read_log(a),first,"PlayOnly")
                self.check_play_only_player(a,first)
                for old,bad in [("age=2.211","age=0.211"),("viewport=game","viewport=editor"),
                                ("QA02Readback","Missing"),("input=0","input=1"),
                                ("LogExit:","LogTemp: Display: QA02Focus initial=1\nLogExit:"),
                                ("LogExit:","LogTemp: Display: QA02Pointer step=2\nLogExit:"),
                                ("QA02ObserveOnly","QA02CloseBlank")]:
                    broken=a.replace(old,bad)
                    with self.subTest(bad=bad),self.assertRaises(ValueError):
                        ix.slate_input(broken,ix.qa.read_log(broken),first,"PlayOnly")

    def check_play_only_player(self,window,folder):
        """只合成回执与实装日志，走完整 player 路径，不能把无输入当成已打拳。"""
        token = "b"*32
        ident = "c"*32
        data = json.dumps({"training_hill_court":ix.live.COURT|ix.live.NEAR}).encode()
        md5 = hashlib.md5(data,usedforsecurity=False).hexdigest()
        sha = hashlib.sha256(data).hexdigest()
        near = " ".join(f"{k}={v}" for k,v in ix.live.NEAR.items())
        load = LOAD.replace(SHA,"unmeasured").replace("bytesMatch=1","bytesMatch=0")
        assets = [line for line in self.library_log().splitlines() if re.search(
            r"Display: M1(?:Asset|Assets|Takes|Contact|MotionC3|Arc|Rig|Library|Pass|Circle|Sources|SourcePolicy) ",line)]
        _,binary,_ = self.single_log()
        world = "/Game/Doupo/Maps/UEDPIE_0_L_Training"
        reset = "LogTemp: Display: M1Event round=1 id=0 event=Reset action=Idle t=0 real=0 hits=0 damage=0 qi=50 d=550 frame=0"
        logs = [f"LogWorld: Bringing World {world}.L_Training up for play",
                f"LogTemp: Display: M1Origin run={token} receipt=manual utc=2026-12-27T17:05:46.674Z "
                f"role=PIE pie=1 game=0 auto=0 assisted=0 replay=0 offscreen=0 map={world}",binary,
                f"LogTemp: Display: M1Run run={token} build=unversioned branch=local dirty=0 engine=5.8 fixed=0 nullrhi=0",
                f"{load} {near} md5={md5} run={token}",*assets,reset,
                f"LogTemp: Display: M1Start map=UEDPIE_0_L_Training reach=110 shoulder=85 replay=0 run={token}",
                f"LogTemp: Display: M1Ready run={token} replay=0 shading=ready reach=110 stop=66 shoulder=85 "
                "free=430 lock=485 height=140 close=25 orbit=180 inputFov=68"]
        raw = window.replace("LogTemp: Display: M1Start map=UEDPIE_0_L_Training","\n".join(logs))
        files = {k:"f"*64 for k in ("Doupo.uproject","Source/Doupo/Private/Training/TrainingTelemetry.cpp",
            "Content/Doupo/Maps/L_Training.umap","Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit.umap",
            *(f"Config/Training/C3/{k}.bin" for k in ("arc","hands","target","yield")),
            *("Content/"+p[6:]+".uasset" for p in re.findall(r"requested=(\S+)",raw)))}
        files["data/combat_params.json"]=sha
        record = dict(build=BUILD,module="UnrealEditor-Doupo.dll",md5="E"*32,sha256="D"*64,paramsSHA256=sha,files=files)
        cert = dict(record,receipt=ident,run=token,role="PlayOnly",unassisted=False,QA02Slate=folder.name,
                    framesSHA256={"Frame0.png":ix.qa.hash_file(folder/"Frame0.png")})
        for key,kind in (("origin","M1Origin"),("sources","M1Sources"),("QA02EndPIE","QA02EndPIE"),("QA02Stopped","QA02Stopped")):
            cert[key]=next(line for line in raw.splitlines() if kind+" " in line)
        record.update(id=ident,changes=[],target="Editor",paramsMD5=md5,builtUtc="2026-12-27T17:04:54.4836956Z",
                      digest=hashlib.sha256(json.dumps(files,separators=(",",":")).encode()).hexdigest())
        path=folder.parent/f"Build-{ident}.json"
        path.write_text(json.dumps(record),encoding="utf8")
        proof=ix.live.Release(path,record["digest"],ix.live.ROOT+ix.live.SKELETON+"."+ix.live.SKELETON,"5.8")
        def check(text,role="PlayOnly"):
            cert["logSHA256"]=hashlib.sha256(text.encode()).hexdigest()
            path.with_name(f"Receipt-Editor-{token}.json").write_text(json.dumps(cert),encoding="utf8")
            with redirect_stdout(StringIO()):
                return ix.player(text,BUILD,params=data,pie=True,receipt=proof,slate=folder,role=role)
        self.assertEqual(check(raw),token)
        for bad in ("",reset+"\n"+reset,reset.replace("Idle","Punch1"),reset.replace("550","220"),
                    reset+"\nLogTemp: Display: M1ArcEvent frame=1",reset+"\nLogTemp: Display: M1Lesson step=1 frame=1",
                    reset+"\nLogTemp: Display: M1Input frame=1",
                    reset+"\n"+reset.replace("Reset action=Idle","Hit action=Punch1")):
            with self.subTest(event=bad),self.assertRaises(ValueError):
                check(raw.replace(reset,bad))
        for old,bad in (("core=30","core=29"),("official=1","official=0"),("md5="+md5,"md5="+"0"*32),
                        ("shading=ready","shading=pending"),("bytes=967680","bytes=0")):
            with self.subTest(field=old),self.assertRaises(ValueError):
                check(raw.replace(old,bad))
        with patch.dict(cert,role="Slate"),self.assertRaises(ValueError):
            check(raw)
        # 同一场建场字段移至无插件普通 PIE，缺拳时必须拒绝，不能靠 role 字符串跳过。
        normal = "\n".join(["LogInit: Command Line: -NoSplash",*logs,"LogExit: Exiting.","Log file closed,"])
        with redirect_stdout(StringIO()),self.assertRaisesRegex(ValueError,"缺徒手结算"):
            ix.player(normal,BUILD,params=data,pie=True,receipt=proof,role="PlayOnly")

    def test_near_config(self):
        data = json.dumps({"training_hill_court":ix.live.COURT|ix.live.NEAR}).encode()
        md5 = hashlib.md5(data,usedforsecurity=False).hexdigest()
        sha = hashlib.sha256(data).hexdigest()
        load = LOAD.replace(SHA,sha)+" md5="+md5+(
            " near_lock_yaw_deg=66.000 near_free_yaw_deg=50.000 near_full_m=1.0800"
            " near_end_m=1.7000 dodge_follow_deg_per_sec=255.000")
        raw = self.court_log().replace(LOAD,load).replace(SHA,sha).replace(MD5,md5)
        with redirect_stdout(StringIO()):
            self.assertTrue(ix.live.configuration(raw,ix.qa.read_log(raw),data)["current"])
            self.assertFalse(ix.live.configuration(self.court_log(),ix.qa.read_log(self.court_log()),DATA)["current"])
            for k in ix.live.NEAR:
                for value in ("",k+"=0"):
                    bad = re.sub(k+r"=\S+",value,raw)
                    with self.subTest(k=k),self.assertRaises(ValueError):
                        ix.live.configuration(bad,ix.qa.read_log(bad),data)
            with self.assertRaises(ValueError):
                ix.live.configuration(self.court_log(),ix.qa.read_log(self.court_log()),data)

    def single_log(self):
        token = "b"*32
        module = f"LogTemp: Display: M1Binary run={token} md5={'e'*32} bytes=967680 module=UnrealEditor-Doupo.dll"
        raw = "\n".join(["LogInit: Command Line: -game",
                         "LogWorld: Bringing World /Game/Doupo/Maps/L_Training.L_Training up for play",
                         f"LogTemp: Display: M1Origin run={token} role=Game pie=0 game=1 auto=0 assisted=0 "
                         "replay=0 offscreen=0 map=/Game/Doupo/Maps/L_Training",
                         module,f"LogTemp: Display: M1Run run={token}",LOAD+" run="+token,
                         f"LogTemp: Display: M1Sources run={token}",f"LogTemp: Display: M1SourcePolicy run={token}",
                         "LogTemp: Display: M1Event round=1 id=0 event=Reset action=Idle t=0 real=0 hits=0 damage=0 qi=50 d=550 frame=0",
                         f"LogTemp: Display: M1Start map=L_Training replay=0 run={token}",
                         f"LogTemp: Display: M1Ready run={token}","LogExit: Exiting.","Log file closed,"])
        return raw,module,token

    def test_one_run(self):
        raw,module,token = self.single_log()
        self.assertEqual(ix.live.session(raw,ix.qa.read_log(raw))["module"],"UnrealEditor-Doupo.dll")
        pie = raw.replace("-game","").replace("Game pie=0 game=1","PIE pie=1 game=0").replace(
            "Maps/L_Training","Maps/UEDPIE_0_L_Training").replace("map=L_Training","map=UEDPIE_0_L_Training")
        ix.live.session(pie,ix.qa.read_log(pie),pie=True)
        for old,bad in [(module,""),(module,module+"\n"+module),(module,module.replace(token,"c"*32)),
                        (LOAD+" run="+token,LOAD+" run="+"a"*32),(LOAD,LOAD+"\n"+LOAD),
                        ("auto=0","auto=1"),("role=Game","role=AutoPIE"),("assisted=0","assisted=1"),
                        ("M1Sources run="+token,"M1Sources run="+"a"*32),
                        ("M1Ready run="+token,"M1Ready run="+"a"*32),
                        ("Maps/L_Training","Maps/Other"),("bytes=967680","bytes=0"),("event=Reset","event=Hit")]:
            changed = raw.replace(old,bad)
            with self.assertRaises(ValueError):
                ix.live.session(changed,ix.qa.read_log(changed))

    def test_build_pair(self):
        # 构建与逐场回执仅在内存合成。保留 BOM 和 CRLF，不能用规范化后的文本复算。
        raw,_,token = self.single_log()
        raw = "\ufeff"+raw.replace("\n","\r\n").replace("role=Game",
            "receipt=manual utc=2026-12-27T17:05:46.674Z role=Game").replace(
            "M1Run run=","M1Run build=unversioned dirty=0 engine=5.8 run=").replace(
            "M1Sources run=","M1Rig skeleton=SK.SK\r\nLogTemp: Display: M1Library run="+token+
            "\r\nLogTemp: Display: M1Sources run=")
        files = {k:"F"*64 for k in ["Doupo.uproject","Source/Doupo/Private/Training/TrainingTelemetry.cpp",
            "Content/Doupo/Maps/L_Training.umap","Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit.umap",
            "Config/Training/C3/arc.bin","Config/Training/C3/hands.bin","Config/Training/C3/target.bin",
            "Config/Training/C3/yield.bin"]}
        files["data/combat_params.json"]=SHA
        ident = "a"*32
        record = dict(build=BUILD,module="UnrealEditor-Doupo.dll",md5="E"*32,sha256="D"*64,paramsSHA256=SHA,files=files)
        cert = dict(record,receipt=ident,run=token,role="Game",unassisted=True)
        record.update(id=ident,changes=[],target="Editor",paramsMD5=MD5,builtUtc="2026-12-27T17:04:54.4836956Z",
                      digest=hashlib.sha256(json.dumps(files,separators=(",",":")).encode()).hexdigest().upper())
        release = ix.live.Release(Path("Build-"+ident+".json"),record["digest"],"SK.SK","5.8")
        def sign(text):
            cert.update(logSHA256=hashlib.sha256(text.encode()).hexdigest(),
                        origin=next(s for s in text.splitlines() if "M1Origin " in s),
                        sources=next(s for s in text.splitlines() if "M1Sources " in s))
        def check(text,rt=False):
            inputs = [record,cert]
            if rt:
                inputs.append(exit_record)
            with patch.object(Path,"read_bytes",side_effect=[json.dumps(x).encode() for x in inputs]), \
                    redirect_stdout(StringIO()):
                return ix.live.provenance(text,ix.qa.read_log(text),BUILD,dict(sha256=SHA.lower(),md5=MD5.lower()),
                                          release,exit_dir=Path("RT"),realtime=rt)
        sign(raw)
        self.assertEqual(check(raw)[1],record["sha256"])
        for obj,key,bad in [(record,"changes",[" M config"]),(record,"digest","0"*64),
                            (record,"builtUtc","2026-12-28T17:04:54Z"),(record,"paramsMD5","0"*32),
                            (record,"md5","0"*32),(record,"build","0"*40),(cert,"run","c"*32),
                            (cert,"role","AutoPIE"),(cert,"receipt","c"*32),(cert,"files",{}),
                            (cert,"origin",""),(cert,"sources",""),(cert,"logSHA256","0"*64)]:
            with self.subTest(key=key),patch.dict(obj,{key:bad}),self.assertRaises(ValueError):
                check(raw)
        with self.assertRaises(ValueError):
            check(raw.replace("\r\n","\n"))
        pie = raw.replace("-game","-QA02Window").replace("Game pie=0 game=1","PIE pie=1 game=0").replace(
            "Maps/L_Training","Maps/UEDPIE_0_L_Training").replace("map=L_Training","map=UEDPIE_0_L_Training")
        folder=Path("c"*32)
        for role in ("PlayOnly","SlateOffscreen","Slate"):
            count=0 if role=="PlayOnly" else 20
            end=f"LogTemp: Display: QA02EndPIE id={folder.name} step={count}"
            stop=f"LogTemp: Display: QA02Stopped id={folder.name} end=1 active=0"
            sample=pie.replace("LogExit:",end+"\r\n"+stop+"\r\nLogExit:")
            if role=="SlateOffscreen":
                sample=sample.replace("offscreen=0","offscreen=1").replace("-QA02Window","-QA02Isolated -RenderOffscreen")
            with patch.dict(cert,role=role,unassisted=False,QA02Slate=folder.name,QA02EndPIE=end,QA02Stopped=stop,
                            framesSHA256={f"Frame{i}.png":"F"*64 for i in ((0,) if count==0 else (0,19))}):
                sign(sample)
                def verify():
                    with patch.object(Path,"read_bytes",side_effect=[json.dumps(x).encode() for x in (record,cert)]), \
                            patch.object(ix.qa,"hash_file",return_value="f"*64), redirect_stdout(StringIO()):
                        return ix.live.provenance(sample,ix.qa.read_log(sample),BUILD,
                            dict(sha256=SHA.lower(),md5=MD5.lower()),release,realtime=False,pie=True,
                            slate=folder,editor_role=role)
                verify()
                for key,bad in [("role","PIE"),("unassisted",True),("QA02Slate",token),
                                ("QA02EndPIE","wrong"),("QA02Stopped","wrong"),("framesSHA256",{})]:
                    with patch.dict(cert,{key:bad}),self.subTest(role=role,key=key),self.assertRaises(ValueError):
                        verify()
        rt = raw.replace("-game",f"-game -M1Realtime -M1Replay -M1Receipt={ident}").replace(
            "receipt=manual","receipt="+ident).replace("role=Game","role=Realtime").replace(
            "replay=0","replay=1").replace("unversioned",BUILD).replace("M1Run ","M1Run fps=60 ").replace(
            "LogExit:","LogTemp: Display: M1Result PASS frames=912\r\nLogExit:")
        cert.update(role="Realtime",unassisted=False)
        sign(rt)
        exit_record = dict(invocation=token,mode="Realtime",fps=60,build=BUILD,receipt=ident,code=0,
                           logClosed=True,fatal=False,normal=True,logSHA256=cert["logSHA256"],
                           startUtc="2026-12-27T17:05:42.1200000Z",endUtc="2026-12-27T17:06:07.1234567Z")
        cert["engineExit"] = dict(exit_record,startUtc="2026-12-27T17:05:42.12Z")
        self.assertEqual(check(rt,True)[0],ident)
        for bad_exit in (None,dict(exit_record,code=False),dict(exit_record,fps=30)):
            with patch.dict(cert,engineExit=bad_exit),self.assertRaises(ValueError):
                check(rt,True)
        fixed = rt.replace("-M1Realtime ","").replace("role=Realtime","role=Replay")
        def fixed_check(text):
            with patch.object(Path,"read_bytes",return_value=json.dumps(record).encode()):
                ix.test_build(text,ix.qa.read_log(text),BUILD,dict(sha256=SHA.lower(),md5=MD5.lower()),
                              release,"Replay")
        fixed_check(fixed)
        for bad in (fixed.replace("M1Sources run="+token,"M1Sources run="+"c"*32),
                    fixed.replace("role=Replay","role=Game"),fixed.replace("dirty=0","dirty=1")):
            with self.assertRaises(ValueError):
                fixed_check(bad)
        for bad in (rt.replace("e"*32,"d"*32),rt.replace("-M1Receipt="+ident,""),
                    rt.replace("engine=5.8","engine=5.7"),rt.replace("skeleton=SK.SK","skeleton=Old.Old"),
                    rt.replace("-M1Receipt="+ident,"-M1Receipt="+"f"*32),
                    rt.replace("M1Sources ", "M1Asset requested=/Game/Doupo/Unknown\r\nLogTemp: Display: M1Sources ")):
            sign(bad)
            cert["engineExit"]["logSHA256"]=exit_record["logSHA256"]=cert["logSHA256"]
            with self.assertRaises(ValueError):
                check(bad,True)

    def test_normal_source_only(self):
        raw = self.normal_log()
        self.assertEqual(ix.player(raw, BUILD,history=True), "b"*32)
        for key,bad in [("fixture=0","fixture=1"),("trial=0","trial=1"),("shading=ready","shading=wait"),
                        ("actual=/Game/Hero","actual=None"),("/Game/Hero","/Game/Trials/Hero"),
                        ("close=0","close=25"),("A_QY_Land","A_QY_Unknown")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ix.player(raw.replace(key,bad),BUILD,history=True)
        for flag in ("M1Fixture","M1FitA","M1NoShake","M1Replay","M1Clean","M1Side","M1CloseView",
                     "M1Legacy","M1NoFX","M1Unlocked","M1Reach=82","M1Dirty","NullRHI","UseFixedTimeStep"):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                ix.player(raw.replace("-game", "-game -"+flag), BUILD,history=True)
        with self.assertRaises(ValueError):
            ix.player(raw.replace("replay=0","replay=1"),BUILD,history=True)

    def court_log(self):
        # 合成正式路径与 M1 字段，只验证解析、拒收逻辑，不作为实机记录。
        root = "/Game/Doupo/Characters/XiaoYan/Teen/QingYi/"
        raw = (self.normal_log().replace(" -M1Reach=110 -M1Stop=66","")
               .replace("shoulder=45","shoulder=85").replace("free=480 lock=580 height=170 close=0",
                   "free=430 lock=485 height=140 close=25 orbit=180 inputFov=68")
               .replace("/Game/Hero",root+"SK_XiaoYan_Teen_QingYi").replace(".Hero",".SK_XiaoYan_Teen_QingYi")
               .replace("/Game/A_QY_",root+"A_QY_")
               .replace("/Game/Court","/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit"))
        for i in (1,2,3):
            for d in ix.live.BANDS:
                name = f"A_QY_Arc{i}_{d:03}"
                raw += f"\nLogTemp: Display: M1Asset requested={root}{name} actual={root}{name}.{name}"
        raw = raw.replace("-game","-game "+FLAGS)
        raw += f"""
{LOAD}
{POLICY}
LogTemp: Display: M1MotionC3 back=18 settle=13 jump=34 land=13 static=1
LogTemp: Display: M1Arc clips=27 body=QingYi query=Hand02 post=UE03 yield66=1
LogTemp: Display: M1ArcEvent frame=12 round=1 id=1 event=Hit fit=66 low=66 high=79 alpha=0 sector=1 end=1 swept=0 t=0.22 real=0.22
LogTemp: Display: M1Event round=1 id=1 event=Hit action=Punch1 t=0.22 real=0.22 hits=1 damage=25 qi=58.66 d=66 frame=12"""
        return raw

    def library_log(self):
        raw = self.court_log()
        token = "b"*32
        with self.assertRaisesRegex(ValueError,"63 段"):
            ix.live.source(raw,False,court=True)
        raw = raw.replace("M1Sources ","M1Sources run="+token+" ").replace(POLICY,POLICY+" run="+token)
        raw = raw.replace("body=QingYi","body=SK_XiaoYan_Teen_QingYi post=12f3bdd pose=6698822").replace(" post=UE03","")
        raw += f"""
LogTemp: Display: M1Rig skeleton={ix.live.ROOT}{ix.live.SKELETON}.{ix.live.SKELETON} driver=307af89 valid=1
LogTemp: Display: M1Library run={token} core=30 arc=27 pass=2 circle=4 official=1
LogTemp: Display: M1Pass clips=2 source=8823a89
LogTemp: Display: M1Circle clips=4 source=14bbe0b"""
        with self.assertRaisesRegex(ValueError,"63 段"):
            ix.live.source(raw,False,court=True)  # 只改日志计数
        for name in ("PassSideL","PassSideR","CircleL066","CircleR066","CircleL108","CircleR108"):
            p = ix.live.ROOT+"A_QY_"+name
            raw += f"\nLogTemp: Display: M1Asset requested={p} actual={p}.A_QY_{name}"
        return raw

    def test_library(self):
        raw = self.library_log()
        token = "b"*32
        p = ix.live.ROOT+"A_QY_CircleR108"
        ix.live.source(raw,False,court=True)
        for old,new in [("core=30","core=63"),("arc=27","arc=26"),("pass=2","pass=1"),
                        ("circle=4","circle=0"),("circle=4 official=1","circle=4 official=0"),
                        ("M1Library run="+token,"M1Library run="+"a"*32),("M1Pass ","M1Missing "),
                        ("M1Rig ","M1Missing "),("valid=1","valid=0"),("source=14bbe0b","source=unknown"),
                        ("A_QY_Arc1_066","A_QY_Arc1_079"),("A_QY_CircleR108","A_QY_CircleL066"),
                        ("A_QY_PassSideR","A_QY_PassSideL"),("yield66=1","yield66=0"),
                        ("/A_QY_CircleL108","/Trials/A_QY_CircleL108"),
                        ("actual="+p,"actual="+p+"!"),("M1Library ","M1Library run="+token+"\nLogTemp: Display: M1Library ")]:
            self.assertIn(old,raw)
            with self.subTest(old=old),self.assertRaises(ValueError):
                ix.live.source(raw.replace(old,new),False,court=True)

    def test_cold(self):
        l = ix.live
        clips = {}
        for key in l.CLIPS:
            n,d,t = l.timing(key)
            clips[key] = dict(nodes=n,sampled_keys=n,read_times=n,source_s=d,ue_s=(n-1)/60,contact_s=t,
                              peak_cm=.08,root_cm=0,root_deg=0,scale_error=0)
        cold = dict(engine="5.8",root=l.ROOT,bones=l.BONES,morphs=sorted(l.MORPHS),
                    slots=["Slot_Head","Slot_Cloth","Slot_Detail"],clips=clips,external=["/Script/AnimationData"],
                    dependency_checked=65,schema="TA10.1",stage="release",mesh=l.SKIN,skeleton=l.SKELETON,
                    package_paths=l.PACKAGES,package_count=65,keys=2393,samples=2393)
        tag = f"/Script/Engine.Skeleton'{l.ROOT}{l.SKELETON}.{l.SKELETON}'".encode()
        packages = {k:b"\xc1\x83\x2a\x9e"+(l.ROOT+k+"\0").encode()+tag for k in l.PACKAGES}
        packages[l.SKIN] += ("\0".join(l.BONES+sorted(l.MORPHS))+"\0").encode()
        packages[l.SKIN] += b"".join((l.ROOT+n+"\0").encode() for n in l.MATERIALS)
        cold["packages"] = {k:hashlib.sha256(v).hexdigest() for k,v in packages.items()}
        for k in l.SURFACES:
            packages[k]=b"\xc1\x83\x2a\x9e"+(l.ROOT+k+"\0").encode()
        for n,part in (("Head","Portrait"),("Cloth","Arms")):
            packages["M_QY_05_"+n]+=b"".join((l.ROOT+t+"\0").encode() for t in sorted(l.TEXTURES) if part in t)
        cold.update(all_package_count=74,all_dependency_checked=74,surface_paths=l.SURFACES,
                    surface_packages={n:hashlib.sha256(packages[n]).hexdigest() for n in l.SURFACES},
                    materials={n:l.ROOT+n+"."+n for n in l.MATERIALS},
                    textures={n:dict(srgb=n.endswith("_BaseColor"),green=n.endswith("_Normal"),sha="f"*64)
                              for n in l.TEXTURES})
        pin=patch.object(l,"CLOTH",cold["surface_packages"]["M_QY_05_Cloth"])
        pin.start()
        self.addCleanup(pin.stop)
        files = {path:cold["packages"][k] for k,path in l.PACKAGES.items()}
        files.update({path:cold["surface_packages"][k] for k,path in l.SURFACES.items()})
        def check(data,formal=True):
            record = dict(files=files,digest=hashlib.sha256(json.dumps(files,separators=(",",":")).encode()).hexdigest())
            def read(p):
                if p.suffix==".uasset":
                    return packages[p.stem]
                return json.dumps(data if p.stem=="cold" else record).encode()
            with patch.object(Path,"read_bytes",autospec=True,side_effect=read),patch.object(Path,"is_file",return_value=True), \
                    patch.object(ix.qa,"hash_file",return_value="fake"),patch.object(l,"release_manifest"),redirect_stdout(StringIO()):
                return l.verify_assets(Path("cold.json"),Path("Content"),Path("Build.json") if formal else None)
        self.assertEqual(check(cold).skeleton,l.ROOT+l.SKELETON+"."+l.SKELETON)
        for k in l.SURFACES:
            removed={n:v for n,v in cold["surface_packages"].items() if n!=k}
            with self.subTest(missing=k),self.assertRaises(ValueError):
                check(dict(cold,surface_packages=removed))
            with patch.dict(files,{l.SURFACES[k]:"a"*64}),self.assertRaisesRegex(ValueError,"主构建"):
                check(cold)
        with patch.dict(cold["surface_packages"],{"M_QY_05_Cloth":"b"*64}),self.assertRaisesRegex(ValueError,"Cloth"):
            check(cold)
        with self.assertRaises(ValueError):
            check(dict(cold,all_dependency_checked=65))
        self.assertIsNone(check(dict(cold,stage="rehearsal"),False))
        for patch_data in (dict(stage="rehearsal"),dict(root=l.ROOT+"Trials/"),dict(bones=l.BONES[::-1]),
                           dict(slots=cold["slots"][::-1]),dict(package_paths=dict(l.PACKAGES,A_QY_Run="Saved/x")),
                           dict(morphs=sorted(l.MORPHS)[:-1]+["Blink"]),dict(dependency_checked=64),
                           dict(external=["/Game/Doupo/Trials/FitA"]),dict(skeleton="other"),
                           dict(package_paths=dict(l.PACKAGES,A_QY_Run="elsewhere")),
                           dict(clips={k:v for k,v in clips.items() if k[5:] not in l.SIDE}),
                           dict(packages=dict(cold["packages"],A_QY_PassSideL="1"*64))):
            with self.subTest(change=list(patch_data)),self.assertRaises(ValueError):
                check(dict(cold,**patch_data))
        for key,field,bad in [("Arc2_066","contact_s",.22),("CircleR066","sampled_keys",25),
                              ("CircleL108","source_s",.5),("PassSideL","nodes",24),
                              ("PassSideR","root_cm",1),("Punch1","peak_cm",float("nan"))]:
            with patch.dict(clips["A_QY_"+key],{field:bad}),self.assertRaises(ValueError):
                check(cold)
        with patch.dict(files,{l.PACKAGES[l.SKIN]:"a"*64}),self.assertRaisesRegex(ValueError,"主构建"):
            check(cold)
        with patch.dict(packages,{l.SKELETON:b"version https://git-lfs"}),self.assertRaisesRegex(ValueError,"LFS"):
            check(cold)
        name = "A_QY_PassSideL"
        with patch.dict(packages,{name:packages[name].replace(tag,b"other")}),self.assertRaisesRegex(ValueError,"骨架"):
            check(cold)
        with patch.dict(packages,{name:packages[name]+b"changed"}),self.assertRaisesRegex(ValueError,"实物与"):
            check(cold)
        missing = dict(cold)
        del missing["morphs"]
        with self.assertRaisesRegex(ValueError,"字段缺项"):
            check(missing)

    def test_nape(self):
        if not RELEASE:
            self.skipTest("未提供 CL05Nape 发布工程")
        l = ix.live
        rig = RELEASE/"SourceArt/Characters/XiaoYan/Teen/QingYi/Rig/TA10/UE/Release.json"
        content = RELEASE/"Content"
        old = "cb6283f04be8a060ab06d4f7ee76aa3997bc58ac76d9ebe70a0661cb0efc5808"
        portrait = l.SURFACES[l.PORTRAIT]
        listing = rig.with_name("Release.sha256").read_bytes()
        files = {p:h for h,p in (s.split("  ") for s in listing.decode().splitlines())}
        self.assertEqual(files[portrait],l.NAPE_SHA)
        scratch = Path(__file__).resolve().parents[3]/"Saved/QA02"
        scratch.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=scratch) as tmp:
            build = Path(tmp)/"Build.json"
            def check():
                digest = hashlib.sha256(json.dumps(files,separators=(",",":")).encode()).hexdigest()
                build.write_text(json.dumps(dict(files=files,digest=digest)),encoding="utf8")
                return l.verify_assets(rig,content,build)
            self.assertIsInstance(check(),l.Release)
            with patch.dict(files,{portrait:old}),self.assertRaisesRegex(ValueError,"主构建"):
                check()  # 即使回执内部摘要自洽，也不能跨版本签入。
            with self.assertRaisesRegex(ValueError,"禁止签入"):
                l.verify_assets(rig,content,build,archive=True)
            with self.assertRaisesRegex(ValueError,"历史 CL05"):
                l.verify_assets(rig,content,archive=True)
            copy = Path(tmp)/"Release.json"
            copy.write_bytes(rig.read_bytes())
            for bad in (listing.replace(l.NAPE_SHA.encode(),old.encode()),listing.replace(b"\n",b"\r\n")):
                copy.with_name("Release.sha256").write_bytes(bad)
                with self.assertRaisesRegex(ValueError,"Release.sha256 非核准"):
                    l.verify_assets(copy,content)

    def test_court_source(self):
        raw = self.court_log()
        self.assertEqual(ix.live.court_source(raw,ix.qa.read_log(raw),False,DATA)["sha256"],SHA.lower())
        with self.assertRaises(ValueError):
            ix.player(raw,BUILD,hill_court=True,params=DATA,history=True)  # 单拳不能冒充完整教学
        for old,bad in [(" -game"," -game -M1FitB"),(" -game"," -game -M1C3"),
                        (" -game"," -game -M1Arm=430"),("M1HillCourt ","M1Removed "),
                        ("body=QingYi","body=FitA_v01"),("trial=0","trial=1"),("orbit=180","orbit=210"),
                        ("free=430","free=480"),("lesson=140","lesson=108"),("yield66=1","yield66=0"),
                        ("back=18","back=16"),("jump=34","jump=32"),
                        ("A_QY_Arc3_066","A_QY_Arc3_079"),("body=QingYi","body=../Saved/Temp")]:
            bad_raw = raw.replace(old,bad)
            self.assertNotEqual(raw,bad_raw)
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                ix.live.court_source(bad_raw,ix.qa.read_log(bad_raw),False,DATA)

    def test_integrated_player(self):
        # 无显式镜头/距离覆盖的 Play 全教学。仅合成字段，不是候选录像。
        raw = self.court_log()
        for step,f in enumerate((10,14,15,17,18),2):
            raw += f"\nLogTemp: Display: M1Lesson step={step} frame={f}"
        for f,i,kind,move,h,d in [(13,2,"Hit","Punch2",2,55),(14,3,"Hit","Punch3",3,100),
                                 (15,4,"DodgeEnd","Dodge",3,100),(16,5,"Arrive","Pull",3,100),
                                 (17,5,"Hit","Pull",4,130),(18,6,"Hit","Burst",5,185),
                                 (18,6,"Chain","Burst",5,185)]:
            key = f"frame={f} round=1 id={i} event={kind} t={f} real={f}"
            if i<=3:
                raw += f"\nLogTemp: Display: M1ArcEvent {key} fit=66 low=66 high=79 alpha=0 sector=1 end=6"
            raw += f"\nLogTemp: Display: M1Event {key} action={move} hits={h} damage={d} qi=50 d=66"
        with redirect_stdout(StringIO()):
            self.assertEqual(ix.player(raw,BUILD,params=DATA,history=True),"b"*32)
            self.assertEqual(ix.player(raw.replace(LOAD,LOAD+" md5="+MD5),BUILD,params=DATA,history=True),"b"*32)
            realtime = raw.replace("-game","-game -M1Trace -M1Replay -M1Realtime -M1Profile").replace("replay=0","replay=1")
            self.assertEqual(ix.live.court_source(realtime,ix.qa.read_log(realtime),True,DATA)["shoulder"],85)
            for old,bad in [(SHA,SHA[:-1]), (MD5,MD5+"a"),(FLAGS,FLAGS.lower()+" "+FLAGS),
                            (FLAGS,""),(SHA,"a"*64),(MD5,"0"*32),("sha256="+SHA,"sha256="+"f"*64),
                            ("bytesMatch=1","bytesMatch=0"),(LOAD,LOAD+" md5="+"f"*32),
                            ("pitch_deg=-14","pitch_deg=-13"),
                            ("post_stop_m=0.6600","post_stop_m=0.6550"),("inputFov=68","inputFov=69"),
                            ("official=1","official=0"),("-game","-game -M1Reach=110"),
                            ("-game","-game -M1Stop=66"),("-game","-game -M1Shoulder=85"),
                            ("build="+BUILD,"build=unversioned"),("dirty=0","dirty=1"),("damage=185","damage=184")]:
                self.assertIn(old,raw)
                with self.subTest(bad=bad),self.assertRaises(ValueError):
                    ix.player(raw.replace(old,bad,1),BUILD,params=DATA,history=True)
            with self.assertRaises(ValueError):
                ix.player(raw,BUILD,params=DATA.replace(b"\r\n",b"\n"),history=True)

    def test_integrated_automation(self):
        raw = re.sub(r"(LogInit: Command Line: .*?)-M1Reach=110 .*?-M1Close=0",
                     r"\1"+FLAGS+" -M1Volume=0 -M1Trace",self.auto)
        raw = raw.replace("shoulder=45","shoulder=85")
        raw = re.sub(r"(M1Ready streamWait=\d+ replay=0).*",r"\1 shading=NullRHI inputFov=68 reach=110 "
                     "stop=66 shoulder=85 free=430 lock=485 height=140 close=25 orbit=180",raw)
        raw += "\n"+(LOAD+"\n")*4+(POLICY+"\n")*3
        for name in ("CloseOrbit","Contact","HillCourtConfig"):
            pair = f"Name={{{name}}} Path={{Doupo.M1.{name}}}\n"
            raw += "Test Started. "+pair+"Test Completed. Result={Success} "+pair
        with redirect_stdout(StringIO()):
            self.assertEqual(len(ix.entry(raw,BUILD,False,params=DATA)),4)
            for key,bad in [("shoulder=85","shoulder=45"),("orbit=180","orbit=210"),
                            ("Name={Contact}","Name={Editor}"),(LOAD,""),("bytesMatch=1","bytesMatch=0"),
                            ("-M1Trace","-M1Fixture"),("official=1","official=0")]:
                self.assertIn(key,raw)
                with self.subTest(key=key),self.assertRaises(ValueError):
                    ix.entry(raw.replace(key,bad,1),BUILD,False,params=DATA)

    def test_replay(self):
        for frame,key,bad in [(276,"input","(0,0,0,0,0,0,0,0)"),(279,"face","(0,1)"),
                              (480,"t","1"),(690,"round","3"),(840,"real","2")]:
            t = deepcopy(self.replay)
            t["Sample"][frame][key] = bad
            with self.subTest(frame=frame), self.assertRaises(ValueError):
                ix.replay(t,60)
        t = deepcopy(self.replay)
        t["Sample"].pop()
        with self.assertRaises(ValueError):
            ix.replay(t,60)

    def test_contact_matrix(self):
        self.assertFalse(ix.qa.contact_matrix("C3 disabled."))
        lines = []
        for hz in (30,60,120):
            for lock in (0,1):
                for d,sector,end,hit in [(127,1,61,1),(140,1,61,1),(168,1,0,0),(169,0,0,0)]:
                    lines.append(f"LogTemp: Display: M1C3 hz={hz} punch=1 start={d} angle=0 lock={lock} "
                                 f"jump=-1.000 turn=0.0 fit={d-32} d={d-32} z=0.0000 "
                                 f"t={.22 if hit else .220010} real=0.220010 sector={sector} end={end} "
                                 f"swept={end} hit={hit} damage={25*hit}")
        raw = "\n".join(lines)
        self.assertTrue(ix.qa.contact_matrix(raw))
        for old,bad in [(lines[-1],""),(lines[0],lines[0]+"\n"+lines[0]),("lock=0","lock=1"),
                        ("end=61","end=32"),("hit=0 damage=0","hit=1 damage=25"),
                        ("sector=1 end=0","sector=0 end=0"),("sector=0 end=0","sector=1 end=0")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                ix.qa.contact_matrix(raw.replace(old,bad,1))

    def test_motion_contact(self):
        # 旧 Motion 原件保留。仅在内存模拟实触四槽，不作为候选录像或整局证据。
        for hz in (30,60):
            t = ix.qa.read_log((ROOT/f"Motion-{hz}.log").read_text(encoding="utf-8-sig"))
            ix.qa.verify_run(t,BUILD,hz)
            ix.motion(t,hz)
            t["Arc"] = [{"clips":"27"}]
            with self.assertRaises(ValueError):
                ix.motion(t,hz)
            t["Event"] = [e for e in t["Event"] if e["event"]!="OverPost"]
            for r in (5,6):
                e = ix.one([x for x in t["Event"] if x["round"]==r and x["event"] in ("Hit","Miss")],"空拳")
                e["event"]="Miss"
                for x in t["Event"]:
                    if x["round"]==r:
                        x.update(hits=0,damage=0)
                arc = {k:str(e[k]) for k in ("round","id","frame","event","t","real")}
                t["ArcEvent"].append(dict(arc,air="1",fit="108",sector="1",end="0"))
            t["Motion"][5].update(hits="0",expectedHits="0")
            cases = t["ContactCase"]
            for i in range(16,20):
                r = int(t["Case"][i]["round"])
                e = ix.one([x for x in t["Event"] if x["round"]==r and x["event"] in ("Hit","Miss")],"结果")
                if i==18:
                    e.update(event="Miss",hits=0,damage=0)
                    t["Event"] = [x for x in t["Event"] if x["round"]!=r or x["event"]!="Break"]
                    t["Motion"][i].update(hits="0",expectedHits="0")
                arc = {k:str(e[k]) for k in ("round","id","frame","event","t","real")}
                arc.update(air="0",fit=str(e["d"]),sector="0" if i==19 else "1",
                           end="61" if i<=17 else "0",swept="0")
                t["ArcEvent"].append(arc)
                cases.append(dict(slot=str(i),geometry="1",sector=arc["sector"],end=arc["end"],
                                  expected=str(e["hits"]),actual=str(e["hits"])))
            ix.motion(t,hz)
            with self.assertRaises(ValueError):
                ix.motion(dict(t,ContactCase=cases[:-1]),hz)
            cases[2]["expected"]="1"
            with self.assertRaises(ValueError):
                ix.motion(t,hz)
            cases[2]["expected"]="0"
            for arc in t["ArcEvent"][:2]:
                arc["air"]="0"
                with self.assertRaises(ValueError):
                    ix.motion(t,hz)
                arc["air"]="1"
            for i,key,bad in [(0,"end","32"),(1,"end","0"),(2,"end","61"),(2,"sector","0"),
                              (3,"sector","1"),(2,"fit","108"),(2,"air","1"),(2,"frame","0")]:
                arc = t["ArcEvent"][i+2]
                old,arc[key] = arc[key],bad
                with self.subTest(hz=hz,key=key,i=i),self.assertRaises(ValueError):
                    ix.motion(t,hz)
                arc[key] = old
            t["Motion"][18]["expectedHits"]="1"
            with self.assertRaises(ValueError):
                ix.motion(t,hz)
            t["Motion"][18]["expectedHits"]="0"
            t["Event"] = [dict(x,event="Hit",hits=1,damage=25) if x["round"]==20 and x["event"]=="Miss"
                          else x for x in t["Event"]]
            t["ArcEvent"][4].update(event="Hit",end="61")
            cases[2].update(expected="1",actual="1",end="61")
            t["Motion"][18].update(hits="1",expectedHits="1")
            with self.assertRaises(ValueError):
                ix.motion(t,hz)

    def test_boundary_trial(self):
        if BOUNDARY is None:
            self.skipTest("未提供 Boundary02 试装原件")
        raw = (BOUNDARY/"Suite.log").read_text(encoding="utf-8-sig")
        with redirect_stdout(StringIO()):
            ix.qa.contact_suite(raw)
        for old,new in [("M1C3 hz=120","Missing hz=120"),("M1C3Combo hz=60","Missing hz=60"),
                        ("M1C3Compressed count=45","M1C3Compressed count=44"),
                        ("M1C3Air count=18","Missing count=18"),
                        ("M1C3Rock hz=30","Missing hz=30"),("end=49 swept=49","end=32 swept=49")]:
            self.assertIn(old,raw)
            with self.subTest(old=old),self.assertRaises(ValueError):
                ix.qa.contact_suite(raw.replace(old,new,1))
        for hz in (30,60):
            log = (BOUNDARY/f"Base{hz}.log").read_text(encoding="utf-8-sig")
            t = ix.qa.read_log(log)
            run = ix.one(t["Run"],"试装")
            with self.assertRaises(ValueError):
                ix.qa.verify_identity(t,run["build"])
            ix.qa.validate_events(t)
            ix.qa.verify_trace(t,run,hz)
            ix.live.contacts(log,t)
            ix.motion(t,hz)
            for f,yaw in [(72*hz+round(.6*hz)-1,"90"),(74*hz-1,"-90")]:
                sample = t["Sample"][f]
                old,sample["yaw"] = sample["yaw"],yaw
                with self.assertRaises(ValueError):
                    ix.motion(t,hz)
                sample["yaw"] = old

    def test_motion(self):
        for f,key,bad in [(373,"lock","1"),(433,"lock","0"),(1880,"stage","1"),
                          (1942,"action","Pull"),(1993,"air","0"),(2219,"yaw","90"),
                          (2227,"face","(0,1)"),(2233,"keys",(0,)*8),(2302,"keys",(0,)*8)]:
            t = deepcopy(self.motion)
            t["Sample"][f][key] = bad
            with self.subTest(frame=f), self.assertRaises(ValueError):
                ix.motion(t,30)

    def test_timing_without_changing_summary(self):
        for r,kind,key,bad in [(34,"Hit","t",.35),(41,"Miss","d",220),(42,"Interrupted","frame",2127),
                               (44,"DodgeEnd","t",.5),(45,"DodgeDenied","t",.80)]:
            t = deepcopy(self.motion)
            next(e for e in t["Event"] if e["round"]==r and e["event"]==kind)[key] = bad
            with self.subTest(r=r), self.assertRaises(ValueError):
                ix.motion(t,30)


if __name__ == "__main__":
    ROOT = Path(sys.argv[1])
    BOUNDARY = Path(sys.argv[2]) if len(sys.argv)>2 else None
    RELEASE = Path(sys.argv[3]) if len(sys.argv)>3 else None
    unittest.main(argv=sys.argv[:1], verbosity=2)
