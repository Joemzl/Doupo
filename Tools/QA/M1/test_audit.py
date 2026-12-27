"""python -X utf8 -B Tools/QA/M1/test_audit.py Saved/M1 <客户端完整提交> Saved/CL12/FirstTests.log [新版三岩规则日志 [MotionMovie-30.log 新版完整提交]]
只读实际接口样本，在内存中改坏副本。时间边界与复位夹具不作项目通过依据。
"""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import re
import sys
import unittest

import audit as qa


def sample(route, fps=30):
    path = ROOT / f"{route}-{fps}.log"
    return qa.read_log(path.read_text(encoding="utf-8-sig"))


def check(t, fps=30):
    stats = qa.verify_run(t, BUILD, fps)
    if t["Case"]:
        qa.motion(t,fps)
    else:
        qa.continuous(t)
        qa.special("C5", "combo", [e for e in t["Event"] if e["round"]==1], t)
    return stats


class Evidence(unittest.TestCase):
    def test_real_traces(self):
        runs = set()
        for route in ("Replay","Motion"):
            for fps in (30,60):
                t = sample(route, fps)
                self.assertIn("缺实机帧率", check(t,fps))
                runs.add(t["Run"][0]["run"])
        self.assertEqual(len(runs),4)

    def test_identity(self):
        t = sample("Replay")
        check(t)
        # Only the in-memory copy gets matching IDs. Never rewrite a real log.
        r = t["Run"][0]
        r["run"] = re.search(r"-m1runid=(\S+)",t["engine"][0])[1]
        qa.verify_identity(t,BUILD)
        with self.assertRaises(ValueError):
            qa.verify_identity(t,"1"*40)
        r["run"] = "0"*32
        with self.assertRaises(ValueError):
            qa.verify_identity(t,BUILD)

    def test_bad_rules(self):
        raw = RULES.read_text(encoding="utf-8-sig")
        with redirect_stdout(StringIO()):
            qa.check_rules(raw)
        with self.assertRaises(ValueError):
            qa.check_rules(raw,build="1"*40)
        with self.assertRaises(ValueError):
            qa.check_rules(raw.replace("RequestExitWithStatus","truncated"))
        for old,new in (("Path={Doupo.M1.Flight}", "Path={Doupo.M1.Editor}"),
                        ("reset=50 through=1", "reset=50 through=0"),
                        ("d=169 surface=111.000", "d=168 surface=110.000"),
                        ("landed=0.550000", "landed=0.660000"),
                        ("recovered=1", "recovered=0")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                qa.check_rules(raw.replace(old,new))

    def test_court_is_not_legacy(self):
        raw = RULES.read_text(encoding="utf-8-sig")
        with self.assertRaises(ValueError):
            qa.check_rules(raw, court=True)

    def test_court_details(self):
        if COURT is None:
            self.skipTest("未提供新三岩明细")
        raw = COURT.read_text(encoding="utf-8-sig")
        # Test each subset even when an unrelated UE test failed.
        with redirect_stdout(StringIO()):
            qa.check_court(raw)
            qa.check_current(raw)
        for check_fn, old, new in [
                (qa.check_court,"x=75 y=-382.","x=75 y=-422."),
                (qa.check_court,"x=115 y=-200.","x=115 y=-382."),
                (qa.check_court,"M1Lap hz=30 sign=-1","M1Lap hz=30 sign=1"),
                (qa.check_court,"M1Lap hz=120","M1Missing hz=120"),
                (qa.check_current,"kind=Land id=1","kind=Land id=2"),
                (qa.check_current,"kind=Hit id=1 t=0.570000","kind=Hit id=1 t=0.540000"),
                (qa.check_current,"faceY=-1.0000","faceY=1.0000"),
                (qa.check_current,"plants=1","plants=0"),
                (qa.check_current,"travel=450.0000","travel=449.0000")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                check_fn(raw.replace(old,new,1))

    def test_new_pull_recording(self):
        if MOVIE is None:
            self.skipTest("未提供新三岩原始日志")
        t = qa.read_log(MOVIE.read_text(encoding="utf-8-sig"))
        self.assertIn("缺实机帧率", qa.verify_run(t,NEW_BUILD,30))
        qa.verify_identity(t,NEW_BUILD)
        self.assertEqual(len(qa.motion(t,30)),28)
        for r,kind,key,bad in [(26,"Mode","qi",50),(26,"Hit","damage",0),
                               (27,"Blocked","event","Arrive"),(27,"Miss","target","(75,-422)"),
                               (28,"Near","d",220),(30,"Reset","source","fixture")]:
            e = next(e for e in t["Event"] if e["event"]==kind and e["round"]==r)
            old = e[key]
            e[key] = bad
            with self.subTest(r=r,key=key), self.assertRaises(ValueError):
                qa.motion(t,30)
            e[key] = old

    def test_c2_tampering(self):
        original = sample("Replay")
        check(original)
        event = original["Event"]
        reset = next(e for e in event if e["round"] == 3)
        mode = next(e for e in event if e["event"]=="Mode")
        f = reset["frame"]
        for tag,i,key,value in [
                ("Run",0,"build","0"*40), ("Run",0,"fps","60"), ("Run",0,"dirty","1"),
                ("Event",-2,"damage",86), ("Event",-1,"round",4), ("Event",-2,"hits",1),
                ("Event",-2,"id",1), ("Event",1,"t",2.3), ("Event",-1,"event","Hit"),
                ("Detail",1,"serial","12"), ("Detail",event.index(reset),"source","fixture"),
                ("Sample",f,"input","(0,0,0,0,0,0,0,0)"),
                ("Sample",mode["frame"],"input","(0,0,0,0,0,0,0,0)"),
                ("Lesson",1,"step","4"), ("Timing",0,"rendered","1"),
                ("Timing",0,"intervals","1"), ("Result",0,"free","4")]:
            with self.subTest(tag=tag,i=i,key=key), self.assertRaises(ValueError):
                t = deepcopy(original)
                t[tag][i][key] = value
                check(t)
        for tag in ("Event","Detail","Sample","Lesson","Profile"):
            t = deepcopy(original)
            t[tag].pop()
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                check(t)

    def test_motion_tampering(self):
        t = sample("Motion")
        check(t)
        def idx(r, kind):
            return next(i for i,e in enumerate(t["Event"]) if e["round"]==r and e["event"]==kind)
        for tag,i,key,value in [
                ("Case",0,"case","C6-LockMove"), ("Case",1,"first","59"),
                ("Sample",375,"face","(0,1)"), ("Sample",435,"lock","0"),
                ("Sample",375,"lag","99"), ("Sample",917,"input","(0,0,1,0,0,0,0,0)"),
                ("Sample",735,"p","(0,350,1)"), ("Sample",20,"capsuleZ","90"),
                ("Motion",19,"hits","1"), ("Detail",idx(1,"Apex"),"z","89"),
                ("Event",idx(6,"Hit"),"id",2), ("Event",idx(6,"Land"),"t",.84),
                ("Event",idx(3,"Chain"),"damage",55), ("Event",idx(5,"Miss"),"event","Hit"),
                ("Event",idx(21,"Miss"),"event","Hit")]:
            with self.subTest(tag=tag,i=i,key=key), self.assertRaises(ValueError):
                copy = deepcopy(t)
                copy[tag][i][key] = value
                check(copy)

    def test_window(self):
        t = sample("Replay")
        ev = [e for e in t["Event"] if e["round"]==3][3:]
        self.assertEqual(ev[0]["event"], "Arrive")
        for gap in (.10,1.,1.01):
            seq = deepcopy(ev)
            for e in seq[2:]:
                e["t"] = seq[0]["t"]+gap+(.28 if e["event"]!="Start" else 0)
            name = "earliest" if gap==.10 else f"{gap:.2f}"
            qa.special("B5",name,seq[:-1] if gap>1 else seq,t)
            with self.assertRaises(ValueError):
                qa.special("B5",name,seq if gap>1 else seq[:-1],t)

    def test_frame_clock(self):
        t = sample("Replay")
        check(t)
        n = len(t["Sample"])
        t["Run"][0].update(nullrhi="0",fixed="0")
        t["Timing"][0].update(rendered="1",capture="0",wallFps="30")
        t["Profile"] = [dict(unit="Wall",n=n-1,avg=33.333,p95=34,max=40)]
        t["Result"][0].update(wallAvgMs=33.333,wallP95Ms=34)
        t["engine"] = [""]
        self.assertIn("实测 30 FPS", qa.measure(t,n))
        for flag in ("-usefixedtimestep","-m1movie"):
            t["engine"] = [flag]
            self.assertIn("缺实机帧率", qa.measure(t,n))
        t["Profile"][0]["n"] -= 1
        with self.assertRaises(ValueError):
            qa.measure(t,n)

    def test_reset(self):
        t = sample("Replay")
        check(t)
        reset, start, _, arrive, hit = [e for e in t["Event"] if e["round"]==3][:5]
        # Compact the intentional post-F5 wait for this isolated branch test.
        start["frame"] = reset["frame"]+1
        pre = t["Sample"][reset["frame"]-1]
        for name,action,kind in (("air","Idle","Jump"),("dodge","Dodge","Start"),
                                 ("travel","Pull","PullStart"),("stop","Pull","Hit"),
                                 ("windup","Burst","Start"),("former","Idle","Position")):
            reset["from"] = name
            pre.update(air=str(int(name=="air")), action=action, p="(0,-200,0)")
            before = dict(round=2,frame=reset["frame"]-1,action=action,event=kind,target="(0,130)")
            seq = [before,reset,start,arrive,hit]
            qa.special("A4",name,seq,t)
            with self.assertRaises(ValueError):
                qa.special("A4",name,seq[:-1],t)
            reset["from"] = "other"
            with self.assertRaises(ValueError):
                qa.special("A4",name,seq,t)


if __name__ == "__main__":
    if len(sys.argv) not in (4,5,7):
        sys.exit(__doc__)
    COURT = Path(sys.argv[4]) if len(sys.argv)>=5 else None
    MOVIE, NEW_BUILD = (Path(sys.argv[5]),sys.argv[6]) if len(sys.argv)==7 else (None,None)
    ROOT, BUILD, RULES = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    unittest.main(argv=sys.argv[:1], verbosity=2)
