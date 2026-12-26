"""Check archived logs and in-memory faults. Never substitute for the two Practice runs."""
import argparse
import sys
from pathlib import Path
import replay
import suite


def run(text, fps):
    lines = text.splitlines()
    report = replay.inspect(lines, fps)
    if not report["events_ok"]:
        raise ValueError(report["issues"])
    probes = [
        ("stop=108.00", "stop=66.00"),
        ("reach=82.00", "reach=110.00"),
        ("p=(0.000,-70.000)", "p=(0.000,-69.000)"),
        ("event=Mode action=Idle t=0.", "event=Mode action=Idle t=1."),
        ("event=Arrive", "event=Near"),
        ("event=Chain", "event=Hit"),
        ("M1Lesson step=6", "M1Lesson step=4"),
        ("hits=2 damage=85", "hits=2 damage=84"),
        ("qi=50.000 regen=0.000", "qi=49.000 regen=0.000"),
        ("d=170.000", "d=171.000"),
        ("M1Result PASS", "M1Result FAIL"),
    ]
    for before, after in probes:
        changed = text.replace(before, after, 1)
        if changed == text or replay.inspect(changed.splitlines(), fps)["events_ok"]:
            raise ValueError(f"negative control failed: {before}")
    for bad_lines, rate in ((lines, 90 - fps), (lines + lines, fps), ([], fps)):
        if replay.inspect(bad_lines, rate)["events_ok"]:
            raise ValueError("wrong FPS, duplicate or empty log accepted")
    print(f"{fps} FPS: event checks OK, {len(probes)+3} negative controls rejected")


def negative(logs, key, before, after, *, strict, boundaries=False):
    # The same immutable snapshot already passed this same version of suite.review.
    log = logs[key]
    changed = log.replace(before, after, 1)
    if changed == log:
        raise ValueError(f"{key}: missing probe {before}")
    try:
        suite.review(key, changed.splitlines(), strict=strict, boundaries=boundaries)
    except ValueError:
        return
    raise ValueError(f"{key}: negative control accepted: {before} -> {after}")


def strict_probes(keys):
    # A success summary must not hide a missing test, an incomplete rate or old motion.
    completed = "Test Completed. Result={Success} Name={Practice} Path={Doupo.M1.Practice}"
    probes = [
        ("Tests-30", completed, completed.replace("Success", "Fail")),
        ("Tests-30", completed, ""),
        ("Tests-30", "M1Limits pull=19/20", "M1Limits pull=20/20"),
        ("Tests-30", "V03 at 217ms remaining=11.9768 cm", "V03 at 217ms remaining=101.2500 cm"),
        ("Shots-30", "d=557.96 locked=1", "d=536.57 locked=1"),
    ]
    for hz, flag in ((30, "break"), (60, "expired"), (120, "recovered")):
        marker = f"M1Practice hz={hz} arcs=1 break=1 expired=1 recovered=1 resets=1 chains=2"
        probes.append(("Tests-30", marker, marker.replace(flag+"=1", flag+"=0")))
    for key in keys:
        probes.append((key, "M1Travel left=1 right=1 back=1", "M1Travel left=1 right=1 back=0"))
    for fps, frame in ((30, 145), (60, 291)):
        # Both samples are 8/30 seconds into the same 280 ms retreat.
        dodge = f"Dodge-{fps}"
        sample = f"M1Dodge frame={frame} d=557.96"
        probes.extend([
            (dodge, sample, sample.replace("557.96", "536.57")),
            (dodge, sample, sample.replace("M1Dodge", "MissingSample")),
            (dodge, "face=1.000", "face=-1.000"),
            (dodge, "lag=30.00", "lag=30.01"),
            (f"Rocks-{fps}", "M1Rock index=0 yaw=45 tick=1 ", "M1Rock index=0 yaw=45 tick=2 "),
        ])
    return probes


def boundary_probes(logs):
    tests, audit = "Tests-30", "Audit-60"
    completed, = [line for line in logs[tests].splitlines()
                  if "Test Completed." in line and "Path={Doupo.M1.Boundaries}" in line]
    probes = [(tests, completed, replacement) for replacement in
              ("", completed.replace("{Success}", "{Fail}"), completed+"\n"+completed)]
    markers = [f"LogTemp: Display: M1Boundary hz={hz} reset=50 through=1 dodge=442 pull=8 chain=1/0 buffer=3"
               for hz in (30, 60, 120)]
    for marker in markers:
        probes.extend([(tests, marker, ""), (tests, marker, marker+"\n"+marker)])
    for before, after in (("reset=50", "reset=49"), ("through=1", "through=0"),
                          ("dodge=442", "dodge=450"), ("pull=8", "pull=7"),
                          ("chain=1/0", "chain=1/1"), ("buffer=3", "buffer=30")):
        probes.append((tests, markers[0], markers[0].replace(before, after)))
    for line in logs[audit].splitlines():
        if "M1Event round=20 " in line or "M1Audit case=Punch141 " in line:
            probes.append((audit, line, ""))
            for before, after in (("event=Miss", "event=Hit"), ("d=141.000", "d=140.000"),
                                  ("d=109.000", "d=108.000"), ("damage=0", "damage=25"),
                                  ("hits=0", "hits=1"), ("round=20", "round=19")):
                if before in line:
                    probes.append((audit, line, line.replace(before, after)))
    probes += [(audit, "case=Punch141", "case=Punch140"),
               (audit, "case=BlinkOpenAgain", "case=Punch141"),
               (audit, "PASS audit=20", "PASS audit=19")]
    return probes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="same directory as suite.py input")
    parser.add_argument("--strict-practice", action="store_true",
                        help="seven tests, Travel and V03, including 30/60 Dodge and Rocks logs")
    parser.add_argument("--boundaries", action="store_true",
                        help="also check PM-21 Boundaries and Punch141 logs, implies --strict-practice")
    args = parser.parse_args()
    strict = args.strict_practice or args.boundaries
    keys = ["Tests-30", "Shots-30", "Hits-60", "Checks-30", "Checks-60", "Audit-60"]
    if strict:
        keys += ["Dodge-30", "Dodge-60", "Rocks-30", "Rocks-60"]
    print("baseline:", "strict Practice + Travel + V03 + Boundaries" if args.boundaries
          else "strict Practice + Travel + V03" if strict else "R10")
    logs = {}
    for key in keys:
        logs[key] = suite.locate(args.root, key).read_text(encoding="utf-8-sig")
        try:
            summary, _ = suite.review(key, logs[key].splitlines(), strict=strict, boundaries=args.boundaries)
        except (KeyError, IndexError, ValueError) as exc:
            raise ValueError(f"{key}: original log failed: {exc}") from exc
        print(key, summary)
    for rate, mode in ((30, "Shots"), (60, "Hits")):
        run(logs[f"{mode}-{rate}"], rate)
    probes = [
        ("Tests-30", "samples=36000", "samples=35999"),
        ("Tests-30", "M1PIE session=2", "M1PIE session=1"),
        ("Checks-30", "event=Blocked", "event=Hit"),
        ("Checks-60", "active=0 errors=0", "active=1 errors=0"),
        ("Audit-60", "event=Near", "event=Arrive"),
        ("Audit-60", "qi=52.460 regen=2.460", "qi=60.460 regen=2.460"),
        ("Audit-60", "case=ResetTravel", "case=ResetImpact"),
        ("Audit-60", "arm=265.003", "arm=0.000"),
        ("Audit-60", "yaw=-139.78", "yaw=-90.00"),
        ("Hits-60", "L=1.000 R=0.880", "L=0.000 R=0.880"),
        ("Shots-30", "effects=4", "effects=3"),
    ]
    for fps, d, x, y in ((30, "123.55", "123.523", "-197.541"),
                          (60, "116.03", "115.963", "-204.064")):
        key = f"Checks-{fps}"
        left = "step=Left distance=108.00 p=X=-107.504 Y=-210.338"
        probes.extend([
            (key, left, f"step=Left distance={d} p=X=-{x} Y={y}"),
            (key, left, left.replace("-107.504", "107.504")),
            (key, "step=Right distance=108.00 p=X=107.504", "step=Right distance=108.00 p=X=-107.504"),
            (key, left, left.replace("-210.338", "-189.662")),  # same radius, short arc
            (key, left, left.replace("-210.338", "-210.337")),
            (key, left, left.replace("108.00", "108.01")),
            (key, "step=Retreat distance=558.00 p=X=0.000 Y=358.000",
             "step=Retreat distance=558.00 p=X=0.000 Y=-758.000"),
        ])
    if strict:
        probes.extend(strict_probes(keys))
    if args.boundaries:
        probes.extend(boundary_probes(logs))
    for probe in probes:
        negative(logs, *probe, strict=strict, boundaries=args.boundaries)
    print(f"{len(probes)} suite controls rejected. Log probes only, no Practice movie checks.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"GD-07 replay probes: {exc}")
