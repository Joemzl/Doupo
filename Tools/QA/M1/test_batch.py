"""Read-only mutation checks. Run with Python -X utf8 -B.
test_batch.py <b2cbbe3 batch dir> <2994944 dir>
"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest

import audit
import batch
import contact


FIRST = "b2cbbe39dd12f9598917bf694e057e5a99384da7"
RETRY = "2994944d6db9f7ebeea7b88cb3ccd80eeb2677cc"


def evidence(root, name, build, hz):
    raw = (root/(name+".log")).read_text(encoding="utf-8-sig")
    tags = audit.read_log(raw)
    audit.verify_run(tags,build,hz)
    audit.verify_identity(tags,build)
    return raw,tags


class Batch(unittest.TestCase):
    def test_media_and_seam(self):
        raw = (first/"Automation.log").read_text(encoding="utf-8-sig")
        with redirect_stdout(StringIO()):
            batch.rules(raw,FIRST,False)
            for key,value in [("Name={Media}","Name={Editor}"),("gap=2.61709","gap=3.61709"),
                              ("p=(43.0912,-300.4947)","p=(42.002,-302.458)"),
                              ("burst=29/30","burst=30/30"),("samples=36000","samples=3600")]:
                with self.subTest(key=key), self.assertRaises(ValueError):
                    batch.rules(raw.replace(key,value,1),FIRST,False)
            with self.assertRaises(ValueError):
                batch.rules(raw,FIRST,True)
            with self.assertRaises(ValueError):
                batch.rules(raw,RETRY,False)

    def test_ledger(self):
        _,tags = evidence(first,"Movie-30",FIRST,30)
        batch.ledger(tags)
        for i,k in [(2,"qi"),(4,"regen"),(11,"qi"),(15,"real")]:
            e = tags["Event"][i]
            prev = e[k]
            e[k] = float(prev)+1
            with self.subTest(i=i,k=k), self.assertRaises(ValueError):
                batch.ledger(tags)
            e[k] = prev

    def test_feedback(self):
        raw,tags = evidence(first,"Court-45",FIRST,30)
        batch.feedback(raw,tags,"Court-45")
        for old,new in [("frame=1458 mask=66 line=1","frame=1458 mask=0 line=0"),
                        ("frame=1518 mask=0","frame=1518 mask=8"),
                        ("M1Audio cue=Tap ","M1Audio cue=Hook "),
                        ("M1FX frame=326 round=6 id=1","M1FX frame=326 round=6 id=2"),
                        ("M1FXState frame=137 ","M1FXState frame=136 "),
                        ("M1FX ready=1 name=NS_Punch","M1FX ready=1 name=NS_Pull")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                batch.feedback(raw.replace(old,new,1),tags,"Court-45")

    def test_camera(self):
        _,tags = evidence(first,"Court-45",FIRST,30)
        self.assertEqual(batch.camera(tags,1349,45),36.79)
        with self.assertRaises(ValueError):
            batch.camera(tags,1349,90)
        tags["Sample"][1349]["lock"]="1"
        with self.assertRaises(ValueError):
            batch.camera(tags,1349,45)

    def test_recast(self):
        raw = (retry/"Automation.log").read_text(encoding="utf-8-sig")
        batch.retry_summary(raw)
        for old,new in [("phase=5 fresh=1","phase=4 fresh=1"),("phase=0 fresh=1","phase=0 fresh=0"),
                        ("travel=0.000 push=0","travel=0.000 push=1"),
                        ("travel=240.000","travel=450.000")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                batch.retry_summary(raw.replace(old,new,1))

    def test_repeat(self):
        _,tags = evidence(retry,"Court-85-25-30",RETRY,30)
        batch.repeat(tags,30)
        e = next(e for e in tags["Event"] if e["round"]==31 and e["event"]=="DodgePush" and e["id"]==2)
        e["id"]=1
        with self.assertRaises(ValueError):
            batch.repeat(tags,30)

    def test_contact(self):
        from math import radians,cos,sin
        for d,expected in [(95,[True,True,True]),(108,[True,False,True]),
                           (136,[True,False,False]),(137,[False,False,False])]:
            self.assertEqual([contact.logic(d,0,radians(55),reach) for reach in (110,70,82)],expected)
        for a in (-45,-20,-15,-10,10,15,20,45):
            x,y = 140*cos(radians(a))-32,140*sin(radians(a))
            self.assertEqual([contact.logic(x,y,radians(55),reach) for reach in (110,70,82)],
                             [True,False,False])

    def test_stop_does_not_push(self):
        for d in (66,82,95,108,127,140,168):
            self.assertEqual(contact.advance(d,0,32,108),min(32,max(0,d-108)))
        self.assertEqual(contact.advance(66,0,42,66),0)
        self.assertEqual(contact.advance(82,0,42,66),16)


if __name__=="__main__":
    first,retry = map(Path,sys.argv[1:])
    unittest.main(argv=sys.argv[:1],verbosity=2)
