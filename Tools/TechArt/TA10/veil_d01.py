"""Check two pre-recorded hold traces. No benchmark or gameplay change."""
from pathlib import Path
from hashlib import sha256
import json,re
base=Path(__file__).resolve().parents[3]
cl=base.parent/"CL-12/Saved/CL12"
manifest=base.parent/"ENV-03/Handoff/ENV03/UE08/Moonlit.sha256"
prefix="Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/"
pins={row.split()[1]:row.split()[0] for row in manifest.read_text().splitlines()}
assert len(pins)==35 and all(n.startswith(prefix) for n in pins)
extra=prefix+"M_TrainingTarget_Veil.uasset"
pins[extra]="c91c3ae45d3615a058f7c0463458d4ef4b66fac0f0da6ef5b6b2c8f4db8f9433"
assert set(pins)=={prefix+p.name for p in (cl/"UE08"/prefix).glob("*.uasset")}|{prefix+p.name for p in (cl/"UE08"/prefix).glob("*.umap")}
for n,h in pins.items():assert sha256((cl/"UE08"/n).read_bytes()).hexdigest()==h
report={"target":{k:v for k,v in pins.items() if "TrainingTarget" in k}}
for f,hz in (("Hold60",60),("HoldN30",30)):
    folder=cl/"VeilD01"
    src=(folder/(f+".log")).read_bytes()
    text=src.decode("utf8",errors="replace")
    proof=(folder/(f+".txt")).read_text(encoding="utf8",errors="replace")
    assert "variant=D sha256="+pins[extra].upper() in proof
    run=re.search(r"M1VeilProof run=(\w+)",proof)[1]
    assert "M1VeilMaterial run="+run+" trial=1" in text
    assert "M1VeilWarm run="+run+" restored=1" in text
    seq=[(int(i),int(reset),float(a),int(s)) for i,reset,a,s in re.findall(r"M1Veil frame=(\d+) round=\d+ reset=(\d+) blocked=\d+ duration=[.\d]+ alpha=([.\d]+) solid=(\d+)",text)]
    assert [i for i,reset,_,_ in seq if not reset]==list(range(66*hz))
    assert sum(reset for i,reset,a,s in seq)==12
    assert all(0<=a<=1 and (a==0)==bool(s) and (not reset or s) for i,reset,a,s in seq)
    assert seq[-1][-1] and max(a for i,reset,a,s in seq)==1
    report[f]=dict(run=run,sha=sha256(src).hexdigest(),frames=66*hz,resets=12,nonopaque=sum(1-s for i,reset,a,s in seq),restore=sum(a[-1]<b[-1] for a,b in zip(seq,seq[1:])))
print(report)
(base/"Saved/TA10/VeilD01.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
