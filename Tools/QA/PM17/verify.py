"""Run M1 against one checkout and keep fresh, shareable evidence next to its private raw logs."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[3]
SAVED = ROOT / "Saved/M1"
ASSETS = "M1Assets environment=1 target=1 skin=1 animations=8 effects=4 line=1 wave=1"
TRAVEL = "M1Travel left=1 right=1 back=1"
STEPS = "Retreat Left Right Blocked ResetBurst Decay Miss Near ResetFist".split()
EFFECTS = ["NS_Qi", "NS_Pull", "NS_Impact", "NS_Punch"]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def inspect_log(text, mode, fps, no_fx=False, pie_cycles=1):
    """Validate runtime markers. The PowerShell entry also checks process, tests and images."""
    require("M1Result FAIL" not in text and "Fatal error:" not in text, "engine failure")
    if mode == "Validation":
        count = re.search(r"Starting to validate (\d+) assets", text)
        require(count and int(count[1]) and "Success - 0 error(s), 0 warning(s)" in text,
                "missing or non-clean DataValidation summary")
        return {"assets_queued": int(count[1]), "errors": 0, "warnings": 0}
    copies = 2 if mode in ("Editor", "Tests") else 1
    require(text.count(TRAVEL) == copies and text.count("M1Travel left=") == copies,
            "expected left, right and back clips in every session")
    result = {"travel": TRAVEL[9:]}
    if mode in ("Tests", "Editor"):
        lights = re.findall(r"M1Lights count=(\d+) highest=(\d+) winners=(\d+)", text)
        require(len(lights) == 1 and lights[0][0] == "3" and lights[0][2] == "1",
                "missing or ambiguous primary directional light")
        result["directional_lights"] = dict(zip(["count", "top_priority", "winners"], map(int, lights[0])))
        require(not re.search(r"Test Completed\. Result=\{(?!Success\}).*?Path=\{Doupo\.", text),
                "failed or skipped Doupo automation")
        tests = re.findall(r"Test Completed\. Result=\{Success\} .*?Path=\{(Doupo\.[^}]+)\}", text)
        sessions = re.findall(r"M1PIE session=(\d+) steps=5 hits=5 damage=185 chains=1\b", text)
        require(tests and sessions == ["1", "2"], "missing tutorial in either PIE session")
        result.update(tests=tests, pie_sessions=len(sessions), steps=5, hits=5, damage=185, chains=1)
        if mode == "Tests":
            required = ["Doupo.Core.CombatRules"] + ["Doupo.M1." + name for name in
                        ("Boundaries", "Editor", "PIE", "Practice", "Prompts", "Recovery", "Training")]
            require(all(tests.count(name) == 1 for name in required), "missing or repeated Doupo test")
            practice = re.findall(r"M1Practice hz=(\d+) arcs=1 break=1 expired=1 recovered=1 resets=1 chains=2\b", text)
            require(practice == ["30", "60", "120"], "incomplete same-round recovery test")
            result["practice_hz"] = list(map(int, practice))
            limits = "pull=19/20 burst=29/30 cap=100 afterMiss=140.00 missRecovery=4/130"
            require(text.count("M1Limits " + limits) == 1, "missing resource or missed-punch recovery evidence")
            result["limits"] = limits
            boundaries = re.findall(r"M1Boundary ([^\r\n]+)", text)
            expected = [f"hz={hz} reset=50 through=1 dodge=442 pull=8 chain=1/0 buffer=3"
                        for hz in (30, 60, 120)]
            require(boundaries == expected, "incomplete GD-07 boundaries")
            result["boundaries"] = boundaries
            sample = re.search(r"M1Recovery rates=30,60,120 samples=(\d+) hits=(\d+) resets=(\d+)", text)
            require(sample and int(sample[1]) >= 36000, "missing recovery stress run")
            result["recovery"] = dict(zip(["samples", "hits", "resets"], map(int, sample.groups())))
            return result
        require("M1Preview visible=1 dirty=0" in text, "missing read-only preview")
        result["preview"] = "visible, clean"
        if pie_cycles > 1:
            observed = re.findall(r"M1Cycle session=(\d+) index=(\d+) round=(\d+) resets=(\d+)\b", text)
            expected = [(str(session), str(i), str(4*i + 1), str(4*i))
                        for session in (1, 2) for i in range(1, pie_cycles + 1)]
            require(observed == expected, "missing, duplicated or out-of-order in-session PIE cycle")
            # Check the raw game events independently of the controller's cycle counters.
            events = re.findall(r"M1Event round=(\d+) id=\d+ event=(Reset|Chain) action=(\w+) [^\r\n]*?"
                                r"hits=(\d+) damage=(\d+) frame=\d+", text)
            sequence = [("1", "Reset", "Idle", "0", "0")]
            for index in range(pie_cycles):
                for number in range(4*index+2, 4*index+6):
                    sequence.append((str(number), "Reset", "Idle", "0", "0"))
                    if number % 2 == 0:
                        result_pair = ("2", "85") if number % 4 else ("5", "185")
                        sequence.append((str(number), "Chain", "Burst", *result_pair))
            require(events == sequence*2, "in-session PIE cycle lacks matching reset or chain events")
            result["repeat"] = {"cycles_per_session": pie_cycles, "tutorials": len(observed),
                                "free_chains": len(observed), "resets_checked": 4 * len(observed)}
    else:
        verdict = re.findall(r"M1Result PASS ([^\r\n]+)", text)
        require(len(verdict) == 1, "expected one passing result")
        result["result"] = verdict[0].split(" wallAvgMs")[0]
    require(text.count("M1Court count=1 level=") == copies, "expected exactly one court per run")
    if not no_fx:
        require(text.count(ASSETS) == copies, "missing M1 runtime assets")
        for effect in EFFECTS:
            require(text.count("M1FX ready=1 name=" + effect) == copies, "missing " + effect)
        result["assets"] = ASSETS[9:]
    if mode == "Audit":
        contacts = re.findall(r"M1Audit case=Punch(\d+) d=([\d.]+) [^\r\n]*?hits=(\d+) damage=(\d+)", text)
        expected = [(127, 108, 1, 25), (140, 108, 1, 25), (168, 136, 0, 0), (169, 137, 0, 0), (141, 109, 0, 0)]
        require(result["result"] == "audit=20" and [tuple(map(float, c)) for c in contacts] == expected,
                "missing or incorrect punch boundary sample")
        result["punch_samples"] = [{"from_cm": int(d), "to_cm": float(end), "damage": int(damage)}
                                   for d, end, _, damage in contacts]
    if mode == "Checks":
        steps = re.findall(r"M1Checks step=(\w+) .*?active=0 errors=0", text)
        require(steps == STEPS, "unexpected residue, check failure or missing case")
        result["checks"] = steps
    if mode in ("Shots", "Hits", "Dodge", "Profile"):
        chains = re.findall(r"M1Event round=(\d+) .*?event=Chain action=Burst .*?hits=(\d+) damage=(\d+) frame=(\d+)", text)
        require([v[:3] for v in chains] == [("1","5","185"), ("3","2","85"), ("4","2","85"), ("5","2","85")],
                "missing or duplicate chain, or unexpected totals")
        require(f"frames={round(15.2*fps)} " in text, "incorrect length")
        result["chain_frames"] = [int(v[-1]) for v in chains]
    if mode == "Profile":
        records = re.findall(r"M1Profile unit=(\w+) n=(\d+) avg=([\d.]+) p95=([\d.]+) p99=([\d.]+) max=([\d.]+) over60=(\d+)", text)
        require(len(records) == 4 and all(int(v[1]) == round(fps * 15.2)-1 for v in records),
                "missing performance samples")
        result["profile_ms"] = {unit: {"n": int(n), "avg": float(avg), "p95": float(p95),
            "p99": float(p99), "max": float(peak), "over_16_67": int(over)}
            for unit, n, avg, p95, p99, peak, over in records}
    return result


def run_case(folder, mode, fps=30, flags=(), *, engine, build=False, tag=None):
    label = tag or f"{mode}-{fps}"
    out = folder / label
    out.mkdir()
    print(label, *flags, flush=True)
    log = out / f"{label}.log"
    if mode == "Validation":
        cmd = [engine / "Binaries/Win64/UnrealEditor-Cmd.exe", ROOT / "Doupo.uproject",
               "-run=DataValidation", "-unattended", "-nullrhi", "-nosound", "-nop4",
               "-NoSplash", "-NoLiveCoding", "-stdout", f"-abslog={log}"]
    else:
        cmd = [shutil.which("pwsh.exe") or "powershell.exe", "-NonInteractive", "-File",
               ROOT / "Tools/M1/Training.ps1", "-Mode", mode, "-Engine", engine, "-FPS", str(fps)]
        if build:
            cmd.append("-Build")
        cmd.extend(flags)
    start = time.time_ns()
    with (out / "Process.txt").open("wb") as progress:
        process = subprocess.run(cmd, cwd=ROOT, stdout=progress, stderr=subprocess.STDOUT, check=True)
    # DataValidation runs UE directly. Other modes run it inside Training.ps1.
    # Check the engine result separately from the wrapper's status.
    if mode == "Validation":
        engine_exit = process.returncode
    else:
        trace = (out / "Process.txt").read_text(encoding="utf-8-sig", errors="replace")
        codes = re.findall(r"M1EngineExit mode=(\w+) code=(-?\d+)", trace)
        require(codes == [(mode, "0")], f"missing or nonzero UE exit code for {label}")
        engine_exit = int(codes[0][1])
    if mode != "Validation":
        shutil.copy2(SAVED / f"{mode}-{fps}.log", log)
    require(log.stat().st_mtime_ns >= start, f"stale log {label}")
    cycles = int(flags[flags.index("-PIECycles") + 1]) if "-PIECycles" in flags else 1
    data = inspect_log(log.read_text(encoding="utf-8-sig", errors="replace"), mode, fps, "-NoFX" in flags, cycles)
    if mode == "Editor":
        images = [SAVED / "Editor.bmp", *(SAVED / "PIE").glob("PIE_*.png")]
    elif mode in ("Checks", "Audit", "Rocks", "Hits", "Dodge", "Shots"):
        sub = "Audit" if mode == "Checks" else "FreeDodge" if mode == "Dodge" and "-Unlocked" in flags else mode
        images = (SAVED / sub).glob("M1_*.png")
    else:
        images = []
    captures = [p for p in images if p.stat().st_mtime_ns >= start]
    if captures:
        images_dir = out / mode
        images_dir.mkdir()
        for p in captures:
            shutil.copy2(p, images_dir / p.name)
    data.update(flags=list(flags), captures=len(captures), engine_exit=engine_exit,
                process_sha256=hashlib.sha256((out / "Process.txt").read_bytes()).hexdigest(),
                log_sha256=hashlib.sha256(log.read_bytes()).hexdigest())
    return label, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true", help="Compile the local editor target first")
    parser.add_argument("--review", action="store_true", help="Include camera, effects, pose and contact images")
    parser.add_argument("--profile", action="store_true", help="Three 1080p passes and one without FX")
    parser.add_argument("--pie-cycles", type=int, default=1, choices=range(1, 21), metavar="1..20",
                        help="Tutorials to complete in EACH rendered PIE session (default 1)")
    parser.add_argument("--engine", type=Path, default=Path("D:/Softwares/Epic Game/UE_5.8/Engine"))
    args = parser.parse_args()
    start = datetime.now(timezone.utc)
    dest = SAVED / "Evidence" / start.strftime("%Y%m%dT%H%M%SZ")
    dest.mkdir(parents=True)
    print(dest, flush=True)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    inputs = ["git", "status", "--porcelain", "--", "Config", "Source", "Content",
              "Doupo.uproject", "data", "Tools/M1", "Tools/QA/PM17"]
    changes = subprocess.check_output(inputs, cwd=ROOT)
    report = {"started": start.isoformat(), "commit": sha, "built": args.build,
              "modified_input_paths": len(changes.splitlines()), "runs": {}}

    def run(mode, fps=30, *flags, tag=None):
        key, record = run_case(dest, mode, fps, flags, engine=args.engine.resolve(),
                               build=args.build and mode == "Tests", tag=tag)
        report["runs"][key] = record

    run("Tests")
    run("Validation")
    run("Editor", 30, "-PIECycles", str(args.pie_cycles))
    for fps in (30, 60):
        run("Shots", fps)
        run("Checks", fps)
    if args.review:
        hd = ("-Width", "1920", "-Height", "1080")
        for tag, w, h in (("FourThree", 1024, 768), ("Wide", 1680, 720), ("Small", 854, 480),
                          ("Docked", 656, 430), ("Tiny", 400, 260)):
            run("Shots", 30, "-Width", str(w), "-Height", str(h), tag=tag)
        run("Shots", 30, "-Clean", *hd, tag="Clean")
        run("Shots", 60, "-Unlocked", tag="Free")
        run("Audit", 60, "-Clean", *hd)
        run("Rocks", 30)
        run("Rocks", 60)
        run("Dodge", 30)
        run("Dodge", 60)
        run("Dodge", 30, "-Unlocked", tag="FreeDodge-30")
        run("Dodge", 60, "-Unlocked", tag="FreeDodge")
        run("Hits", 60)
        run("Hits", 60, "-NoFX", "-Clean", "-NoShake", "-Side", tag="Contact")
    if args.profile:
        for i in range(1, 5):
            run("Profile", 60, "-Width", "1920", "-Height", "1080", *(["-NoFX"] if i == 4 else []),
                tag=f"Profile-{i}" if i < 4 else "Profile-NoFX")
    report["finished"] = datetime.now(timezone.utc).isoformat()
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == sha,
            "checkout changed during verification")
    require(subprocess.check_output(inputs, cwd=ROOT) == changes, "input status changed during verification")
    (dest / "Verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Verified", len(report["runs"]), "runs")


if __name__ == "__main__":
    main()
