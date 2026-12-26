"""Read GD-07 M1 evidence, archived per mode or flat. Never run UE or modify evidence."""
import argparse
import hashlib
import math
from pathlib import Path
import re
import sys

import practice
import projection
import replay
import verify


def require(ok, why):
    if not ok:
        raise ValueError(why)


def locate(root, key):
    if key.startswith("Practice-"):
        return root / key / "Run.log"
    nested = root / key / (key + ".log")
    return nested if nested.is_file() else root / (key + ".log")


def rows(lines, tag):
    return [dict(re.findall(r"(\w+)=([^\s]+)", line))
            for line in lines if "Display: M1" + tag + " " in line]


def near(actual, wanted, eps=.005):
    require(math.isclose(float(actual), wanted, abs_tol=eps), f"{actual} != {wanted}")


def check_boundary_markers(lines):
    """Require the three UE_LOG records themselves, not automation summaries."""
    found = [re.sub(r"^(?:\[[^\]]*\])+", "", line)
             for line in lines if re.search(r"\bM1Boundary\b", line)]
    expected = [f"LogTemp: Display: M1Boundary hz={hz} reset=50 through=1 dodge=442 "
                "pull=8 chain=1/0 buffer=3" for hz in (30, 60, 120)]
    require(sorted(found) == sorted(expected), f"boundary markers: {found}")


def check_tests(lines, *, strict=False, boundaries=False):
    strict = strict or boundaries
    paths = [verify.CORE] + ["Doupo.M1." + k for k in ("Editor", "PIE", "Prompts", "Recovery", "Training")]
    if strict:
        paths.append("Doupo.M1.Practice")
    if boundaries:
        paths.append("Doupo.M1.Boundaries")
    report = verify.inspect_log(lines, paths, None, log_only=True)
    require(report["log_ok"], report["issues"])
    markers = [f"M1PIE session={i} steps=5 hits=5 damage=185 chains=1" for i in (1, 2)]
    for hz in (30, 60):
        markers.extend([f"Replay {hz} Hz complete=1 free=3", f"Free camera {hz} Hz hits=5 damage=185"])
    for mark in markers:
        require(sum(line.endswith(mark) for line in lines) == 1, mark)
    recovery, = rows(lines, "Recovery")
    require(recovery["rates"] == "30,60,120" and recovery["samples"] == "36000", recovery)
    require(int(recovery["hits"]) > 0 and int(recovery["resets"]) > 0, recovery)
    if strict:
        practice.check_markers(lines)
        require(len(report["tests"]) == len(paths), f"expected exactly {len(paths)} automation tests")
        if boundaries:
            check_boundary_markers(lines)
        issues = []
        try:
            replay.check_travel(lines, sessions=2)
        except ValueError as exc:
            issues.append(str(exc))
        budget = 558-practice.dodge_distance(.217)
        readings = [line.split("LogAutomationController: ")[-1] for line in lines if "V03 at 217ms" in line]
        if readings != [f"V03 at 217ms remaining={budget:.4f} cm"]:
            issues.append(f"V03 landing at 217ms: expected {budget:.4f} cm, got {readings}")
        require(not issues, ", ".join(issues))
    return (f"{len(paths)} tests, 2 PIE, Recovery 30/60/120 Hz, 36000 samples, "
            f"hits={int(recovery['hits'])} resets={int(recovery['resets'])}")


def check_header(lines, fps, *, movie=False):
    cmd, = [line for line in lines if "LogInit: Command Line:" in line]
    require(f"-fps={fps}" in cmd.split() and "-usefixedtimestep" in cmd, "wrong capture rate")
    if not movie:  # PM-16 capture uses the default rig without command-line overrides.
        for flag in ("Arm=320", "LockArm=315", "Height=119", "Pitch=-11", "Far=14", "Close=60"):
            require("-M1" + flag in cmd.split(), flag)
    for kind, values in (("Assets", replay.ASSETS), ("Contact", dict(stop=108, reach=82)),
                         ("Start", dict(reach=82, shoulder=100, replay=1))):
        header, = rows(lines, kind)
        for key, value in values.items():
            near(header[key], value, 0)
    require(header["map"] == "L_Training", "wrong map")
    result, = [line for line in lines if "Display: M1Result " in line]
    require("M1Result PASS " in result, result)
    return result


def poses(lines, fps):
    hits = [r for r in rows(lines, "Event") if r["event"] == "Hit"]
    samples = rows(lines, "HitPose")
    require(len(hits) == len(samples) == 11, "expected 11 contact poses")
    files = []
    for i, (hit, pose) in enumerate(zip(hits, samples)):
        require(all(hit[k] == pose[k] for k in ("action", "frame")), pose)
        near(pose["d"], float(hit["d"]))
        if i < 3:
            near(pose["L"], (1, .88, 1)[i])
            near(pose["R"], (.88, 1, .94)[i])
        files.extend(f"M1_{fps}_{int(hit['frame']) + j:05}.png" for j in range(3))
    return files


def shots(lines, *, strict=False):
    expected = [(15, 550), (66, 130), (78, 130), (87, 108), (104, 108), (125, 108),
                (145, 536.57), (168, 558), (172, 280.67), (175, 220), (189, 170), (213, 170),
                (234, 550), (269, 550), (275, 220), (280, 220), (290, 170), (435, 170)]
    files = []
    for row, (frame, distance) in zip(rows(lines, "Shot"), expected, strict=True):
        require(int(row["frame"]) == frame, row)
        if strict and frame == 145:
            near(row["d"], practice.dodge_distance((frame+1)/30-4.6), .0051)
        else:
            near(row["d"], distance, .02)
        locked = 78 <= frame <= 213
        near(row["locked"], int(locked))
        near(row["arm"], 315 if locked else 320, .7)
        files.append(f"M1_{frame:05}.png")
    return files


def check_events(lines, count, actions):
    """Audit/Checks reset between setups. Reject stale impacts and unexpected chains."""
    expected = [(i, "Idle.Reset") for i in range(1, count+1)]
    for num, spec in actions.items():
        action, *events = spec.split()
        expected.extend((num, action+"."+e) for e in events)
    actual = []
    for row in rows(lines, "Event"):
        event = row["event"]
        actual.append((int(row["round"]), row["action"]+"."+event))
        if event in ("Near", "Blocked", "Miss", "Reset", "Hit"):
            hit = event == "Hit"
            near(math.dist(replay.xy(row["p"]), replay.xy(row["target"])), float(row["d"]))
            if event == "Near":
                near(row["d"], 220)
            near(row["hits"], int(hit))
            near(row["damage"], replay.DAMAGE[row["action"]] if hit else 0)
            if event == "Reset":
                near(row["qi"], 50)
                near(row["d"], 550)
                require(replay.xy(row["p"]) == (0, 350) and replay.xy(row["target"]) == (0, -200), row)
            elif event in ("Miss", "Hit"):
                near(row["regen"], float(row["t"])*3, .001)
                cost = {"Pull": 20, "Burst": 30, "Punch1": -8 if hit else 0}[row["action"]]
                near(row["qi"], 50-cost+float(row["regen"]), .002)
    require(actual == sorted(expected, key=lambda v: v[0]), "wrong isolated event sequence")


def endpoint(row, expected):
    """Compare every component at UE log precision, including the signed side."""
    require(row["p"].startswith("X="), row)
    actual = (row["p"][2:], row["Y"], row["Z"], row["distance"])
    for label, raw, value, digits in zip(("X", "Y", "Z", "d"), actual, expected, (3, 3, 3, 2)):
        wanted = round(value, digits)
        require(float(raw) == wanted, f"{row['step']} {label}={raw}, expected {wanted:.{digits}f}")


def checks(lines, fps, *, r8=False):
    check_events(lines, 12, {2: "Dodge Start DodgeEnd", 5: "Pull Start PullStart Blocked Miss",
                             6: "Burst Start Hit", 8: "Burst Start Hit", 9: "Burst Start Miss",
                             10: "Pull Start Near Hit", 11: "Punch1 Start Hit"})
    names = "Retreat Left Right Blocked ResetBurst Decay Miss Near ResetFist".split()
    steps = rows(lines, "Checks")
    require([r["step"] for r in steps] == names, "expected 9 checks")
    for row, d in zip(steps, [558, None, None, 450, 550, 170, 500, 220, 550]):
        require(row["active"] == row["errors"] == "0", row)
        near(row["hits"], int(row["step"] in ("Decay", "Near")))
        if row["step"] == "Retreat":
            endpoint(row, (0., 358., 0., 558.))
        elif d is None:
            sign = -1 if row["step"] == "Left" else 1
            endpoint(row, verify.locked_strafe(fps, sign, r8=r8))
        else:
            near(row["distance"], d)
    dodge = [r for r in rows(lines, "Event") if r["action"] == "Dodge"]
    for event, y, t in zip(dodge, (-92., 358.), (.2, .48), strict=True):
        require(replay.xy(event["p"]) == (0., y) and replay.xy(event["target"]) == (0., -200.), event)
        near(event["d"], y+200, .0005)
        near(event["t"], t, .000001)
    files = [] if r8 else [f"M1_{fps}_{name}.png" for name in names]
    return f"9 checks, side d={steps[1]['distance']} Right=({steps[2]['p']},{steps[2]['Y']})", files


def check_punch141(lines):
    """The blink triplet shares round 19. Only the next setup may use round 20."""
    trace = [line.split("Display: M1", 1)[1] for line in lines
             if re.search(r"Display: M1(?:Event|Audit|Result) ", line)]
    order = ("Audit case=BlinkOpenAgain ", "Event round=20 id=0 event=Reset action=Idle ",
             "Event round=20 id=1 event=Start action=Punch1 ", "Event round=20 id=1 event=Miss action=Punch1 ",
             "Audit case=Punch141 ", "Result PASS audit=20")
    require(all(line.startswith(prefix) for line, prefix in zip(trace[-6:], order, strict=True)),
            "expected fresh round 20 after BlinkOpenAgain, then Punch141 and PASS")
    for row, distance in zip(rows(lines, "Event")[-3:], (550, 141, 109), strict=True):
        require(row["hits"] == row["damage"] == "0", row)
        require(float(row["d"]) == distance and replay.xy(row["target"]) == (0, -200)
                and replay.xy(row["p"]) == (0, distance-200), row)


def audit(lines, *, boundaries=False):
    actions = {8: "Punch1 Start Hit", 9: "Punch1 Start Hit", 10: "Punch1 Start Miss",
               11: "Punch1 Start Miss", 12: "Burst Start Miss", 14: "Pull Start PullStart",
               16: "Pull Start PullStart Arrive Hit", 18: "Pull Start Near Hit"}
    names = ("Free550 Lock550 Free220 Lock220 Free170 Lock170 Punch127 Punch140 Punch168 Punch169 "
             "Empty Rock ExitRock ResetTravel ResetImpact NearPull BlinkOpen BlinkClosed BlinkOpenAgain").split()
    distances = [550, 550, 220, 220, 170, 170, 108, 108, 136, 137, 600, 488, 158, 550, 550, 220, 550, 550, 550]
    if boundaries:
        names.append("Punch141")
        distances.append(109)
        actions[20] = "Punch1 Start Miss"
    check_events(lines, len(names), actions)
    if boundaries:
        check_punch141(lines)
    files = []
    # rows() retains the last Y/Z pair (camera) when the pawn also logs Y/Z.
    data = [line for line in lines if "Display: M1Audit " in line]
    for i, (line, name, d) in enumerate(zip(data, names, distances, strict=True)):
        row, = rows([line], "Audit")
        require(row["case"] == name, name)
        near(row["d"], d)
        damage = {"Punch127": 25, "Punch140": 25, "NearPull": 30}.get(name, 0)
        near(row["hits"], int(damage > 0))
        near(row["damage"], damage)
        near(row["blink"], int(name == "BlinkClosed"))
        z = float(row["Z"])
        arm = float(row["arm"])
        if i < 6 or 13 <= i <= 15:
            require(" p=X=0.000 Y=350.000 Z=0.000 " in line, name)
            length, yaw, eye = projection.view(d, name.startswith("Lock"), audit=True)
            near(arm, length, .05)
            near(row["yaw"], yaw, .02)
            near(row["camera"][2:], eye[0], .06)
            near(row["Y"], 350+eye[1], .06)
            near(z, eye[2], .06)
        if name == "Punch141":
            require(float(row["d"]) == 109 and row["hits"] == row["damage"] == "0"
                    and " p=X=0.000 Y=-91.000 Z=0.000 " in line, line)
        if name == "Rock":
            require(265 <= arm < 270 and z > 300, "rock camera did not lift")
        if name == "ExitRock":
            require(315 < arm <= 320 and 179 < z < 190, "rock camera did not recover")
        files.append(f"M1_{i:02}_{name}.png")
    return files


def rocks(lines, fps):
    frames = iter(rows(lines, "Rock"))
    files = []
    for index in range(3):
        for yaw in (45, 90, 135):
            for tick in range(1, fps):
                row = next(frames, None)
                require(row and [int(row[k]) for k in ("index", "yaw", "tick")] == [index, yaw, tick],
                        f"rock {index}/{yaw}/{tick}")
                require(0 <= float(row["step"]) <= 1800/fps + .005, row)
            for tick in (fps//2-1, fps*2//3, fps-1):
                files.append(f"M1_R{index}_{yaw:03}_{fps:02}_{tick:02}.png")
    require(next(frames, None) is None, "duplicate rock sweep")
    return files


def review(key, lines, *, r8=False, strict=False, boundaries=False):
    require(not (boundaries and r8), "Boundaries cannot use R8 checks")
    strict = strict or boundaries
    mode, hz = key.split("-")
    fps = int(hz)
    if mode == "Tests":
        return check_tests(lines, strict=strict, boundaries=boundaries), []
    result = check_header(lines, fps, movie=(mode == "Practice"))
    if mode == "Practice":
        description = practice.inspect(lines, fps)
        replay.check_travel(lines)
        return description, []
    if strict:
        replay.check_travel(lines)
    if mode == "Checks":
        require(result.endswith("checks=9 errors=0"), result)
        return checks(lines, fps, r8=r8)
    if mode == "Audit":
        count = 20 if boundaries else 19
        suffix = "Display: M1Result PASS audit=20" if boundaries else "audit=19"
        require(result.endswith(suffix), result)
        return f"{count} setups", audit(lines, boundaries=boundaries)
    if mode == "Rocks":
        require(result.endswith("rocks=3"), result)
        return "9 sweeps", rocks(lines, fps)
    report = replay.inspect(lines, fps)
    require(report["events_ok"], report["issues"])
    if mode == "Dodge":
        cmd, = [line.split() for line in lines if "LogInit: Command Line:" in line]
        require("-M1Dodge" in cmd, "missing Dodge capture flag")
        locked = "-M1Unlocked" not in cmd
        practice.dodge_samples(rows(lines, "Dodge"), fps, locked)
        return f"V03 {round(.6*fps)} samples, locked={locked}", []
    files = poses(lines, fps) if mode == "Hits" else shots(lines, strict=strict)
    rounds = [r for r in report["rounds"] if r["round"] != 2]
    return "tutorial+3 free, chain frames=" + str([r["frame"] for r in rounds]), files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--rocks", action="store_true", help="also require both 27-image sweeps")
    versions = parser.add_mutually_exclusive_group()
    versions.add_argument("--strict-practice", action="store_true",
                          help="require seven tests, Travel at each start, V03 and 30/60 Practice")
    parser.add_argument("--boundaries", action="store_true",
                        help="PM-21: require eight tests and all 20 Audit frames, implies --strict-practice")
    parser.add_argument("--practice-root", type=Path, help="folder containing Practice-30 and Practice-60")
    parser.add_argument("--practice-only", action="store_true", help="only Tests and both Practice logs")
    parser.add_argument("--dodge", action="store_true", help="also require two V03 Dodge logs")
    versions.add_argument("--r8", action="store_true", help="historical 83ec7bc tangent checks only")
    args = parser.parse_args()
    if args.boundaries:
        if args.r8 or args.practice_only:
            parser.error("--boundaries requires full Audit and excludes --r8 and --practice-only")
        args.strict_practice = True
    if (args.practice_only or args.practice_root or args.dodge) and not args.strict_practice:
        parser.error("practice and dodge options require --strict-practice")
    if args.practice_only and (args.rocks or args.dodge):
        parser.error("--practice-only excludes Rocks and Dodge")
    print("baseline:", "strict Practice + Travel + V03 + Boundaries" if args.boundaries
          else "strict Practice + Travel + V03" if args.strict_practice
          else "R8 tangent (historical)" if args.r8 else "64f3777 locked arc")
    keys = ["Tests-30", "Checks-30", "Checks-60", "Audit-60", "Shots-30", "Hits-60"]
    if args.strict_practice:
        if args.practice_only:
            keys = ["Tests-30"]
        keys += ["Practice-30", "Practice-60"]
    if args.dodge:
        keys += ["Dodge-30", "Dodge-60"]
    if args.rocks:
        keys += ["Rocks-30", "Rocks-60"]
    errors = 0
    for key in keys:
        base = args.practice_root if args.practice_root and key.startswith("Practice-") else args.root
        path = locate(base, key)
        try:
            raw = path.read_bytes()
            message, files = review(key, raw.decode("utf-8-sig").splitlines(), r8=args.r8,
                                    strict=args.strict_practice, boundaries=args.boundaries)
            folder = key.split("-")[0]
            # Archived Checks use a dedicated folder. Training.ps1 writes flat runs to Audit.
            if folder == "Checks" and path.parent == args.root:
                folder = "Audit"
            for name in files:
                with (path.parent / folder / name).open("rb") as image:
                    require(image.read(8) == b"\x89PNG\r\n\x1a\n", f"invalid PNG header: {name}")
            print(key, message, f"PNG headers={len(files)} sha256={hashlib.sha256(raw).hexdigest()}")
        except (OSError, ValueError, KeyError, IndexError) as exc:
            print(key, "FAIL", exc, file=sys.stderr)
            errors += 1
    print(f"evidence errors={errors}, process exit codes unchecked, human acceptance pending")
    return int(errors != 0)


if __name__ == "__main__":
    sys.exit(main())
