"""python -X utf8 -B Tools/QA/M1/test_live.py <cfe666b 套件目录> [e2b875ce 冒烟目录]
只读真实文件。反例在内存中修改，不能替代客户端复测。
"""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import sys
import unittest

import live


BUILD = "cfe666b9adbfcb9602ec7c071a103c60bbfd34d2"


class Realtime(unittest.TestCase):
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


if __name__ == "__main__":
    ROOT = Path(sys.argv[1])
    SMOKE = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    unittest.main(argv=sys.argv[:1], verbosity=2)
