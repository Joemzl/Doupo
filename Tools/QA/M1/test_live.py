"""python -X utf8 -B Tools/QA/M1/test_live.py <cfe666b 套件目录> [e2b875ce 冒烟目录 [Costs04 目录]]
真实文件只读。反例仅在内存和本岗临时目录中构造，不能替代客户端复测。
"""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import csv
import hashlib
from tempfile import TemporaryDirectory
import json
import re
from pathlib import Path
import sys
import unittest

import live


BUILD = "cfe666b9adbfcb9602ec7c071a103c60bbfd34d2"


class Realtime(unittest.TestCase):
    def add_reset_state(self,tags):
        for s in tags["Sample"]:
            free = s["round"] not in ("1","2") or (s["round"]=="2" and float(s["real"])>.3)
            s.update(run=self.token,mode="Free" if free else "Tutorial",lesson="0" if free else "1",
                     qi="50",pullCD="0",burstCD="0",dodgeCD="0",hits="0",damage="0",chain="0",buffer="Idle")

    @classmethod
    def setUpClass(cls):
        cls.log = live.one(list(ROOT.glob("Realtime-60-*.log")), "60 档")
        cls.token = cls.log.stem.split("-")[-1]
        text = cls.log.read_text(encoding="utf-8-sig")
        cls.tags = live.qa.read_log(text)
        cls.sim = live.rows(text, "Realtime")
        cls.views = live.rows(text, "Video")
        cls.table = list(live.mapping(cls.sim, cls.views))

    def test_pair(self):
        with redirect_stdout(StringIO()):
            self.assertEqual(live.audit(ROOT, BUILD,history=True), [])

    def test_engine_exit(self):
        # 旧日志保留 BOM 和原换行。缺失的退出与回执只合成于临时目录，单测闭场，不签旧场。
        scratch=Path(__file__).resolve().parents[3]/"Saved/QA02"
        scratch.mkdir(parents=True,exist_ok=True)
        for hz in (30,60):
            log=live.one(list(ROOT.glob(f"Realtime-{hz}-*.log")),"旧实时日志")
            raw=log.read_bytes().decode("utf8")
            run=live.one(live.qa.read_log(raw)["Run"],"原场次")
            token=run["run"]
            ident="a"*32
            origin=dict(run=token,role="Realtime",receipt=ident,utc="2026-12-27T14:12:00.000Z")
            good=dict(invocation=token,mode="Realtime",fps=hz,build=BUILD,receipt=ident,code=0,
                      logClosed=True,fatal=False,normal=True,startUtc="2026-12-27T14:11:55.1234567Z",
                      endUtc="2026-12-27T14:12:30.5000000Z")
            with TemporaryDirectory(dir=scratch) as tmp:
                folder=Path(tmp)
                path=folder/f"Exit-{token}.json"
                def verify(text=raw,*,external=None,signed=None,missing=False,legacy=False):
                    digest=hashlib.sha256(text.encode()).hexdigest().upper()
                    cert=dict(run=token,role="Realtime",receipt=ident,build=BUILD,logSHA256=digest)
                    if not legacy:
                        cert["engineExit"]=dict(good,logSHA256=digest)
                        cert["engineExit"].update(signed or {})
                    if not missing:
                        item=dict(good,logSHA256=digest)
                        item.update(external or {})
                        path.write_text(json.dumps(item),encoding="utf-8-sig")
                    with redirect_stdout(StringIO()):
                        live.engine_exit(text,folder,run,origin,cert)
                with self.assertRaises(FileNotFoundError):
                    verify(missing=True)
                verify(signed={"endUtc":"2026-12-27T14:12:30.5Z"})
                with self.assertRaises(ValueError):
                    verify(legacy=True)
                for key,bad in (("code",-1073741819),("code",False),("code","0"),("code",0.0),
                                ("code",None),("logClosed",False),("normal",False),("normal",1),
                                ("fatal",True),("fatal",0),("fps",90-hz),("fps",str(hz)),
                                ("mode","Motion"),("invocation","c"*32),("receipt","d"*32),
                                ("logSHA256","0"*64),("build","e"*40),
                                ("startUtc","2026-12-27T14:12:01Z"),("endUtc","2026-12-27T14:11:59Z")):
                    for where in ("external","signed","both"):
                        with self.subTest(hz=hz,key=key,bad=bad,where=where),self.assertRaises(ValueError):
                            verify(external={key:bad} if where!="signed" else {},
                                   signed={key:bad} if where!="external" else {})
                with self.assertRaises(ValueError):
                    verify(signed={"startUtc":"2026-12-27T14:11:55.1234568Z"})
                # 即使两份记录和日志摘要都一致，也要独立查原日志的关停顺序及异常。
                for damaged in (raw.replace("LogExit: Exiting.",""),
                                raw.replace("Log file closed,",""),
                                raw.replace("Log file closed,","LogExit: Exiting.\nLog file closed,"),
                                raw.replace("M1Result PASS ","M1Result FAIL "),
                                raw+"second run\n",*("LogWindows: "+msg+"\n"+raw for msg in
                                ("Unhandled Exception","Fatal error:","Error: crash","Assertion failed: test"))):
                    with self.assertRaises(ValueError):
                        verify(damaged)
                verify()
                path.write_text('{"code":0,"code":0}',encoding="utf8")
                with self.assertRaisesRegex(ValueError,"重复字段"):
                    verify(missing=True)

    def test_smoke(self):
        if not SMOKE:
            self.skipTest("未传开发样例")
        with redirect_stdout(StringIO()):
            errors = live.audit(SMOKE, "d10083557b03e5ef44d922a87a56cb99ba0ae927",history=True)
        self.assertEqual(len(errors), 2, errors)
        self.assertTrue(any("dirty" in e for e in errors))
        self.assertTrue(any("缺 30" in e for e in errors))

    def test_missing_duplicate_alias(self):
        files = list(ROOT.iterdir())
        for paths, issue in [
            ([p for p in files if "30-" not in p.name], "缺 30"),
            ([p for p in files if p != self.log], "log"),
            (files+[Path(f"Realtime-30-{self.token}.log")], "重复场次号"),
            (files+[Path("Realtime-60-"+"f"*32+".csv")], "混批")
        ]:
            errors = []
            list(live.discover(paths, errors))
            self.assertIn(issue, str(errors))

    def test_identity(self):
        for key, value in [("run", "1"*32), ("fps", "30"), ("dirty", "1"),
                           ("branch", "other"), ("build", "0"*40)]:
            tags = deepcopy(self.tags)
            tags["Run"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                live.identity(tags, 60, self.token, BUILD)

    def test_capture(self):
        for flag in ("-usefixedtimestep", "-m1movie", "-nullrhi", "-m1tour"):
            tags = deepcopy(self.tags)
            tags["engine"][0] += " "+flag
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                live.realtime(tags, 60)

    def test_realtime_walk(self):
        tags = deepcopy(self.tags)
        tags["HillCourt"] = [live.NEAR.copy()]
        tags["Walk"] = [dict(run=self.token,realtime="1",begin="1.400",end="2.150")]
        self.assertEqual(live.walk_end(tags),2.15)
        self.add_reset_state(tags)
        with self.assertRaises(ValueError):
            live.walk_end(dict(tags,HillCourt=[]))
        times = (1.39,1.40,2.10,2.149,2.15,2.25,2.65)
        for end,expected in [(2.15,[0,1,1,1,0,0,0]),(2.10,[0,1,0,0,0,0,0])]:
            keys = list(live.inputs(times,end=end))
            self.assertEqual([v[0] for v in keys],expected)
            self.assertTrue(keys[5][5])
            self.assertEqual(keys[6][4],3)
        for bad in ([],tags["Walk"]*2,*([dict(tags["Walk"][0],**change)] for change in
                    (dict(run="a"*32),dict(realtime="0"),dict(begin="1.401"),dict(end="2.100"),
                     dict(_line=tags["Sample"][0]["_line"]+1)))):
            with self.assertRaises(ValueError):
                live.walk_end(dict(tags,Walk=bad))
        live.qa.verify_trace(tags,tags["Run"][0],60)
        with self.assertRaisesRegex(ValueError,"输入或时刻错"):
            live.verify_inputs(tags,self.sim)
        for s,v in zip(tags["Sample"],self.sim,strict=True):
            if 2.10<=float(v["at"])+.00001<2.15:
                s["keys"] = (1,*s["keys"][1:])
        live.verify_inputs(tags,self.sim)
        tags["engine"] = [tags["engine"][0].replace("-m1realtime","-usefixedtimestep")]
        tags["Run"][0]["fixed"]="1"
        with self.assertRaises(ValueError):
            live.walk_end(tags)
        tags["Walk"][0].update(realtime="0",end="2.100")
        self.assertEqual(live.walk_end(tags),2.10)

    def test_pressed_and_held(self):
        for f, key, bad in [(35, "input", "(0,1,0,0,0,0,0,0)"), (49, "yaw", "-90"),
                            (457, "input", "(0,0,0,0,0,0,0,1)"), (481, "input", "(0,0,0,0,0,0,1,0)"),
                            (440, "lock", "0"), (510, "t", ".01"), (705, "real", ".1")]:
            tags = deepcopy(self.tags)
            tags["Sample"][f][key] = bad
            with self.subTest(frame=f), self.assertRaises(ValueError):
                live.gameplay(tags, self.sim, 60)

    def test_damage_and_reset(self):
        for kind, field, value in [("Chain", "damage", 185), ("Reset", "frame", 508),
                                   ("Hit", "hits", 8), ("Start", "real", .33)]:
            tags = deepcopy(self.tags)
            next(e for e in tags["Event"] if e["round"] == 3 and e["event"] == kind)[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                live.gameplay(tags, self.sim, 60)

    def test_f5_same_sample(self):
        tags = deepcopy(self.tags)
        live.qa.verify_trace(tags,tags["Run"][0],60)
        frames = [e["frame"] for e in tags["Event"] if e["source"]=="F5"]
        self.assertEqual(len(frames),4)
        for f in frames:
            s = tags["Sample"][f]
            before = tags["Sample"][f-1]
            original = s.copy()
            for change in [dict(p="(0,266,0)",target="(0,96)"),dict(lock="1"),dict(air="1"),
                           dict(stage="1"),dict(id="2"),dict(target="(1,-200)"),dict(face="(0,1)"),
                           dict(axis="(1,0)"),dict(vz="-1"),dict(capsuleZ="91"),dict(action="Pull")]:
                s.update(change)
                with self.subTest(f=f,change=change), self.assertRaisesRegex(ValueError,"F5"):
                    live.verify_inputs(tags,self.sim)
                s.update(original)
            s.update(p=before["p"],target=before["target"])
            if s["p"]!=original["p"] or s["target"]!=original["target"]:
                with self.assertRaisesRegex(ValueError,"F5"):
                    live.qa.verify_trace(tags,tags["Run"][0],60)
            s.update(original)

    def test_reset_resources(self):
        tags=deepcopy(self.tags)
        self.add_reset_state(tags)
        run=tags["Run"][0]
        live.qa.verify_trace(tags,run,60)
        live.verify_inputs(tags,self.sim)
        fs=[e["frame"] for e in tags["Event"] if e["source"]=="F5"]
        for f in fs:
            s=tags["Sample"][f]
            for k in ("qi","pullCD","burstCD","dodgeCD","hits","damage","chain","buffer","mode","lesson","run"):
                old=s[k]
                for v in (None,"99"):
                    if v is None:
                        del s[k]
                    else:
                        s[k]=v
                    with self.subTest(f=f,k=k,v=v),self.assertRaisesRegex(ValueError,"F5"):
                        live.qa.verify_trace(tags,run,60)
                    s[k]=old

    def test_capture_chain(self):
        root=Path(__file__).resolve().parents[3]/"Saved/QA02"
        root.mkdir(exist_ok=True,parents=True)
        sha=lambda b:hashlib.sha256(b).hexdigest()
        token=self.token
        with TemporaryDirectory(dir=root) as d:
            base=Path(d)/("Realtime-60-"+token)
            rawfile=base.with_name(token+".raw")
            pixels=bytes(range(32))
            rawfile.write_bytes(pixels)
            log=(f"LogTemp: Display: M1Origin run={token} receipt=test role=Realtime\n"
                 f"LogTemp: Display: M1Raw run={token} frames=2 bytes=32 sha256={sha(pixels)}\r\n")
            table=self.table[:2]
            data=[live.COLUMNS+"run time_base raw offset bytes sha256".split()]
            for i,s in enumerate(table):
                data.append(s+[token,"1/90000",rawfile.name,str(16*i),"16",sha(pixels[16*i:16*i+16])])
            def write():
                with base.with_suffix(".csv").open("w",newline="") as out:
                    csv.writer(out).writerows(data)
            write()
            base.with_suffix(".mp4").write_bytes(b"test media, digest only")
            base.with_suffix(".json").write_bytes(b"{}")
            linked=dict(build=BUILD,receipt="test",run=token,hz=60,width=2,height=2,frames=2,first=0,last=1,
                        rawSHA256=sha(pixels),logSHA256=sha(log.encode()),reportSHA256=sha(b"{}").upper(),
                        csvSHA256=live.qa.hash_file(base.with_suffix(".csv")),mp4SHA256=live.qa.hash_file(base.with_suffix(".mp4")))
            cert=dict(build=BUILD,receipt="test",run=token,role="Realtime",bindings=linked)
            def verify():
                return live.capture_bindings(base,log,table,dict(width=2,height=2),60,token,BUILD,cert)
            self.assertEqual(verify()["frames"],2)
            for k in linked:
                old=linked[k]
                linked[k]="0"*64
                with self.subTest(k=k),self.assertRaises(ValueError):
                    verify()
                linked[k]=old
            for col in range(len(data[0])):
                old=data[1][col]
                data[1][col]="bad"
                write()
                with self.subTest(col=col),self.assertRaisesRegex(ValueError,"f0"):
                    verify()
                data[1][col]=old
            write()
            for payload in (pixels[:-1],pixels[16:]+pixels[:16],pixels+pixels):
                rawfile.write_bytes(payload)
                with self.assertRaises(ValueError):
                    verify()
            rawfile.write_bytes(pixels)
            base.with_suffix(".mp4").write_bytes(b"other video")
            with self.assertRaises(ValueError):
                verify()

    def test_real_clocks(self):
        for key, value in [("stamp", "140"), ("wall", ".01"), ("at", "0"), ("frame", "4")]:
            sim = deepcopy(self.sim)
            sim[5][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                live.validate_clocks(self.tags, sim, self.views, 60)
        views = deepcopy(self.views)
        views[-1]["present"] = str(float(views[-1]["present"])+.2)
        for bad in [views, self.views[:-1], [self.views[0]]+self.views[:-1]]:
            with self.assertRaises(ValueError):
                live.validate_clocks(self.tags, self.sim, bad, 60)

    def test_mapping(self):
        for col in range(len(live.COLUMNS)):
            table = deepcopy(self.table)
            table[45][col] = "-1"
            with self.assertRaises(ValueError):
                live.check_table(iter([live.COLUMNS]+table), self.table)

    def test_receipt(self):
        ref = json.loads(self.log.with_suffix(".json").read_bytes())
        for key, value in [("gameSeconds", 4.), ("events", []), ("playbackSpeed", 1.)]:
            data = deepcopy(ref)
            data["rounds"]["3"][key] = value
            with self.assertRaises(ValueError):
                live.compare(data, ref)

    def test_pts_and_audio(self):
        surf = dict(width="1280", height="720")
        stream = dict(codec_type="video", codec_name="h264", time_base="1/90000", width=1280,
                      height=720, start_pts=0, nb_frames=len(self.table))
        probe = dict(streams=[stream], frames=[dict(media_type="video", pts=int(r[-1])) for r in self.table])
        live.check_pts(probe, surf, self.table)
        for pts in [probe["frames"][10]["pts"]+1, 0]:
            bad = deepcopy(probe)
            bad["frames"][10]["pts"] = pts
            with self.assertRaisesRegex(ValueError, "PTS"):
                live.check_pts(bad, surf, self.table)
        probe["streams"].append(dict(codec_type="audio"))
        with self.assertRaisesRegex(ValueError, "A/V"):
            live.check_pts(probe, surf, self.table)


    def test_resource_proof(self):
        if not COSTS:
            self.skipTest("未提供 Costs04 双档")
        build = "797bf4f734757434655796ef5ca3719aafd49e28"
        for hz in (30,60):
            raw = (COSTS/f"Cost{hz}.log").read_text(encoding="utf-8-sig")
            live.resource_proof(raw,build)
            sample = next(line for line in raw.splitlines() if f"M1Sample frame={17*hz} " in line)
            for old,new in ((sample,re.sub(r"\bburstCD=\S+","burstCD=7",sample)),
                            (sample,re.sub(r"\bqi=\S+","qi=50",sample)),
                            ("上次出招仍在冷却，现已就绪","已冷却"),
                            ("M1Released ","MissingReleased "),
                            ("expected=Repeat","expected=Start"),
                            ("M1Resource ","MissingResource ")):
                with self.subTest(hz=hz,mutation=new[:60]):
                    self.assertIn(old,raw)
                    self.assertNotEqual(old,new)
                    with self.assertRaises(ValueError):
                        live.resource_proof(raw.replace(old,new,1),build)


if __name__ == "__main__":
    ROOT = Path(sys.argv[1])
    SMOKE = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    COSTS = Path(sys.argv[3]) if len(sys.argv)>3 else None
    unittest.main(argv=sys.argv[:1], verbosity=2)
