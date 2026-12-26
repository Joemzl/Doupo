"""Exercise the checker on an actual CL-11 baseline log and in-memory negative controls."""
import argparse
from pathlib import Path
import replay


def run(path, fps):
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    report = replay.inspect(lines, fps)
    if not report["events_ok"]:
        raise ValueError(report["issues"])
    probes = [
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
    print(f"{fps} FPS: event checks OK, 10/10 negative controls rejected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="directory with Replay-30.log and Replay-60.log")
    args = parser.parse_args()
    for rate in (30, 60):
        run(args.root / f"Replay-{rate}.log", rate)
