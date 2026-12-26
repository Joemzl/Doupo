"""Render critical HUD labels in a private copy of the project (UE 5.8 Win64)."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import copy2
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd().resolve()
AUDIT = "Source/Doupo/Private/Training/TrainingAudit.cpp"
INPUTS = ("Source", "Config", "Content/Doupo", "data", "Doupo.uproject")
VIEWS = ((1280, 720), (656, 430), (400, 260), (320, 220))


def require(value, reason):
    if not value:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8").strip()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(project):
    require((ROOT / AUDIT).is_file(), "Start at repository root")
    require(not git("status", "--porcelain", "--", *INPUTS), "Use clean game inputs")
    names = git("ls-files", "-z", "--", *INPUTS).strip("\0").split("\0")
    files = {}
    for name in names:
        src = ROOT / name
        dst = project / name
        require(src.resolve().is_relative_to(ROOT) and dst.resolve().is_relative_to(project),
                "Unexpected path")
        dst.parent.mkdir(parents=True, exist_ok=True)
        with src.open("rb") as stream:
            require(not stream.read(64).startswith(b"version https://git-lfs"), "Missing LFS content " + name)
        copy2(src, dst)
        files[name] = digest(src)
        require(files[name] == digest(dst), name)
    audit = project / AUDIT
    original = audit.read_bytes()
    anchor = b"    const int32 Slot = Frame/Frames;"
    require(original.count(anchor) == 1, "Check current AuditFrame insertion point")
    driver = (HERE / "RangeViews.inl").read_bytes().replace(b"\r\n", b"\n")
    audit.write_bytes(original.replace(anchor, anchor + b"\n" + driver))
    return files, digest(audit), sha256(driver).hexdigest()


def capture(project, engine, width, height):
    output = project / ("View-%dx%d" % (width, height))
    output.mkdir()
    editor = engine / "Binaries/Win64/UnrealEditor-Cmd.exe"
    log = output / "Run.log"
    args = [editor, project / "Doupo.uproject", "-game", "-ForceRes", "-unattended", "-NoSplash",
            "-NoLiveCoding", "-nosound", "-nop4", "-NoRestoreOpenAssets", "-abslog=" + str(log),
            "-M1Replay", "-M1Audit", "-M1RangeViews", "-usefixedtimestep", "-fps=30", "-NoVSync",
            "-RenderOffscreen", "-windowed", "-ResX=" + str(width), "-ResY=" + str(height),
            "-NoScreenMessages", "-ExecCmds=r.VSync 0,t.MaxFPS 0"]
    with (output / "Console.txt").open("wb") as console:
        subprocess.run(args, cwd=project, stdout=console, stderr=subprocess.STDOUT, check=True, timeout=420)
    text = log.read_text(encoding="utf-8-sig", errors="replace")
    require(text.count("M1RangeViews PASS count=78 errors=0") == 1, "Review " + str(log))
    observed = re.findall(r"M1RangeView name=(Range_\w+\.png) cm=(\d+)\.00 locked=([01]) valid=1", text)
    expected = [("Range_%s_%03d.png" % (kind, cm), str(cm), str(i))
                for i, kind in enumerate(("Free", "Lock")) for center in (140, 220, 800)
                for cm in range(center - 6, center + 7)]
    require(observed == expected, "Missing, duplicate or reordered HUD samples")
    captures = project / "Saved/M1/Audit"
    require(len(list(captures.glob("Range_*.png"))) == len(expected), "Frame count")
    images = {}
    for name, _, _ in expected:
        frame = captures / name
        with frame.open("rb") as stream:
            header = stream.read(24)
        require(header.startswith(b"\x89PNG\r\n\x1a\n") and
                struct.unpack(">II", header[16:]) == (width, height), name)
        frame.rename(output / name)
        images[name] = digest(output / name)
    print(output.name, len(images), "images, exit 0", flush=True)
    return dict(log_sha256=digest(log), exit=0, images=images)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=Path("D:/Softwares/Epic Game/UE_5.8/Engine"))
    args = parser.parse_args()
    engine = args.engine.resolve()
    build = engine / "Build/BatchFiles/Build.bat"
    require(build.is_file(), "Missing engine installation")
    project = (ROOT / "Saved/Range" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")).resolve()
    require(project.is_relative_to(ROOT / "Saved"), "Unexpected output path")
    project.mkdir(parents=True)
    print(project, flush=True)
    files, driver, fixture = prepare(project)
    report = dict(commit=git("rev-parse", "HEAD"), files=files, modified_audit_sha256=driver,
                  fixture_sha256=fixture, views={})
    with (project / "Build.txt").open("wb") as console:
        subprocess.run([build, "DoupoEditor", "Win64", "Development",
                        "-Project=" + str(project / "Doupo.uproject"), "-WaitMutex", "-NoHotReloadFromIDE",
                        "-MaxParallelActions=4", "-Log=" + str(project / "UBT.log")],
                       cwd=project, stdout=console, stderr=subprocess.STDOUT, check=True, timeout=900)
    for w, h in VIEWS:
        report["views"]["%dx%d" % (w, h)] = capture(project, engine, w, h)
    for name, sha in files.items():
        require(digest(ROOT / name) == sha, "Game input changed: " + name)
        require(digest(project / name) == (driver if name == AUDIT else sha), "Unexpected copy: " + name)
    (project / "Results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    copy2(HERE / "review.html", project / "review.html")
    print("Open review.html and check the actual labels. Counts only verify the capture.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        sys.exit(str(err))
