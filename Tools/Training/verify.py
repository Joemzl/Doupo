"""Cross-check a single training candidate, never treating fixed FPS as measured FPS."""
from pathlib import Path
import json
import re
import sys

root, build = Path(sys.argv[1]), sys.argv[2]
runs = {}
summary = {}


def require(condition, message):
    if not condition:
        raise ValueError(f"{path.name}: {message}")


for path in sorted(root.glob("*.log")):
    if path.stem == "UBT" or re.fullmatch(r"Build-[0-9a-f]{32}", path.stem):
        continue
    text = path.read_text("utf-8-sig", errors="replace")

    def rows(key):
        for line in re.findall(r"LogTemp: Display: M1" + key + r" (.*)", text):
            yield dict(re.findall(r"(\w+)=([^ ]+)", line))

    def events(name):
        return [e for e in data if e["event"] == name]

    if path.stem in ("Automation", "EnglishCI"):
        require(text.count("Test Completed. Result={Success}") >= 10, "automation")
        require(text.count("M1Cross hz=") == 15 and text.count("M1Lap hz=") == 6, "cross/lap")
        require(text.count("M1Repeat hz=")==15 and text.count("M1Retry hz=")==36, "same-round/reset cases")
        require(text.count("M1Retreat hz=") >= 120 and "M1Seam seed=317 frame=5515" in text, "retreat/seam")
        summary[path.stem] = {"core_condition_failed": text.count("Error: Condition failed")}
        continue

    run, = rows("Run")
    hz, token = int(run["fps"]), run["run"]
    require(run["build"] == build and run["dirty"] == "0" and token not in runs, "run identity")
    require(f"-M1RunId={token}" in text and "M1Result PASS" in text, "launch ID/result")
    runs[token] = path.stem
    motion = path.stem.startswith(("Motion", "Court"))
    size = round(hz * (78 if motion else 15.2))
    samples = list(rows("Sample"))
    require([int(s["frame"]) for s in samples] == list(range(size)), "frame sequence")
    data = list(rows("Event"))
    detail = list(rows("Detail"))
    require([(d["event"], d["frame"]) for d in data] == [(d["event"], d["frame"]) for d in detail], "event order")
    resets = [d["source"] for d in detail if d["event"] == "Reset"]
    timing, = rows("Timing")
    require(int(timing["frames"]) == size and int(timing["intervals"]) == size - 1, "clock coverage")
    wall, = [r for r in rows("Profile") if r["unit"] == "Wall"]
    require(int(wall["n"]) == size - 1, "wall samples")
    if motion:
        checks = list(rows("Motion"))
        require(len(checks) == 39 and all(c["errors"] == "0" for c in checks), "fixtures")
        require(len(events("AirDodgeDenied")) == 1 and resets.count("F5") == 6, "air/reset")
        require(len(events("Blocked")) == 1 and
                events("Blocked")[0]["target"] == "(75.000,-382.006)", "rock")
        require(max(float(s["p"].rstrip(")").split(",")[2]) for s in samples) >= 89.8, "jump apex")
        require(all(abs(float(s["capsuleZ"]) - 90 - float(s["p"].rstrip(")").split(",")[2])) < .001 for s in samples), "capsule")
        for case in rows("Case"):
            if case["case"] in ("C5-Double", "C5-RimRetry"):
                expect = ["1","2"] if case["case"] == "C5-Double" else ["1","3"]
                for kind in ("DodgePush", "DodgePlant"):
                    require([e["id"] for e in events(kind) if e["round"] == case["round"]] == expect, kind)
                if path.stem != "NoFX":
                    actual = [e["id"] for e in rows("FX") if e.get("index") == "5" and e["round"] == case["round"]]
                    require(actual == [v for v in expect for _ in range(2)], "foot FX")
            if case["case"] in ("C5-FreeBack", "C5-LockBack"):
                segment = samples[int(case["first"]):int(case["last"])+1]
                retreat = [s for s in segment if s["action"] == "Dodge"]
                require(retreat and all(float(s["face"].rstrip(")").split(",")[1]) < -.999 for s in retreat), "backward facing")
    else:
        triples = [(e["round"], e["hits"], e["damage"]) for e in events("Chain")]
        require(triples == [("1", "5", "185")] + [(r, "2", "85") for r in "345"], "rounds")
        require(resets == ["entry"] + ["F5"] * 4 and len(events("Mode")) == 1, "H/F5")
        require(len(events("Hit")) == 11, "hit count")
    if path.stem == "NoFX":
        require(not list(rows("FX")) and "effects=0 line=0 wave=0" in text, "NoFX")
    else:
        states = {r["frame"]: r for r in rows("FXState")}
        require(len(states) == size, "FX coverage")
        for e in data:
            state = states[e["frame"]]
            if e["event"] in ("Reset", "Blocked"):
                require(state["mask"] == state["line"] == state["wave"] == "0", "residue")
            if e["event"] == "Mode" and motion:
                require(state["line"] == "1", "H cut travel")
            if e["event"] == "Arrive":
                require(state["line"] == "0", "late line")
        if motion:
            for case in rows("Case"):
                kind = case["case"]
                bits = {"A4-Qi":1,"A4-Arrive":16,"A4-Wave":132,"A4-Step":32,"A4-ResetPull":66}
                first, last = int(case["first"]), int(case["last"])
                if kind in bits:
                    reset, = [int(d["frame"]) for d in detail if d["source"]=="F5" and first<int(d["frame"])<=last]
                    require(int(states[str(reset-1)]["mask"])==bits[kind] and int(states[str(reset)]["active"])==0,kind)
                    if kind!="A4-ResetPull":
                        require(int(states[str(reset+1)]["mask"])==1, "fresh cast "+kind)
                if kind=="B6-BackBurst":
                    require(all(states[str(i)]["mask"]=="0" for i in range(first,last+1)), "miss created FX")
                if kind=="B2-BurstCancel":
                    denied, = [e for e in events("DodgeDenied") if first<=int(e["frame"])<=last]
                    dodge, = [e for e in events("Start") if first<=int(e["frame"])<=last and e["action"]=="Dodge"]
                    i = int(dodge["frame"])
                    require(int(denied["frame"]) < i and states[denied["frame"]]["mask"]=="132" and
                            states[str(i-1)]["mask"]=="132" and states[str(i)]["mask"]=="0" and
                            states[str(i)]["active"]=="0" and states[str(i)]["wave"]=="0", "recovery dodge FX")
                if kind=="C6-Free":
                    land, = [e for e in events("Land") if first<=int(e["frame"])<=last]
                    require(states[land["frame"]]["mask"]=="32", "actual jump landing FX")
                if kind=="B2-RefuseCast":
                    deny=[e for e in events("DodgeDenied") if first<=int(e["frame"])<=last]
                    require(len(deny)==2 and [int(states[e["frame"]]["mask"]) for e in deny]==[1,66], "denial cut active cast")
        if run["nullrhi"] == "0":
            require(text.count("M1FX ready=1") == 6, "Niagara readiness")
            hits = [(fx["frame"], fx["index"]) for fx in rows("FX") if fx.get("index") in ("2","3","4")]
            require(hits == [(e["frame"], {"Pull":"4", "Burst":"2"}.get(e["action"],"3")) for e in events("Hit")], "impact mapping")
    if "M1Audio clips=" in text:
        require("M1Audio clips=13 ambient=1" in text, "audio bed")
        voices = re.findall(r"M1Voices round=\d+ event=Reset voices=0 ambient=1", text)
        require(len(voices)==len(resets),"audio reset count")
        sounds = re.findall(r"M1Audio cue=(Tap|Hook|Strike|Burst|Catch) ", text)
        require(sounds == [{"Punch1":"Tap","Punch2":"Hook","Punch3":"Strike","Burst":"Burst","Pull":"Catch"}[e["action"]] for e in events("Hit")], "audio impact mapping")
    summary[path.stem] = dict(run=token, hz=hz, frames=size, wall=wall, timing=timing,
                              bones=samples[0]["bones"], cases=list(rows("Case")), chains=events("Chain"))
    print(path.stem, token, size, timing["wallFps"])
require({"Automation", "EnglishCI", "Motion-30", "Motion-60", "Replay-30", "Replay-60"} <= summary.keys(), "missing core logs")
(root / "review.json").write_text(json.dumps(dict(build=build, runs=summary), indent=2), encoding="utf-8")
