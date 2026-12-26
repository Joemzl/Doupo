"""Local fixtures and math checks only. No UE build or game is launched."""
import math
import re
import unittest

import verify as qa
import practice
import projection
import replay
import suite


def completion(result="Success", path=qa.CORE):
    return ("LogAutomationController: Display: Test Completed. "
            f"Result={{{result}}} Name={{CombatRules}} Path={{{path}}}\n")


class Automation(unittest.TestCase):
    def test_success_is_not_level_acceptance(self):
        r = qa.inspect_log(["header\n", completion()], [qa.CORE], 0)
        self.assertTrue(r["automation_ok"])
        self.assertEqual(r["tests"][0]["line"], 2)
        self.assertEqual(r["m1_acceptance"], "pending")

    def test_missing_and_prefix(self):
        for rows in ([], ["Automation RunTests Doupo.Core\n"], [completion(path=qa.CORE + ".Other")]):
            self.assertFalse(qa.inspect_log(rows, [qa.CORE], 0)["automation_ok"])

    def test_result_failures(self):
        for result in ("Fail", "Skipped", "NotRun", "Unknown"):
            rows = [completion(), completion(result, "Other")]
            self.assertFalse(qa.inspect_log(rows, [qa.CORE], 0)["automation_ok"])

    def test_malformed_and_truncated(self):
        for extra in ("Test Completed. Result={Success}", completion() * 2):
            self.assertFalse(qa.inspect_log([completion(), extra], [qa.CORE], 0)["automation_ok"])

    def test_duplicate(self):
        for result in ("Success", "Fail"):
            self.assertFalse(qa.inspect_log([completion(result), completion()], [qa.CORE], 0)["automation_ok"])

    def test_exit_status(self):
        for code in (None, 1, -1):
            self.assertFalse(qa.inspect_log([completion()], [qa.CORE], code)["automation_ok"])

    def test_require_all(self):
        paths = [qa.CORE, "Fixture"]
        self.assertFalse(qa.inspect_log([completion()], paths, 0)["automation_ok"])
        rows = [completion(), completion(path="Fixture")]
        self.assertTrue(qa.inspect_log(rows, paths, 0)["automation_ok"])


class Practice(unittest.TestCase):
    @staticmethod
    def fixture():
        tests = ["Editor", "PIE", "Practice", "Prompts", "Recovery", "Training"]
        lines = [completion().strip()] + [completion(path="Doupo.M1."+name).strip() for name in tests]
        for session in (1, 2):
            lines += ["Display: M1Assets environment=1", "Display: M1Travel left=1 right=1 back=1",
                      "Display: M1Start map=UEDPIE_0_L_Training",
                      f"M1PIE session={session} steps=5 hits=5 damage=185 chains=1"]
        for hz in (30, 60):
            lines += [f"Replay {hz} Hz complete=1 free=3", f"Free camera {hz} Hz hits=5 damage=185"]
        for hz in (30, 60, 120):
            lines.append(f"LogAutomationController: M1Practice hz={hz} arcs=1 break=1 expired=1 "
                         "recovered=1 resets=1 chains=2")
        lines += ["Display: M1Recovery rates=30,60,120 samples=36000 hits=335 resets=53",
                  "LogAutomationController: V03 at 217ms remaining=11.9768 cm",
                  "LogAutomationController: M1Limits pull=19/20 burst=29/30 cap=100 afterMiss=140.00 missRecovery=4/130"]
        return lines

    def test_complete_seven(self):
        self.assertIn("7 tests", suite.check_tests(self.fixture(), strict=True))

    def test_practice_markers_cannot_override_failure(self):
        for wrong in ("Fail", "NotRun", "Skipped"):
            lines = self.fixture()
            lines[3] = completion(wrong, "Doupo.M1.Practice")
            with self.assertRaises(ValueError):
                suite.check_tests(lines, strict=True)

    def test_required_practice_evidence(self):
        lines = self.fixture()
        for item in ("V03 at 217ms", "M1Limits", "hz=120 ", "Path={Doupo.M1.Practice}"):
            with self.subTest(item=item), self.assertRaises(ValueError):
                suite.check_tests([line for line in lines if item not in line], strict=True)
        for bad in ("pull=20/20", "burst=30/30", "cap=101", "afterMiss=108.00", "missRecovery=3/100"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                suite.check_tests(lines[:-1]+[re.sub(bad.split("=")[0]+r"=\S+", bad, lines[-1])], strict=True)

    def test_travel_not_shared_between_sessions(self):
        lines = self.fixture()
        lines.insert(8, lines.pop(12))  # two travel markers in the first PIE session
        with self.assertRaises(ValueError):
            replay.check_travel(lines, 2)

    def test_dodge_timing(self):
        self.assertAlmostEqual(558-practice.dodge_distance(.217), 11.9768, places=4)
        for fps in (30, 60):
            rows = []
            for frame in range(round(4.5*fps), round(5.1*fps)):
                t = (frame+1)/fps-4.6
                rows.append(dict(frame=frame, d=round(practice.dodge_distance(t), 2),
                                 lock="1", face="1.000", lag=0))
            practice.dodge_samples(rows, fps, True)
            for field, value in (("d", 108+450/fps/.28), ("face", -1), ("lag", 31), ("lock", "0")):
                bad = rows.copy()
                index = round(.1*fps)
                bad[index] = dict(bad[index], **{field: value})
                with self.subTest(field=field), self.assertRaises(ValueError):
                    practice.dodge_samples(bad, fps, True)
            with self.assertRaises(ValueError):
                practice.dodge_samples(rows[1:], fps, True)

    def test_practice_timeline(self):
        for fps, chain_frames in ((30, [508, 613]), (60, [1015, 1225])):
            trace = practice.expected(fps)
            self.assertEqual([e["step"] for e in trace if "step" in e], [2, 3, 4, 5, 4, 5, 6, 0])
            chains = [e for e in trace if e.get("event") == "Chain"]
            self.assertEqual([e["frame"] for e in chains], chain_frames)
            self.assertEqual([(e["hits"], e["damage"]) for e in chains], [(7, 240), (2, 85)])
            end, = [e for e in trace if e.get("event") == "DodgeEnd"]
            self.assertEqual(end["d"], 558)
            self.assertAlmostEqual(end["real"], 10.046667, places=6)


class Boundaries(unittest.TestCase):
    @staticmethod
    def fixture():
        markers = [f"[2026.12.26-22.00.00:000][ 42]LogTemp: Display: M1Boundary hz={hz} "
                   "reset=50 through=1 dodge=442 pull=8 chain=1/0 buffer=3" for hz in (30, 60, 120)]
        return Practice.fixture() + markers + [completion(path="Doupo.M1.Boundaries").strip()]

    def test_version_is_explicit(self):
        lines = self.fixture()
        self.assertIn("8 tests", suite.review("Tests-30", lines, boundaries=True)[0])
        with self.assertRaises(ValueError):
            suite.review("Tests-30", lines, strict=True)
        with self.assertRaises(ValueError):
            suite.review("Tests-30", Practice.fixture(), boundaries=True)
        with self.assertRaises(ValueError):
            suite.review("Tests-30", lines, r8=True, boundaries=True)

    def test_eight_unique_successes_and_strict_baseline(self):
        lines = self.fixture()
        for bad in (lines[:-1], lines + lines[-1:], lines + [completion(path="Other")],
                    lines[:-1] + [lines[-1].replace("Success", "Fail")]):
            with self.assertRaises(ValueError):
                suite.check_tests(bad, boundaries=True)
        for tag in ("M1Travel", "M1Limits", "M1Practice", "V03 at", "Path={Doupo.M1.Practice}"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                suite.check_tests([line for line in lines if tag not in line], boundaries=True)

    def test_boundary_markers(self):
        lines = self.fixture()[-4:-1]
        suite.check_boundary_markers(lines[::-1])
        for i, row in enumerate(lines):
            for bad in (lines[:i]+lines[i+1:], lines+[row]):
                with self.assertRaises(ValueError):
                    suite.check_boundary_markers(bad)
        for old, new in (("LogTemp", "LogAutomationController"), ("Display:", "Warning:"),
                         ("hz=120", "hz=60"), ("reset=50", "reset=5"), ("through=1", "through=0"),
                         ("dodge=442", "dodge=450"), ("pull=8", "pull=9"), ("chain=1/0", "chain=0/1"),
                         ("buffer=3", "buffer=30"), ("buffer=3", "buffer=3 buffer=3")):
            with self.subTest(token=old), self.assertRaises(ValueError):
                suite.check_boundary_markers(lines[:2]+[lines[-1].replace(old, new)])

    def test_independent_punch141(self):
        lines = ["Display: M1Audit case=BlinkOpenAgain d=550.000"]
        for action, d in (("id=0 event=Reset action=Idle", 550), ("id=1 event=Start action=Punch1", 141),
                          ("id=1 event=Miss action=Punch1", 109)):
            lines.append(f"Display: M1Event round=20 {action} p=(0,{d-200}) target=(0,-200) "
                         f"d={d}.000 hits=0 damage=0")
        lines += ["Display: M1Audit case=Punch141 d=109.000", "Display: M1Result PASS audit=20"]
        suite.check_punch141(lines)
        for i in range(len(lines)):
            with self.subTest(missing=i), self.assertRaises(ValueError):
                suite.check_punch141(lines[:i]+lines[i+1:])
        for before, after in (("event=Miss", "event=Hit"), ("141.000", "140.000"),
                              ("109.000", "109.001"), ("p=(0,-91)", "p=(0,-92)"),
                              ("hits=0", "hits=1"), ("damage=0", "damage=25")):
            with self.subTest(before=before), self.assertRaises(ValueError):
                suite.check_punch141([line.replace(before, after) for line in lines])


class Reference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = qa.reference()

    def test_checklist(self):
        base = (qa.ROOT / "docs/design/GD-06.md").read_text(encoding="utf-8")
        rows = qa.checklist()
        self.assertEqual(list(rows), re.findall(r"^\| ([ABC]\d+) ", base, re.M))
        self.assertTrue(all(v["status"] == "pending" for v in rows.values()))
        self.assertIn(qa.CORE, rows["C2"]["action"])
        self.assertIn("ANIM-02", rows["C3"]["action"])

    def test_links(self):
        for name in ("docs/design/GD-06.md", "docs/design/GD-07.md", "docs/qa/GD-07/R8.md", "docs/qa/GD-07/README.md",
                     "docs/qa/GD-07/EVIDENCE.md", "docs/qa/GD-07/CONTACT.md",
                     "docs/qa/GD-07/R1.md", "docs/qa/GD-07/R10.md", "docs/qa/GD-07/PM18.md"):
            f = qa.ROOT / name
            for link in re.findall(r"\]\(([^)]+)\)", f.read_text(encoding="utf-8")):
                self.assertTrue((f.parent / link).exists(), link)

    def test_punch(self):
        self.assertEqual(self.r["after_punch_cm"], [108, 108, 108])
        self.assertEqual(self.r["first_end_cm"], [108, 108, 108, 109, 136, 137])
        self.assertEqual(self.r["first_hits"], [True]*3 + [False]*3)
        self.assertEqual(qa.approach(86, 32), 86)
        self.assertEqual(qa.approach(550, 450), 108)
        self.assertEqual(self.r["chain_s"], [.48, .47, .67])

    def test_near_and_miss(self):
        self.assertEqual([(r["outcome"], r["travel_cm"]) for r in qa.edge_matrix()["B3"]],
                         [("near", 0), ("near", 0), ("pull", 1), ("pull", 580), ("miss", 0)])

    def test_log_only(self):
        report = qa.inspect_log([completion()], [qa.CORE], None, log_only=True)
        self.assertTrue(report["log_ok"])
        self.assertFalse(report["automation_ok"])

    def test_resource_and_damage(self):
        self.assertEqual((self.r["punch_gain"], self.r["skill_cost"]), (32, 50))
        self.assertEqual(self.r["cooldown_s"], [5, 7])
        self.assertEqual(self.r["free_qi_at_hit"], 1.989375)
        self.assertEqual((self.r["tutorial_damage"], self.r["free_damage"]), (185, 85))

    def test_pull(self):
        self.assertEqual((self.r["pull_limit_cm"], self.r["pull_half_angle"]), (800, 25))
        for mode, expected in [
            ("free", (550, 330, .283125, .383125, .663125, .430625, 170)),
            ("tutorial", (558, 338, .285625, .385625, .665625, .433125, 170)),
        ]:
            self.assertEqual(tuple(self.r[mode].values()), expected)
            self.assertGreater(self.r[mode]["cast_real_s"], .40)
            self.assertLess(self.r[mode]["cast_real_s"] - self.r[mode]["arrival_s"], .40)
        self.assertEqual(self.r["last_cast_after_arrival_s"], 1.0)

    def test_cast_and_rejection(self):
        snapshots = qa.edge_matrix()["B7"]
        actual = [(a["outcome"], a["qi_after"], a["cd_after"]) for a in snapshots]
        self.assertEqual(actual, [
            ("low_qi", 19, 0), ("cast_miss", 0, 5), ("cooldown", 50, 1),
            ("low_qi", 29, 0), ("cast_miss", 0, 7), ("cooldown", 50, 1)])

    def test_chain_failures(self):
        results = qa.edge_matrix()["B5_B6"]
        self.assertEqual([r["case"] for r in results if r["combo"]], ["earliest", "inclusive"])
        self.assertEqual(results[1]["resolved_s"], 1.28)

    def test_reset_matrix(self):
        reset = qa.edge_matrix()["A4"]
        self.assertEqual(len(reset["modes"]) * len(reset["during"]) * len(reset["simultaneous"]), 50)
        self.assertEqual(reset["after"]["qi"], self.r["skill_cost"])
        self.assertEqual(reset["after"]["target_xy"][1] + self.r["free"]["pull_cm"], 130)

    def test_camera_capture_and_settled(self):
        for distance, frame_yaw in ((550, -104.), (220, -139.78), (170, -145.67)):
            arm, yaw, _ = projection.view(distance, True, audit=True)
            self.assertAlmostEqual(yaw, frame_yaw, delta=.01)
            self.assertAlmostEqual(arm, 315.02, delta=.01)
        self.assertAlmostEqual(projection.view(220, False)[1], -141.2, delta=.01)
        self.assertAlmostEqual(projection.view(108, False, front=-1)[1], -104)

    def test_locked_arc_and_historical_drift(self):
        for fps, old_d in ((30, 123.55), (60, 116.03)):
            for sign in (-1, 1):
                x, y, z, d = qa.locked_strafe(fps, sign)
                self.assertEqual((round(x, 3), round(y, 3), z, d), (sign*107.504, -210.338, 0, 108))
                self.assertAlmostEqual(math.atan2(sign*x, y+200)*d, 180)
                self.assertEqual(round(qa.locked_strafe(fps, sign, r8=True)[3], 2), old_d)

    def test_rocks_synthetic(self):
        for fps in (30, 60):
            steps = [f"Display: M1Rock index={i} yaw={yaw} tick={tick} step={1800/fps}"
                     for i in range(3) for yaw in (45, 90, 135) for tick in range(1, fps)]
            files = suite.rocks(steps, fps)
            self.assertEqual(len(set(files)), 27)
            self.assertEqual(files[-1], f"M1_R2_135_{fps}_{fps-1}.png")
            with self.assertRaises(ValueError):
                suite.rocks(steps[1:], fps)
            steps[0] = steps[0].split(" step=")[0] + " step=60.01"
            with self.assertRaises(ValueError):
                suite.rocks(steps, fps)

    def test_frame_independent_follow(self):
        for fps in (30, 60, 144):
            # Solve the discrete recurrence separately from verify.reference_lag.
            expected = 600 / fps * (1 - math.exp(-28)) / math.expm1(14 / fps)
            self.assertAlmostEqual(qa.reference_lag(fps), expected, places=4)
        self.assertAlmostEqual(qa.reference_lag(30, 8, 300), 33, delta=1)
        self.assertAlmostEqual(qa.reference_lag(144, 8, 300), 37, delta=1)

    def test_overlap_reference(self):
        # Synthetic stress case. A later, longer impact must not be cleared by the first.
        for fps in (30, 60, 144):
            end, trauma, now = 0, 0, 0
            pending = [(0, .05, .15), (.03, .09, .32)]
            for frame in range(fps + 1):
                t = frame / fps
                while pending and pending[0][0] <= t:
                    start, duration, strength = pending.pop(0)
                    trauma = min(1, max(0, trauma - (start - now) * 1.7) + strength)
                    now = start
                    end = max(end, start + duration)
                trauma = max(0, trauma - (t - now) * 1.7)
                now = t
                scale = .05 if t < end else 1
                self.assertEqual(scale, .05 if t < .12 else 1)
                if t >= .03 + 1 / 1.7:
                    self.assertEqual(trauma, 0)
            self.assertEqual(trauma, 0)


if __name__ == "__main__":
    unittest.main()
