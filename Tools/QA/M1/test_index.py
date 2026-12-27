"""python -X utf8 -B Tools/QA/M1/test_index.py <b6df0c4 原始批次目录>"""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import sys
import unittest

import index as ix

BUILD = "b6df0c4834a56c4f708ff862b7e753d60964f208"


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
            self.assertEqual(ix.review(ROOT, BUILD), [])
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

    def test_normal_source_only(self):
        raw = self.normal_log()
        self.assertEqual(ix.player(raw, BUILD), "b"*32)
        for key,bad in [("fixture=0","fixture=1"),("trial=0","trial=1"),("shading=ready","shading=wait"),
                        ("actual=/Game/Hero","actual=None"),("/Game/Hero","/Game/Trials/Hero"),
                        ("close=0","close=25"),("A_QY_Land","A_QY_Unknown")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ix.player(raw.replace(key,bad),BUILD)
        for flag in ("M1Fixture","M1FitA","M1NoShake","M1Replay","M1Clean","M1Side","M1CloseView",
                     "M1Legacy","M1NoFX","M1Unlocked","M1Reach=82","M1Dirty","NullRHI","UseFixedTimeStep"):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                ix.player(raw.replace("-game", "-game -"+flag), BUILD)
        with self.assertRaises(ValueError):
            ix.player(raw.replace("replay=0","replay=1"),BUILD)

    def test_court_source(self):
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
        raw += """
LogTemp: Display: M1HillCourt source=json lesson=140.00
LogTemp: Display: M1MotionC3 back=18 settle=13 jump=34 land=13 static=1
LogTemp: Display: M1Arc clips=27 body=QingYi query=Hand02 post=UE03 yield66=1
LogTemp: Display: M1ArcEvent frame=12 round=1 id=1 event=Hit fit=66 low=66 high=79 alpha=0 sector=1 end=1 swept=0 t=0.22 real=0.22
LogTemp: Display: M1Event round=1 id=1 event=Hit action=Punch1 t=0.22 real=0.22 hits=1 damage=25 qi=58.66 d=66 frame=12"""
        ix.live.court_source(raw,ix.qa.read_log(raw),False)
        with self.assertRaises(ValueError):
            ix.player(raw,BUILD,hill_court=True)  # 单拳不能冒充完整教学
        for old,bad in [(" -game"," -game -M1FitB"),(" -game"," -game -M1C3"),
                        (" -game"," -game -M1Arm=430"),("M1HillCourt ","M1Removed "),
                        ("body=QingYi","body=FitA_v01"),("trial=0","trial=1"),("orbit=180","orbit=210"),
                        ("free=430","free=480"),("lesson=140","lesson=108"),("yield66=1","yield66=0"),
                        ("back=18","back=16"),("jump=34","jump=32"),
                        ("A_QY_Arc3_066","A_QY_Arc3_079"),("body=QingYi","body=../Saved/Temp")]:
            bad_raw = raw.replace(old,bad)
            self.assertNotEqual(raw,bad_raw)
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                ix.live.court_source(bad_raw,ix.qa.read_log(bad_raw),False)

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
    unittest.main(argv=sys.argv[:1], verbosity=2)
