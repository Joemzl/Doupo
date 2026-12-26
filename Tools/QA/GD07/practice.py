"""Independent expectations for the 22 s PM-18 input route, not the showcase Tour."""
import math
import re

import replay


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_markers(lines):
    found = [line.split("LogAutomationController: ", 1)[-1] for line in lines
             if re.search(r"\bM1Practice\b", line)]
    expected = [f"M1Practice hz={hz} arcs=1 break=1 expired=1 recovered=1 resets=1 chains=2"
                for hz in (30, 60, 120)]
    require(sorted(found) == sorted(expected), f"practice markers: {found}")
    limits = [line.split("LogAutomationController: ")[-1] for line in lines if "M1Limits " in line]
    require(limits == ["M1Limits pull=19/20 burst=29/30 cap=100 afterMiss=140.00 missRecovery=4/130"],
            f"expected one complete B7 / miss recovery marker, got {limits}")


def dodge_distance(elapsed):
    """V03 cumulative distance from the post on an unobstructed backwards dodge."""
    u = min(1., max(0., elapsed/.28))
    # Integrated smoothstep at takeoff and touchdown, unit area over 280 ms.
    def integral(x):
        return 2.5*x**4 - 3*x**5 + x**6
    if u < .15:
        progress = u + .072*integral(u/.15)
    elif u < .40:
        progress = 1.48*u - .036
    else:
        progress = 1 - .888*integral((1-u)/.60)
    return 108 + 450*progress


def dodge_samples(samples, fps, locked):
    """M1Dodge is from the standard 4.60 s dodge, not Practice's 9.76 s input."""
    frames = range(round(4.5*fps), round(5.1*fps))
    require([int(row["frame"]) for row in samples] == list(frames), "M1Dodge frame coverage")
    for frame, row in zip(frames, samples):
        elapsed = (frame+1)/fps - 4.6
        require(abs(float(row["d"])-dodge_distance(elapsed)) <= .0051, f"V03 d at {frame}")
        require(row["lock"] == str(int(locked)) and float(row["face"]) == 1., f"stance at {frame}")
        require(0 <= float(row["lag"]) <= 30, f"camera lag at {frame}")
    require(float(samples[-1]["lag"]) < 3, "camera not settled")


def expected(fps):
    """Generate the event/lesson stream from scheduled presses and gameplay clocks."""
    require(fps in (30, 60), "expected 30 or 60 FPS")
    stream = []

    def tick(seconds):
        return math.ceil(seconds*fps-1e-6)

    def lesson(step, frame, clock):
        stream.append(dict(step=step, frame=frame, t=clock))

    for number in (1, 2):
        # Reset consumes the whole input tick at 18.90, the initial spawn does not.
        reset = 0 if number == 1 else tick(18.90)
        origin = 0 if number == 1 else reset+1
        player, target = 350., -200.
        action_id = hits = damage = 0
        qi, regen, previous, paused = 50., 0., 0., 0.

        def cue(event, action, real, frame=None, step=None):
            nonlocal hits, damage, qi, regen, previous, paused, action_id
            clock = real-paused
            if frame is None:
                frame = origin + tick(real)-1
            gain = min(100-qi, 3*(clock-previous))
            qi += gain
            regen += gain
            previous = clock
            if event == "Start":
                action_id += 1
                qi -= {"Pull": 20, "Burst": 30}.get(action, 0)
            if event == "Hit":
                hits += 1
                damage += replay.DAMAGE[action]
                qi = min(100., qi+replay.GAINS.get(action, 0))
            stream.append(dict(round=number, id=action_id, event=event, action=action, t=clock,
                               real=real, p=player, target=target, d=player-target, qi=qi,
                               regen=regen, hits=hits, damage=damage, frame=frame))
            if step is not None:
                remaining = (frame+1-origin)/fps - real
                # Lessons are reported after the frame, even if a hit paused its remainder.
                lesson(step, frame, clock + remaining*(.05 if event in ("Hit", "Chain") else 1))
            if event == "Hit" and action != "Burst":
                paused += .95*replay.STOP[action]
            if event == "Chain":  # Hit and Chain are synchronous.
                paused += .95*replay.STOP["Burst"]

        def start(action, second):
            frame = tick(second)
            real = (frame-origin)/fps
            cue("Start", action, real, frame)
            return real

        def expire(event, deadline, step=None):
            # Break and Interrupted are emitted at the first tick end after expiry.
            end = math.floor(deadline*fps+1e-6)+1
            cue(event, "Idle", end/fps, end-1, step)

        def pull(second, step=None):
            nonlocal target
            begin = start("Pull", second)
            cue("PullStart", "Pull", begin+.18)
            arrival = begin+.18+(player-target-220)/3200
            target = player-220
            cue("Arrive", "Pull", arrival)
            cue("Hit", "Pull", arrival, step=step)
            return arrival

        cue("Reset", "Idle", 0., reset)
        if number == 1:
            # After the mirrored arcs and 240 cm retreat, close from d=490 to d<=140.
            end = tick(4.75)+tick(350/600)
            lesson(2, end-1, end/fps)
            player = -92.
            first = start("Punch1", 5.85)
            cue("Hit", "Punch1", first+.22)
            expire("Break", first+.22+.12+.28+.55+.04*.95)
            for i, (at, windup) in enumerate(((7.60, .22), (8.19, .20), (8.81, .32)), 1):
                action = f"Punch{i}"
                cue("Hit", action, start(action, at)+windup, step=3 if i == 3 else None)
            dodge = start("Dodge", 9.76)
            player += 450
            cue("DodgeEnd", "Dodge", dodge+.28, step=4)
            arrival = pull(10.60, 5)
            expire("Interrupted", arrival+1.+.05*.95, 4)
            player = 560.  # back to the rim, then a left/right pair
            pull(15.95, 5)
        else:
            pull(19.65)
        burst = start("Burst", 16.65 if number == 1 else 20.15)
        player -= 50
        cue("Hit", "Burst", burst+.28)
        cue("Chain", "Burst", burst+.28, step=6 if number == 1 else None)
        if number == 1:
            cue("Mode", "Idle", 18.50, tick(18.50), 0)
    return stream


def inspect(lines, fps):
    """Check the entire ordered trace independently of the automation summary."""
    cmd, = [line.split() for line in lines if "LogInit: Command Line:" in line]
    for flag in ("-M1Replay", "-M1Tour", "-M1Practice", "-usefixedtimestep", f"-fps={fps}"):
        require(cmd.count(flag) == 1, f"missing or repeated {flag}")
    require("-M1Unlocked" not in cmd and len([v for v in cmd if v.startswith("-fps=")]) == 1,
            "Practice must use the locked route and one FPS")
    trace = []
    result = None
    for number, line in enumerate(lines, 1):
        match = re.search(r"Display: M1(Event|Lesson|Result)\b(.*)", line)
        if not match:
            continue
        kind, body = match.groups()
        require(result is None, f"line {number}: data after result")
        fields = re.findall(r"(\w+)=(\S+)", body)
        row = dict(fields)
        require(len(row) == len(fields), f"line {number}: duplicate fields")
        if kind == "Result":
            require(body.startswith(" PASS "), "Practice result not PASS")
            result = row
        else:
            trace.append((number, kind, row))
    require(result and all(result.get(k) == str(v) for k, v in
                           dict(tutorial=1, free=1, rounds=2, frames=22*fps).items()),
            "expected PASS, one tutorial and one free round in 22 seconds")
    model = expected(fps)
    require(len(trace) == len(model), f"Practice records {len(trace)} != {len(model)}")
    for (line, kind, row), want in zip(trace, model):
        label = f"line {line} {kind} {row.get('event', row.get('step'))}"
        require(kind == ("Lesson" if "step" in want else "Event"), label)
        for key, value in want.items():
            raw = row.get(key)
            require(raw is not None, f"{label} missing {key}")
            if key in ("p", "target"):
                x, y = replay.xy(raw)
                # A sub-millimetre lateral offset remains after strafing against the rim.
                rim = want["round"] == 1 and want["id"] >= 7
                ok = abs(x) <= (.1 if rim else .001) and abs(y-value) <= .001
            elif key in ("real", "t", "d", "qi", "regen"):
                eps = .000005 if key in ("real", "t") else .00051
                ok = abs(float(raw)-value) <= eps
            else:
                ok = raw == str(value)
            require(ok, f"{label} {key}={raw}, expected {value}")
    frames = [int(row["frame"]) for _, _, row in trace if row.get("event") == "Chain"]
    return f"Practice {len(trace)} records, 7/240 then 2/85, Chain frames={frames}"
