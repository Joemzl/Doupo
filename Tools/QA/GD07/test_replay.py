"""Exercise the checker on an actual CL-11 baseline log and in-memory negative controls."""
import argparse
from pathlib import Path
import replay
import suite


def run(path, fps):
    text = path.read_text(encoding="utf-8-sig")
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


def negative(root, key, before, after):
    log = suite.locate(root, key).read_text(encoding="utf-8-sig")
    suite.review(key, log.splitlines())
    changed = log.replace(before, after, 1)
    if changed == log:
        raise ValueError(f"missing probe {before}")
    try:
        suite.review(key, changed.splitlines())
    except ValueError:
        return
    raise ValueError(f"negative control accepted: {before}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="same directory as suite.py input")
    args = parser.parse_args()
    for rate, mode in ((30, "Shots"), (60, "Hits")):
        run(suite.locate(args.root, f"{mode}-{rate}"), rate)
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
    for probe in probes:
        negative(args.root, *probe)
    print(f"{len(probes)} suite controls rejected")
