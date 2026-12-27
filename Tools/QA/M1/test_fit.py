"""test_fit.py <669a74d目录> <RecoverAfter.log> [Boot1目录]，旧 dirty 样本只测解析与反例。"""
from pathlib import Path
import sys
import unittest

import audit
import fit
import index
import live
import proof

BUILD = "669a74d97025f61b046dd282428b0ca24afae91c"


class Trial(unittest.TestCase):
    def test_contacts(self):
        if not BOOT:
            self.skipTest("未传 Boot1")
        for rate in ("30","60"):
            raw = (BOOT/("S"+rate+".log")).read_text(encoding="utf-8-sig")
            tags = audit.read_log(raw)
            live.contacts(raw,tags)
            self.assertEqual(len(live.rows(raw,"ArcEvent")),17)
            with self.assertRaises(ValueError):
                live.court_source(raw,tags,True)
            line = next(l for l in raw.splitlines() if "Display: M1ArcEvent " in l)
            for old,bad in [("end=57","end=16"),("sector=1","sector=0"),("low=66","low=79"),
                            ("alpha=0.769231","alpha=0.5"),("id=1","id=3"),("real=","real=1"),
                            ("M1ArcEvent ","M1Removed ")]:
                self.assertIn(old,line)
                with self.subTest(rate=rate,old=old),self.assertRaises(ValueError):
                    live.contacts(raw.replace(line,line.replace(old,bad),1),tags)

    def test_lesson(self):
        raw = (ROOT/"Editor.log").read_text(encoding="utf-8-sig").split("LogTemp: Display: M1Run ")[2]
        tags = audit.read_log(raw)
        self.assertEqual(index.lesson(tags),(4,[241,419,479,512,563]))
        for old,bad in [("round=4 id=1 event=Hit","round=3 id=1 event=Hit"),
                        ("event=Arrive","event=Blocked"),("step=5","step=4"),("damage=185","damage=100")]:
            with self.subTest(old=old),self.assertRaises(ValueError):
                index.lesson(audit.read_log(raw.split("M1Event round=5 ")[0].replace(old,bad)))

    def test_data(self):
        fit.review(ROOT,BUILD)

    def test_boundaries(self):
        proof.proofs(RAW)
        print("B3/B5 双钟 30/60/120 Hz 开发样例",
              {(r["build"],r["dirty"]) for r in audit.read_log(RAW)["Run"]})
        for case,old,bad in [
            ("B3.4","yaw=-65.0","yaw=-64.0"),("B3.7","event=Blocked","event=Arrive"),
            ("B5.Gap100","t=1.283125","t=1.293125"),("B5.Gap101","event=Interrupted","event=Chain"),
            ("B5.Early20","real=0.430625","real=0.430725"),("B5.Early01","event=Expired","event=Start"),
            ("B5.Replace","buffered=Punch1","buffered=Idle")]:
            row = next(line for line in RAW.splitlines() if "case="+case+" hz=30 " in line and old in line)
            with self.subTest(case=case),self.assertRaises(ValueError):
                proof.proofs(RAW.replace(row,row.replace(old,bad),1))
        with self.assertRaises(ValueError):
            proof.proofs(RAW.replace(" case=B5.Early20 hz=60 "," case=B5.Early20 hz=30 "))

    def test_sources(self):
        for name in ["Hits30","Side30","Hits60","Side60","Editor"]:
            raw = (ROOT/(name+".log")).read_text(encoding="utf-8-sig")
            with self.assertRaises(ValueError):
                index.player(raw,BUILD)
        raw = (ROOT/"Hits30.log").read_text(encoding="utf-8-sig")
        with self.assertRaises(ValueError):
            fit.source(raw.replace(" trial=1 "," trial=0 "),False)
        with self.assertRaises(ValueError):
            fit.shot(ROOT,"Hits30","1"*40)

    def test_pie(self):
        raw = (ROOT/"Editor.log").read_text(encoding="utf-8-sig").split("LogTemp: Display: M1Run ")[2]
        tags = audit.read_log(raw)
        views = fit.projections(raw,False,(789,550))
        views[159]["post"] = "(326.75,188.64)"
        with self.assertRaises(ValueError):
            fit.pie_reset(tags,views)
        tags["Sample"][159]["input"] = "(0,0,0,0,0,0,0,0)"
        with self.assertRaises(ValueError):
            fit.pie_reset(tags,fit.projections(raw,False,(789,550)))
        for old,bad in [("event=Land source","event=Jump source"),("event=Land action","event=Jump action"),
                        ("hits=5 damage=185","hits=5 damage=184"),("real=0.710625","real=0.700625"),
                        ("M1Lesson step=6","M1Lesson step=5"),("round=7 id=0 event=Reset","round=6 id=0 event=Reset")]:
            self.assertIn(old,raw)
            with self.subTest(old=old),self.assertRaises(ValueError):
                fit.pie_events(audit.read_log(raw.replace(old,bad,1)),1339)

    def test_projection(self):
        raw = (ROOT/"Hits30.log").read_text(encoding="utf-8-sig")
        for old,bad in [("frame=0 width=","frame=1 width="),("width=1280","width=789"),
                        ("horizontal=83.9331","horizontal=68.0000"),("delta=0.0000","delta=1.0000")]:
            self.assertIn(old,raw)
            with self.subTest(old=old),self.assertRaises(ValueError):
                fit.projections(raw.replace(old,bad),False,(1280,720))


if __name__=="__main__":
    ROOT = Path(sys.argv[1])
    RAW = Path(sys.argv[2]).read_text(encoding="utf-8-sig")
    BOOT = Path(sys.argv[3]) if len(sys.argv)>3 else None
    unittest.main(argv=sys.argv[:1],verbosity=2)
