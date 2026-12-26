"""Read-only GD-07 checklist and UE automation log inspector. Python 3.10+."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
CORE = "Doupo.Core.CombatRules"
MARK = "Test Completed."
COMPLETION = re.compile(r"Test Completed\. Result=\{([^{}]+)\}.*?\bPath=\{([^{}]+)\}")
CASES = [f"{group}{i}" for group, count in (("A", 4), ("B", 8), ("C", 4))
         for i in range(1, count + 1)]


def inspect_log(lines, required, exit_code, *, log_only=False):
    """One invocation per log. Never combine results across sessions."""
    records, problems = [], []
    for number, line in enumerate(lines, 1):
        if MARK not in line:
            continue
        match = COMPLETION.search(line)
        if (not match or line.count(MARK) != 1 or line.count("Result={") != 1
                or line.count("Path={") != 1):
            problems.append(f"line {number}: invalid completion")
            continue
        result, path = match.groups()
        records.append(dict(line=number, path=path, result=result))
        if result != "Success":
            problems.append(f"line {number}: {path} {result}")
    counts = Counter(row["path"] for row in records)
    for path in required:
        if counts[path] != 1:
            problems.append(f"{path}: expected once, got {counts[path]}")
    if exit_code is None and not log_only:
        problems.append("process exit code not supplied")
    elif exit_code not in (None, 0):
        problems.append(f"process exit code {exit_code}")
    return dict(required=required, exit_code=exit_code, tests=records, issues=problems,
                log_ok=not problems, automation_ok=not problems and exit_code == 0, m1_acceptance="pending")


def checklist():
    rows = {}
    for line in (ROOT / "docs/qa/GD-07/README.md").read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| [ABC]\d+ \|", line):
            key, action, expected, evidence = map(str.strip, line.strip("|").split("|"))
            if key in rows or not all((action, expected, evidence)):
                raise ValueError(f"duplicate or incomplete case {key}")
            rows[key] = dict(action=action, expected=expected, evidence=evidence, status="pending")
    if list(rows) != CASES:
        raise ValueError(f"expected A1–A4, B1–B8, C1–C4, got {list(rows)}")
    return rows


def approach(distance, travel):
    """Head-on, unobstructed move toward a stationary post, M1 only."""
    return min(distance, max(108, distance - travel))


def locked_strafe(fps, sign, *, r8=False):
    """Unobstructed TrainingAudit fixture only. Return X, Y, Z and centre distance in cm."""
    if fps not in (30, 60) or sign not in (-1, 1):
        raise ValueError("expected 30/60 Hz and Left=-1 or Right=1")
    radius = 108.
    ticks = fps//2 - fps//5
    step = sign * 600. / fps
    if r8:
        # Old per-frame tangent, deliberately separate from OrbitTarget.
        x, y = 0., radius
        for _ in range(ticks):
            k = step / math.hypot(x, y)
            x, y = x+y*k, y-x*k
        radius = math.hypot(x, y)
    else:
        # Rotate the initial (0, radius) by -arc / radius around the post.
        angle = step * ticks / radius
        x, y = radius*math.sin(angle), radius*math.cos(angle)
    return x, y-200., 0., radius


def reference():
    """Analytic predictions only. GD-06 supplies overrides absent from the shared JSON."""
    data = json.loads((ROOT / "data/combat_params.json").read_text(encoding="utf-8-sig"))
    if (data["version"], data["scale_unit"]) != ("0.1.0", "meters"):
        raise ValueError("review version and units before updating GD-07")
    p, skills = data["player"], data["skills"]
    punches = skills["basic_combo"]
    pull, blow = skills["skill_1_xizhang"], skills["skill_2_bajibeng"]
    # M1-specific reach and braking. Never push an already close pawn outward.
    minimum, reach = 108, 82
    first = [127, 130, 140, 141, 168, 169]
    ends = [approach(d, 32) for d in first]
    distance, after = 130, []
    for lunge in (32, 26, 42):
        distance = approach(distance, lunge)
        after.append(distance)
    stop = round(100 * pull["stop_distance_m"], 6)
    cost = pull["douqi_cost"] + blow["douqi_cost"]
    damage = round(p["base_atk"] * (pull["normal"]["atk_mult"] + blow["normal"]["atk_mult"]), 6)

    def timing(start):
        travel = start - stop
        arrival = pull["windup_sec"] + travel / (100 * pull["dash_speed_mps"])
        cast = arrival + pull["active_sec"]
        hit = cast + blow["windup_sec"]
        return {k: round(v, 6) for k, v in dict(
            start_cm=start, pull_cm=travel, arrival_s=arrival, cast_s=cast, hit_s=hit,
            cast_real_s=cast + pull["normal"]["hitstop_sec"] * (1 - .05),
            final_cm=max(minimum, stop - 100 * blow["lunge_m"])).items()}

    free = timing(350 - (-200))
    return dict(
        strafe_xyzd_cm={side: locked_strafe(30, sign)
                        for side, sign in (("Left", -1), ("Right", 1))},
        after_punch_cm=after, first_start_cm=first, first_end_cm=ends,
        first_hits=[end <= reach + 26 for end in ends], hard_contact_cm=100*p["radius_m"] + 26,
        chain_s=[round(a["windup_sec"] + a["active_sec"] +
                       p["combo_chain_recovery_ratio"] * a["recovery_sec"], 6) for a in punches],
        free=free, tutorial=timing(distance + 100 * p["dodge"]["distance_m"]),
        last_cast_after_arrival_s=round(pull["active_sec"] + pull["recovery_sec"] + .55, 6),
        free_damage=damage, tutorial_damage=damage + sum(
            p["base_atk"] * a["atk_mult"] for a in punches),
        punch_gain=sum(a["douqi_gain"] for a in punches), skill_cost=cost,
        free_qi_at_hit=round(p["douqi_init_after_altar"] - cost +
                             free["hit_s"] * p["douqi_regen_per_sec"], 6),
        pull_limit_cm=100 * pull["range_m"], pull_half_angle=pull["aim_half_angle_deg"],
        cooldown_s=[pull["cooldown_sec"], blow["cooldown_sec"]])


def edge_matrix():
    """Single action snapshots, evaluated at the decision instant before regeneration."""
    skills = json.loads((ROOT / "data/combat_params.json").read_text(encoding="utf-8-sig"))["skills"]
    attempts = []
    for key, skill in (("1", skills["skill_1_xizhang"]), ("2", skills["skill_2_bajibeng"])):
        cost = skill["douqi_cost"]
        for qi, cooldown in ((cost - 1, 0), (cost, 0), (50, 1)):
            blocked = "cooldown" if cooldown else "low_qi" if qi < cost else None
            attempts.append(dict(key=key, qi_before=qi, cd_before=cooldown,
                                 outcome=blocked or "cast_miss",
                                 qi_after=qi if blocked else qi - cost,
                                 cd_after=cooldown if blocked else skill["cooldown_sec"],
                                 hits=0))
    # The window is anchored to arrival, not key-down. Once cast, late impact is legal.
    links = []
    windup = skills["skill_2_bajibeng"]["windup_sec"]
    for label, pulled, interrupted, cast, hit in (
        ("earliest", True, False, .10, True),
        ("inclusive", True, False, 1., True),
        ("expired", True, False, 1.01, True),
        ("near_only", False, False, .10, True),
        ("dodge_break", True, True, .60, True),
        ("miss", True, False, .10, False),
    ):
        eligible = pulled and not interrupted and .10 <= cast <= 1.
        links.append(dict(case=label, pulled=pulled, interrupted=interrupted, cast_s=cast,
                          resolved_s=round(cast + windup, 6), blow_hit=hit, combo=eligible and hit))
    return dict(
        B3=[dict(d_cm=d, outcome="near" if d <= 220 else "pull" if d <= 800 else "miss",
                 travel_cm=d-220 if 220 < d <= 800 else 0) for d in (108, 220, 221, 800, 801)],
        B7=attempts, B5_B6=links,
        A4=dict(modes=["tutorial", "free"],
                during=["pull", "hitstop", "blow_windup", "dodge", "at_old_post"],
                simultaneous=["F5", "F5+H", "F5+Space", "F5+2", "F5+held_LMB"],
                after=dict(keep_mode=True, tutorial_step_if_active=1, qi=50, hits=0,
                           damage=0, cooldowns_s=[0, 0, 0], buffer=None, target_count=1,
                           player_xy=[0, 350], target_xy=[0, -200], locked=False,
                           time_scale=1, pending_impacts=0, fx=0, require_attack_release=True)))


def reference_lag(fps, rate=14, speed=600):
    """Post-move exponential follow, cm behind a constant-speed target after 2 s."""
    offset = 0
    for _ in range(2 * fps):
        offset = (offset + speed / fps) * math.exp(-rate / fps)
    return round(offset, 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("matrix", help="GD-06 expectations, no UE results")
    log = sub.add_parser("log", help="one Tools/VerifyClient.ps1 style UTF-8 stdout log")
    log.add_argument("file", type=Path)
    log.add_argument("--exit-code", type=int, help="observed process exit status")
    log.add_argument("--require", action="append", help="exact test path, default Doupo.Core.CombatRules")
    args = parser.parse_args()
    if args.mode == "matrix":
        report = dict(scope="reference_only", cases=checklist(), predictions=reference(),
                      edges=edge_matrix(),
                      follow_lag_cm={fps: reference_lag(fps) for fps in (30, 60, 144)})
    else:
        with args.file.open(encoding="utf-8-sig") as stream:
            report = inspect_log(stream, args.require or [CORE], args.exit_code)
        report["file"] = str(args.file)
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if report.get("issues") else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError, TypeError, ZeroDivisionError) as exc:
        print(f"GD-07: {exc}", file=sys.stderr)
        sys.exit(2)
