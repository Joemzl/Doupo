"""Offline GD-08 checks against ANIM-03 3ba88dd tables. No import of sibling code."""
import csv
import json
from math import ceil, isclose
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[3]
D = .28
H = D/17
V = 450/(.185-H/2)


def jump(t):
    x = max(0., min(t/.55,1.))
    return 360*x*(1-x)


def dodge(t):
    # Integral of the two cubic ramps; use complement on the braking segment.
    if t <= H:
        return 0.,0.
    if t >= D:
        return 450.,0.
    if .09 <= t <= .18:
        return V*(t-(.09+H)/2),V
    braking = t>.18
    dt, span = (D-t,.10) if braking else (t-H,.09-H)
    u = dt/span
    segment = V*dt*u*u*(1-u/2)
    return (450-segment if braking else segment),V*u*u*(3-2*u)


def check_table(path, hz):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows)==ceil(.55*hz)+1
    last = 0.
    total = 0.
    for index,row in enumerate(rows):
        t = index/hz
        d,v = dodge(t)
        expect = dict(tick=index,t_s=t,dodge_cm=d,delta_cm=d-last,speed_cm_s=v,
                      jump_z_cm=jump(t),invulnerable=int(t<.25),perfect=int(t<.20))
        for k,expected in expect.items():
            tol = {"t_s":5.1e-8,"speed_cm_s":5.1e-5}.get(k,5.1e-6)
            assert isclose(float(row[k]),expected,abs_tol=tol,rel_tol=0),(hz,index,k,expected,row[k])
        assert row["phase"] == ("push" if t<=3*H else "flight" if t<14*H else "plant" if t<D else "exit")
        total += float(row["delta_cm"])
        last = d
    assert abs(total-450)<.0001 and last==450.
    return len(rows)


def contact(foot_z, lower, upper):
    if lower is None or upper is None:
        return None
    if lower>upper:
        raise ValueError("reversed bounds")
    return foot_z+lower<=160 and foot_z+upper>=0


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("checks require assertions")
    folder = Path(sys.argv[1])
    counts = {hz:check_table(folder/f"path{hz}.csv",hz) for hz in (30,60,120)}
    punches = [max(66,d-32)-26 for d in (127,140,168,169)]
    assert punches == [69,82,110,111]
    assert jump(.275)==90 and jump(.55)==0
    samples = []
    for t in (.055,.28,.35):
        z = jump(t+.22)
        edge = 160-z
        assert contact(z,edge,edge+5) and not contact(z,edge+.001,edge+5)
        assert contact(z,-z-5,-z) and not contact(z,-z-5,-z-.001)
        assert contact(z,None,None) is None
        samples.append(dict(start_s=t,event_s=round(t+.22,6),foot_z_cm=round(z,6),
                            max_lower_edge_cm=round(edge,6)))
    report = dict(source="ANIM-03 3ba88dd, proposed curve only",table_rows=counts,
                  back_remaining_cm=[round(450-dodge(t)[0],6) for t in (14*H,15*H)],
                  target_surface_cm=punches,jump_punch_thresholds=samples)
    print(json.dumps(report,indent=2))
    output = BASE/"Saved/TA10/timing.json"
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
