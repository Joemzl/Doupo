"""Audit CL-11 TrainingReplay.h startup, lesson, reset and three practice rounds."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

MARKER = re.compile(r"\bM1(Assets|Contact|Event|Lesson|Start|Result) (.*)")
ASSETS = dict(environment=1, target=1, skin=1, animations=8, effects=4, line=1, wave=1)
FINISH = ["Pull.Start", "Pull.PullStart", "Pull.Arrive", "Pull.Hit",
          "Burst.Start", "Burst.Hit", "Burst.Chain"]
TUTORIAL = [f"Punch{i}.{event}" for i in (1, 2, 3) for event in ("Start", "Hit")]
TUTORIAL += ["Dodge.Start", "Dodge.DodgeEnd"] + FINISH
DAMAGE = dict(Punch1=25, Punch2=30, Punch3=45, Pull=30, Burst=55)
GAINS = dict(Punch1=8, Punch2=10, Punch3=14)
STOP = dict(Punch1=.04, Punch2=.05, Punch3=.08, Pull=.05, Burst=.09)


def xy(value):
    x, y = value.strip("()").split(",")
    return float(x), float(y)


def check_round(number, rows, issues):
    retreat_d = 108 + 450
    expected = ["Idle.Reset"] + (TUTORIAL if number == 1 else ["Idle.Mode"] if number == 2 else FINISH)
    if [r["action"] + "." + r["event"] for r in rows] != expected:
        issues.append(f"round {number}: unexpected event sequence")
        return {}
    hits = damage = action_id = 0
    balance, paused, last_t = 50, 0., 0.
    start = 0.
    punches = []
    for row in rows:
        kind, action = row["event"], row["action"]
        t, real, d = (float(row[k]) for k in ("t", "real", "d"))
        player, target = xy(row["p"]), xy(row["target"])

        def near(label, actual, wanted, eps=.00001):
            if not math.isclose(actual, wanted, abs_tol=eps):
                issues.append(f"line {row['line_no']}: {label} {actual} != {wanted:.6f}")

        if not math.isfinite(t) or t < last_t or t > 15.2:
            issues.append(f"line {row['line_no']}: invalid combat clock")
        last_t = t
        near("distance", d, math.dist(player, target), .003)
        # Fixed scripted centreline only. Side steps, detours and recovery have separate checks.
        near("player x", player[0], 0, .002)
        near("target x", target[0], 0, .002)
        near("signed distance", player[1] - target[1], d, .003)
        if action not in ("Pull", "Burst") or (action == "Pull" and kind in ("Start", "PullStart")):
            near("post origin", target[1], -200, .002)
        else:
            near("post landing", target[1], 138 if number == 1 else 130, .002)
        if action == "Pull" or (action == "Burst" and kind == "Start"):
            near("caster y", player[1], 358 if number == 1 else 350, .002)
        # Burst.Hit emits Chain synchronously, before its hit-stop starts elapsing.
        near("real", real, hit_real if kind == "Chain" else t + paused)
        if kind == "Reset":
            near("clock", t, 0)
            near("player", math.dist(player, (0, 350)), 0, .002)
            near("target", math.dist(target, (0, -200)), 0, .002)
        if kind == "Start":
            if action in GAINS or action == "Dodge":
                near("starting distance", d, 130 if action == "Punch1" else 108, .003)
            action_id += 1
            start = t
            balance -= dict(Pull=20, Burst=30).get(action, 0)
            if action == "Pull":
                pull = t
                origin = player
                start_d = d
                near("pull range", d, retreat_d if number == 1 else 550, .003)
            if action == "Burst":
                cast = t
                near("link", cast - arrival, .10)
        if kind in ("PullStart", "Arrive"):
            near("player drift", math.dist(player, origin), 0, .002)
            if kind == "PullStart":
                near("windup", t - pull, .18)
            else:
                arrival = t
                near("arrival", t - pull, .18 + (start_d - 220) / 3200)
                near("stop", d, 220, .002)
                target_y = retreat_d - 200 - 220 if number == 1 else 130
                near("target", math.dist(target, (0, target_y)), 0, .003)
        if kind == "DodgeEnd":
            near("dodge", t - start, .28)
            near("retreat", d, retreat_d, .003)
        if kind == "Hit":
            hits += 1
            damage += DAMAGE[action]
            balance += GAINS.get(action, 0)
            hit_real = real
            paused += STOP[action] * .95
            if action in GAINS:
                near("contact", t - start, [.22, .20, .32][hits - 1])
                near("punch range", d, 108, .003)
                punches.append(dict(action=action, d=d, frame=int(row["frame"])))
            elif action == "Pull":
                near("pull hit", t, arrival)
            else:
                near("burst hit", t - cast, .28)
                near("final range", d, 170, .002)
        if kind == "Chain":
            near("chain", t, cast + .28)
            near("chain range", d, 170, .002)
        # The scripted route never reaches the 100 qi cap.
        near("regen", float(row["regen"]), t * 3, .001)
        near("qi", float(row["qi"]), balance + t * 3, .001)
        for key, wanted in (("hits", hits), ("damage", damage), ("id", action_id)):
            near(key, int(row[key]), wanted, 0)
    report = dict(round=number, hits=hits, damage=damage, end_cm=d,
                  frame=int(row["frame"]), line=row["line_no"])
    if number != 2:
        report.update(arrive_s=round(arrival - pull, 6), cast_s=round(cast - pull, 6),
                      chain_s=round(t - pull, 6), qi=float(row["qi"]))
    if punches:
        report["punches"] = punches
    return report


def inspect(lines, fps):
    issues, steps, rounds = [], [], []
    headers = {}
    last_frame = -1
    for n, line in enumerate(lines, 1):
        match = MARKER.search(line)
        if not match:
            continue
        kind, body = match.groups()
        fields = dict(re.findall(r"(\w+)=([^\s]+)", body))
        if kind in ("Start", "Assets", "Contact", "Result"):
            if kind in headers:
                issues.append(f"line {n}: duplicate M1{kind}")
            headers[kind] = fields
            if kind == "Result" and not body.startswith("PASS "):
                issues.append(f"line {n}: replay did not pass")
            continue
        frame = int(fields["frame"])
        if frame < last_frame or frame >= round(15.2 * fps) or "Result" in headers:
            issues.append(f"line {n}: invalid frame sequence")
        last_frame = frame
        if kind == "Lesson":
            step = int(fields["step"])
            if step in (1, 0) and frame != round((7.6 if step == 1 else 8.) * fps):
                issues.append(f"line {n}: wrong F5/H lesson frame")
            steps.append(step)
            continue
        if fields["event"] == "Mode":
            # F5 at 7.6 consumes its whole tick. H at 8.0 changes guide only.
            if (frame != 8*fps or not math.isclose(float(fields["t"]), .4-1/fps, abs_tol=1e-6)
                    or xy(fields["p"]) != (0., 350.) or xy(fields["target"]) != (0., -200.)):
                issues.append(f"line {n}: mode switch moved the scene or changed timing")
        if fields["event"] == "Reset":
            rounds.append([])
        if not rounds or int(fields["round"]) != len(rounds):
            issues.append(f"line {n}: round mismatch")
            continue
        rounds[-1].append(dict(fields, line_no=n))
    if len(rounds) != 5 or steps != [2, 3, 4, 5, 6, 1, 0]:
        issues.append("expected lesson, mode change and three free rounds")
    config, result = headers.get("Start", {}), headers.get("Result", {})
    contact = headers.get("Contact", {})
    if (contact != {"stop": "108.00", "reach": "82.00"} or config.get("reach") != "82.0"
            or config.get("shoulder") != "100.0"):
        issues.append("expected M1Contact 108/82 and M1Start 82/100")
    if config.get("map") != "L_Training" or config.get("replay") != "1":
        issues.append("missing L_Training replay start")
    if any(result.get(k) != str(v) for k, v in dict(
            tutorial=1, free=3, rounds=5, frames=round(15.2 * fps)).items()):
        issues.append("missing or inconsistent M1Result")
    reports = [check_round(i, rows, issues) for i, rows in enumerate(rounds, 1)]
    chain_frames = [r["frame"] for r in reports if "chain_s" in r]
    if chain_frames != [round(second * fps) for second in (6.2, 9.6, 11.8, 14.)]:
        issues.append(f"unexpected scripted chain frames {chain_frames}")
    assets = headers.get("Assets", {})
    missing = [k for k, count in ASSETS.items() if assets.get(k) != str(count)]
    if not assets:
        issues.append("missing M1Assets")
    return dict(fps=fps, contact=contact, config=config, assets=assets, asset_gaps=missing,
                lessons=steps, rounds=reports, result=result, issues=issues,
                events_ok=not issues, m1_acceptance="pending")


def check_travel(lines, sessions=1):
    """One complete direction set per asset load, including both PIE sessions."""
    expected = ["Assets", "Travel", "Start"] * sessions
    sequence = []
    for line in lines:
        mark = re.search(r"Display: M1(Assets|Travel|Start)\b(.*)", line)
        if mark:
            kind, body = mark.groups()
            sequence.append(kind)
            if kind == "Travel" and body.strip() != "left=1 right=1 back=1":
                raise ValueError(f"invalid M1Travel:{body}")
    if sequence != expected:
        raise ValueError(f"expected M1Assets/M1Travel/M1Start x{sessions}, got {sequence}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--fps", type=int, choices=(30, 60), required=True)
    parser.add_argument("--require-assets", action="store_true", help="also require all M1Assets counts")
    parser.add_argument("--require-travel", action="store_true", help="also require all 3 directional runs")
    args = parser.parse_args()
    raw = args.log.read_bytes()
    lines = raw.decode("utf-8-sig").splitlines()
    report = inspect(lines, args.fps)
    if args.require_travel:
        try:
            check_travel(lines)
        except ValueError as exc:
            report["issues"].append(str(exc))
    report.update(file=args.log.name, sha256=hashlib.sha256(raw).hexdigest())
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(bool(report["issues"] or (args.require_assets and report["asset_gaps"])))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError) as exc:
        print(f"GD-07 replay: {exc}", file=sys.stderr)
        sys.exit(2)
