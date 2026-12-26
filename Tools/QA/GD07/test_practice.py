"""GD-07 developer probes on PM-18 logs. No sample is changed or certified by these tests."""
import argparse
from pathlib import Path

import practice
import replay
import suite


def reject(fn, lines, edits):
    for match, old, new in edits:
        changed = lines.copy()
        index = next((i for i, line in enumerate(lines) if match in line and old in line), None)
        if index is None:
            raise AssertionError(f"missing probe {match}: {old}")
        changed[index] = changed[index].replace(old, new, 1)
        try:
            fn(changed)
        except ValueError:
            continue
        raise AssertionError(f"accepted {match}: {old} -> {new}")
    return len(edits)


def probe_run(path, fps):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    suite.check_header(lines, fps, movie=True)
    print(fps, practice.inspect(lines, fps))
    edits = [
        ("LogInit: Command Line:", "-M1Practice", "-M1Standard"),
        ("LogInit: Command Line:", f"-fps={fps}", f"-fps={90-fps}"),
        ("M1Event ", "event=Break", "event=Reset"),
        ("event=Break", "hits=1 damage=25", "hits=0 damage=0"),
        ("id=2 event=Start action=Punch1", "Punch1", "Punch2"),
        ("event=Hit action=Punch3", "hits=4 damage=125", "hits=3 damage=100"),
        ("event=Hit action=Punch2", "qi=100.000", "qi=100.372"),
        ("event=Start action=Dodge", "d=108.000", "d=109.000"),
        ("event=DodgeEnd", "d=558.000", "d=557.000"),
        ("event=DodgeEnd", "358.000", "-758.000"),
        ("event=DodgeEnd", "real=10.046", "real=10.047"),
        ("event=DodgeEnd", "t=9.847", "t=9.848"),
        ("event=Interrupted", "Interrupted", "Expired"),
        ("event=Interrupted", "hits=5 damage=155", "hits=5 damage=154"),
        ("event=Interrupted", "t=11.686", "t=11.680"),
        ("M1Lesson step=4 t=11.", "step=4", "step=5"),
        ("id=7 event=Start action=Pull", "d=422.000", "d=550.000"),
        ("id=7 event=Arrive", "Arrive", "Near"),
        ("id=8 event=Start action=Burst", "t=16.", "t=17."),
        ("id=8 event=Chain", "round=1", "round=2"),
        ("id=8 event=Chain", "hits=7 damage=240", "hits=8 damage=270"),
        ("id=8 event=Mode", "Mode", "Reset"),
        ("round=2 id=0 event=Reset", "qi=50.000", "qi=49.000"),
        ("round=2 id=1 event=Start", "frame=", "frame=1"),
        ("round=2 id=2 event=Chain", "hits=2 damage=85", "hits=2 damage=84"),
        ("M1Result ", "rounds=2", "rounds=5"),
        ("M1Result ", "PASS", "FAIL"),
    ]
    count = reject(lambda data: practice.inspect(data, fps), lines, edits)
    print(f"{fps} FPS: {count} trace controls rejected")
    return count


def probe_tests(path, *, boundaries=False):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    suite.check_tests(lines, boundaries=boundaries)
    practice.check_markers(lines)
    records = [line for line in lines if "Test Completed." in line]
    expected = 8 if boundaries else 7
    if len(records) != expected or sum("Path={Doupo.M1.Practice}" in line for line in records) != 1:
        raise AssertionError(f"need {expected} successful test records including Practice")
    print(f"{expected} completions and three practice markers checked.")
    edits = [("M1Practice hz=120 ", "hz=120", "hz=60"),
             ("M1Practice hz=30 ", "M1Practice", "M1Other"),
             ("M1Practice hz=60 ", "chains=2", "chains=20")]
    edits += [("M1Practice hz=60 ", f"{key}=1", f"{key}=0")
              for key in ("arcs", "break", "expired", "recovered", "resets")]
    edits += [("M1Limits ", token, "invalid") for token in
              ("pull=19/20", "burst=29/30", "cap=100", "afterMiss=140.00", "missRecovery=4/130")]
    failed = [("Test Completed. Result={Success} Name={Practice}", "Result={Success}", "Result={Fail}")]
    return (reject(practice.check_markers, lines, edits)
            + reject(lambda data: suite.check_tests(data, boundaries=boundaries), lines, failed))


def probe_travel():
    # Separate synthetic asset fixture, never inserted into a captured run.
    marker = "Display: M1Travel left=1 right=1 back=1"
    lines = ["Display: M1Assets environment=1", marker, "Display: M1Start map=L_Training"]*2
    replay.check_travel(lines, 2)
    edits = [(marker, f"{key}=1", f"{key}=0") for key in ("left", "right", "back")]
    edits.extend([(marker, marker, ""), (marker, marker, marker+" back=1"),
                  ("M1Assets", "M1Assets", "M1Travel")])
    return reject(lambda data: replay.check_travel(data, 2), lines, edits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--practice-root", type=Path)
    parser.add_argument("--boundaries", action="store_true",
                        help="require PM-21 Tests-30 for Practice probes, use suite.py for Audit")
    args = parser.parse_args()
    total = probe_tests(suite.locate(args.root, "Tests-30"), boundaries=args.boundaries) + probe_travel()
    for rate in (30, 60):
        total += probe_run(suite.locate(args.practice_root or args.root, f"Practice-{rate}"), rate)
    mode = "--boundaries" if args.boundaries else "--strict-practice"
    print(f"{total} negative controls rejected. Developer checks only. Run suite.py {mode} for acceptance.")
