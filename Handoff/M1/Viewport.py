"""Replay the M1 PIE test via Slate in a new private checkout of the playable inputs.

Run from the repository root. The original game, editor preferences and OS input
are not modified. The generated probe and logs stay under Saved/Viewport/.
"""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from shutil import copy2
import argparse
import json
import re
import subprocess

ROOT = Path.cwd().resolve()
HERE = Path(__file__).resolve().parent
PIE = "Source/Doupo/Private/Training/TrainingPIETests.cpp"
BUILD = "Source/Doupo/Doupo.Build.cs"
LAUNCH = "Tools/M1/Training.ps1"
INPUTS = ("Source", "Config", "Content/Doupo", "data", "Doupo.uproject", LAUNCH)
# A suffix marks just one edge. A tap sends press followed by release.
KEYS = [
    "W+", "W- Tab H", "A+", "A- D+", "D- MiddleMouseButton LeftMouseButton",
    "F5 Two", "One", "Two", "F5", "SpaceBar", "F5", "H Tab W+", "W- LeftMouseButton",
    "LeftMouseButton", "LeftMouseButton", "S+ SpaceBar", "S-", "One", "Two", "",
    "LeftMouseButton+ F5", "LeftMouseButton-",
]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8").strip()


def stage(work):
    require((ROOT / PIE).is_file() and not git("status", "--porcelain", "--", *INPUTS),
            "Run at the project root with clean game inputs")
    original = {}
    for name in git("ls-files", "-z", "--", *INPUTS).rstrip("\0").split("\0"):
        src, dst = ROOT / name, work / name
        require(src.resolve().is_relative_to(ROOT) and dst.resolve().is_relative_to(work), "Invalid path")
        with src.open("rb") as stream:
            require(not stream.read(64).startswith(b"version https://git-lfs"), "Missing LFS object: " + name)
        dst.parent.mkdir(parents=True, exist_ok=True)
        copy2(src, dst)
        original[name] = digest(src)
        require(digest(dst) == original[name], name)
    build = work / BUILD
    body = build.read_bytes()
    require(body.count(b'"SlateCore"') == 1, "Check Slate dependency")
    build.write_bytes(body.replace(b'"SlateCore"', b'"Slate", "SlateCore"'))
    test = work / PIE
    src = test.read_text(encoding="utf-8-sig")
    first = src.index("        auto Key = [PC]")
    last = src.index("        auto Tap =", first)
    src = src[:first] + (HERE / "Viewport.inl").read_text(encoding="utf-8-sig") + "\n" + src[last:]
    src = src.replace('#include "Editor.h"', '#include "Editor.h"\n#include "Widgets/SViewport.h"\n'
                                           '#include "Framework/Application/SlateApplication.h"')
    start = src.index("        case 2:")
    end = src.index("        case 3:", start)
    # Keep the original numbered steps and its Punches == Step - 10 rule intact.
    src = src[:start] + """        case 2:
            if (!S.Camera.Locked || S.Guide.Step!=ELesson::Free) return false;
            Start = S.P;
            Key(EKeys::A,true);
            Step = 20;
            return false;
        case 20:
            if (S.P.X>Start.X-45.) return false;
            Key(EKeys::A,false);
            Start = S.P;
            Key(EKeys::D,true);
            Step = 21;
            return false;
        case 21:
            if (S.P.X<Start.X+45.) return false;
            Key(EKeys::D,false);
            Tap(EKeys::MiddleMouseButton);
            Tap(EKeys::LeftMouseButton);
            Step = 3;
            return false;
""" + src[end:]
    test.write_text(src, encoding="utf-8")
    return original, {name: digest(work / name) for name in (BUILD, PIE)}


def check(log, cycles):
    require(sorted(re.findall(r"Test Completed\. Result=\{Success\}.*Path=\{(Doupo\.M1\.\w+)\}", log))
            == ["Doupo.M1.Editor", "Doupo.M1.PIE"], "Both editor tests must pass")
    rows = re.findall(r"M1Slate session=(\d+) cycle=(\d+) step=(\d+) key=(\w+) "
                      r"down=(\d) handled=(\d) focus=(\d) lit=(\d)", log)
    expected = []
    steps = [0, 1, 2, 20, 21, *range(3, 20)]
    for s in (1, 2):
        for c in range(1, cycles + 1):
            for step, keys in zip(steps, KEYS, strict=True):
                for k in keys.split():
                    for down in ([int(k[-1] == "+")] if k[-1] in "+-" else [1, 0]):
                        expected.append((str(s), str(c), str(step), k.rstrip("+-"), str(down), "1", "1", "1"))
    require(rows == expected and log.count("M1Slate session=") == len(rows), "Unexpected key, focus or mode")
    rounds = [tuple(map(int, row)) for row in re.findall(
        r"M1Cycle session=(\d+) index=(\d+) round=(\d+) resets=(\d+)", log)]
    require(rounds == [(s, c, 4*c+1, 4*c) for s in (1, 2) for c in range(1, cycles+1)], "Resets")
    require(log.count("event=Chain action=Burst") == cycles * 4, "Free or tutorial chain missing")
    return dict(edges=len(rows), presses=dict(Counter(r[3] for r in rows if r[4] == "1")),
                tutorials=cycles*2, free=cycles*2, resets=cycles*8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=Path("D:/Softwares/Epic Game/UE_5.8/Engine"))
    parser.add_argument("--cycles", type=int, choices=range(2, 21), default=3)
    args = parser.parse_args()
    engine = args.engine.resolve()
    require((engine / "Build/BatchFiles/Build.bat").is_file(), "Check --engine")
    work = (ROOT / "Saved/Viewport" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")).resolve()
    require(work.is_relative_to(ROOT / "Saved"), "Unexpected output path")
    work.mkdir(parents=True)
    print(work, flush=True)
    base, changes = stage(work)
    report = dict(commit=git("rev-parse", "HEAD"), base=base, changes=changes,
                  fixture_sha256=digest(HERE / "Viewport.inl"))
    with (work / "Test.txt").open("wb") as output:
        subprocess.run(["pwsh", "-NoProfile", "-File", work / LAUNCH, "-Mode", "Editor", "-Build",
                        "-Engine", engine, "-PIECycles", str(args.cycles)], cwd=work, stdout=output,
                       stderr=subprocess.STDOUT, check=True, timeout=1500)
    require("M1EngineExit mode=Editor code=0" in (work / "Test.txt").read_text(
        encoding="utf-8-sig", errors="replace"), "Engine status")
    log = work / "Saved/M1/Editor-30.log"
    report["log_sha256"] = digest(log)
    report["summary"] = check(log.read_text(encoding="utf-8-sig", errors="replace"), args.cycles)
    for name, sha in base.items():
        require(digest(ROOT / name) == sha and digest(work / name) == changes.get(name, sha), name)
    (work / "Results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(report["summary"])


if __name__ == "__main__":
    main()
