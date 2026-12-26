"""Check this review copy offline. Optional argument: local PM-17 evidence directory."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
FILMS = {
    "Training": ("Tour", 60, 1320, 1920, 1080),
    "Practice": ("Practice", 60, 1320, 1280, 720),
    "QA30": ("Standard", 30, 456, 1280, 720),
    "QA60": ("Standard", 60, 912, 1280, 720),
}
IMAGES = "Court QingYi Moonlit Punch Dodge Pull Burst Punch140 Punch141 Editor PIE Success".split()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def check(directory, evidence=None, ranges=None, project=None):
    def read(name):
        return json.loads((directory / (name + ".json")).read_text(encoding="utf-8-sig"))

    report = read("Verification")
    commit = report["commit"]
    runs = report["runs"]
    require(re.fullmatch("[0-9a-f]{40}", commit) and report["built"] and
            report["modified_input_paths"] == 0, "Unverified build")
    require(len(runs) == 27 and sum(row["captures"] for row in runs.values()) == 433, "Run totals")
    require(all(row.get("engine_exit") == 0 for row in runs.values()), "UE process status")
    evidence_cases = [f"hz={hz} reset=50 through=1 dodge=442 pull=8 chain=1/0 buffer=3"
                      for hz in (30, 60, 120)]
    require("Doupo.M1.Boundaries" in runs["Tests-30"]["tests"] and
            runs["Tests-30"]["boundaries"] == evidence_cases, "Boundary checks")
    fists = runs["Audit-60"]["punch_samples"]
    require([(v["from_cm"], v["to_cm"], v["damage"]) for v in fists] ==
            [(127, 108, 25), (140, 108, 25), (168, 136, 0), (169, 137, 0), (141, 109, 0)],
            "Punch distances")
    require(runs["Editor-30"]["pie_sessions"] == 2 and
            runs["Tests-30"]["practice_hz"] == [30, 60, 120], "PIE / practice")
    require(runs["Editor-30"].get("repeat") ==
            {"cycles_per_session": 10, "tutorials": 20, "free_chains": 20, "resets_checked": 80},
            "Repeated PIE checks")
    if evidence:
        require(json.loads((evidence / "Verification.json").read_text(encoding="utf-8-sig")) == report,
                "Evidence batch mismatch")
        for key, row in runs.items():
            require(re.fullmatch("[A-Za-z0-9-]+", key), "Unexpected run name")
            require(digest(evidence / key / (key + ".log")) == row["log_sha256"], key + " log")
            require(digest(evidence / key / "Process.txt") == row["process_sha256"], key + " process")

    images = read("Stills")
    require(images["commit"] == commit and set(images["frames"]) == set(IMAGES), "Still frames")
    for name in IMAGES:
        frame = images["frames"][name]
        require(digest(directory / (name + ".png")) == frame["sha256"], name + " image hash")
        if evidence:
            original = (evidence / frame["source"]).resolve()
            require(original.is_relative_to(evidence.resolve()), name + " source")
            require(digest(original) == frame["original_sha256"], name + " original frame")
        if name != "Editor":
            require(frame["original_sha256"] == frame["sha256"], name + " original PNG")
        with (directory / (name + ".png")).open("rb") as stream:
            header = stream.read(24)
        require(header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR", name + " PNG / LFS")
        w, h = struct.unpack(">II", header[16:])
        require(w >= 320 and h >= 220, name + " size")

    views = read("Views")
    require(views["commit"] == commit and
            views["Court220_source"] == "Audit-60/Audit/M1_02_Free220.png" and
            views["art10_sha256"] == "b26ab2dafe731ec7fbafcaf7178933fd59cf90022c9888334bddae1be08cb2b9" and
            views["A"]["post"] == [1000.72, 558.46] and views["B"]["post"] == [1110.49, 738.61],
            "Camera comparison")
    for key in ("BlockoutA", "BlockoutB", "Court220"):
        require(digest(directory / (key + ".png")) == views["sha256"][key], key + " hash")
    if evidence:
        require(digest(evidence / views["Court220_source"]) == views["sha256"]["Court220"],
                "Raw 220 cm frame")

    panel = directory / "Range"
    labels = read("Range/Results")
    # Git for Windows can check this text file out with CRLF.
    fixture = (panel / "RangeViews.inl").read_bytes().replace(b"\r\n", b"\n")
    require(labels["commit"] == commit and len(labels["files"]) == 104 and
            hashlib.sha256(fixture).hexdigest() == labels["fixture_sha256"], "Label sample build")
    resolutions = {"1280x720", "656x430", "400x260", "320x220"}
    require(set(labels["views"]) == resolutions, "Label sample sizes")
    names = {f"Range_{mode}_{cm}.png" for mode in ("Lock", "Free") for c in (140, 220, 800)
             for cm in range(c - 6, c + 7)}
    for res, view in labels["views"].items():
        require(view["exit"] == 0 and set(view["images"]) == names, "Label samples at " + res)
        if ranges:
            base = ranges / ("View-" + res)
            require(digest(base / "Run.log") == view["log_sha256"], "Label log " + res)
            for file in names:
                require(digest(base / file) == view["images"][file], res + "/" + file)
    for cm in (140, 141, 220, 221, 800, 801):
        file = f"Range_Lock_{cm}.png"
        require(digest(panel / file) == labels["views"]["1280x720"]["images"][file], "HUD " + file)

    if project:
        root = project.resolve()
        require("Doupo.uproject" in labels["files"], "Project descriptor not recorded")
        for path, sha in labels["files"].items():
            source = (root / path).resolve()
            require(source.is_relative_to(root) and
                    (path == "Doupo.uproject" or path.startswith(("Source/", "Config/", "Content/Doupo/", "data/"))),
                    "Unexpected project file")
            require(digest(source) == sha, "Project file changed: " + path)

    for name, expected in FILMS.items():
        row = read(name)
        require(row["commit"] == commit and row["modified_input_paths"] == 0, name + " build")
        require(tuple(row[k] for k in ("route", "fps", "frames", "width", "height")) == expected,
                name + " format")
        video = name + ".mp4"
        require(row["video"] == video and digest(directory / video) == row["sha256"], video + " SHA-256 / LFS")
        chains = [(event["hits"], event["damage"]) for event in row["events"] if event["event"] == "Chain"]
        first = (7, 240) if name == "Practice" else (5, 185)
        require(chains == [first] + [(2, 85)] * (3 if row["route"] == "Standard" else 1), name + " scores")
    return commit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, help="Also verify raw log hashes for this PM-17 batch")
    parser.add_argument("--ranges", type=Path, help="Check the supplementary HUD run logs and 312 raw frames")
    parser.add_argument("--project", type=Path, help="Compare 104 recorded game input files byte for byte")
    args = parser.parse_args()
    try:
        revision = check(HERE, args.evidence, args.ranges, args.project)
    except (OSError, ValueError, KeyError, TypeError, struct.error) as exc:
        parser.error(str(exc))
    print("OK", revision, "4 video hashes, scores, 15 images + 6 HUD samples, 27 runs",
          "+ logs, processes, original frames" if args.evidence else "",
          "+ 312 range images" if args.ranges else "",
          "+ 104 recorded project files" if args.project else "")
