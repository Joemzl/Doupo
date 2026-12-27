"""Blender, offline. Reconstruct prototype contact probes from cold UE pose data."""
import json
import math
from pathlib import Path
import runpy

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
batch = runpy.run_path(str(HERE/"batch.py"))
folder = batch["OUT"]
clock = runpy.run_path(str(HERE/"timing.py"))
D = .28
H = D/17
AXES = {"DodgeBack":(-1,0,0),"Dodge":(1,0,0),"DodgeLeft":(0,-1,0),"DodgeRight":(0,1,0)}


def read(name):
    return json.loads((folder/(name+".json")).read_text(encoding="utf8"))


def transform(row):
    return Matrix.LocRotScale(Vector(row[:3]),Quaternion(row[3:]),None)


def pose(data,clip,sec):
    rows = data["A_QY_"+clip]
    t = min(rows,key=lambda k:abs(float(k)-sec))
    assert abs(float(t)-sec)<1e-7,(clip,sec)
    return {k:transform(v) for k,v in rows[t].items()}


def ue(v):
    return Vector((-100*v.y,-100*v.x,100*v.z))


def probes():
    if batch["FIT"]:
        return {name:[(ue(Vector(p)),ue(Vector(delta)),w) for p,delta,w in group]
                for name,group in read("fit_points").items()}
    # Use the same bind coordinates and linear skin weights as the staged FBX.
    assert batch["digest"](batch["model"])==ref["inputs"][batch["model"].name]
    assert batch["script_id"](batch["exporter"])=="fba4e889fdf1586b3bc612c46e3b7b89a9118daf4a630c17a281ea32744b0f92"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig = runpy.run_path(str(HERE/"trial.py"))["load_rig"]()
    assemble = runpy.run_path(str(batch["exporter"]))["assemble"]
    assemble.__globals__["OUT"] = folder
    mesh,info = assemble(batch["model"],rig)
    assert info["vertices"]==ref["vertices"] and info["morphs"]==ref["morphs"]
    sets = {}
    for name,(bone,lo,hi) in read("parts").items():
        if name.startswith("Sole_"):
            tag = "sole_"+bone[-1]
        elif bone.startswith("hand_") and not name.startswith("Ring"):
            tag = bone
        else:
            continue
        target = mesh.data.shape_keys.key_blocks["Fist_"+tag[-1].upper()]
        for i in range(lo,hi):
            vertex = mesh.data.vertices[i]
            w = {mesh.vertex_groups[g.group].name:g.weight for g in vertex.groups}
            sets.setdefault(tag,[]).append((ue(vertex.co),ue(target.data[i].co-vertex.co),w))
    assert all(sets.get(prefix+side) for prefix in ("sole_","hand_") for side in "rl")
    return sets


def skin(name,pose,w=0):
    matrices = {k:m @ inverse[k] for k,m in pose.items()}
    return [sum(((matrices[k] @ (v+delta*w))*weight for k,weight in groups.items()),Vector())
            for v,delta,groups in points[name]]


def support(data,clip,hz):
    axis = Vector(AXES[clip])
    lead = "r" if clip in ("DodgeBack","DodgeRight") else "l"
    both = [14*H,15*H,D]
    ticks = {i/hz for i in range(math.ceil(D*hz))} | set(both+[0,2*H,3*H])
    if hz==240:
        ticks.update(i*H for i in range(18))
    records = []
    for t in sorted(ticks):
        p = pose(data,clip,t)
        shift = axis*clock["dodge"](t)[0]
        for side in "rl":
            sole = [v+shift for v in skin("sole_"+side,p)]
            ankle = p["foot_"+side].translation+shift
            toe = p["ball_"+side].translation+shift
            records.append((t,side,ankle,toe,sole,min(v.z for v in sole)))
    result = {}
    for side in "rl":
        for phase in ("push","brake"):
            start,end = ((0,H*(2 if side==lead else 3)) if phase=="push" else
                         (H*(14 if side==lead else 15),D))
            window = [r for r in records if r[1]==side and start-1e-8<=r[0]<=end+1e-8]
            _,_,ankle,toe,sole,z = window[0]
            floor = [i for i,v in enumerate(sole) if v.z<=z+.2]
            # Track the same low material points, not a changing nearest point.
            slip = [(max((r[4][i]-sole[i]).xy.length for i in floor),r[0]) for r in window]
            result[phase+"_"+side] = dict(samples=len(window),anchor_s=start,
                peak_ankle_cm=max((r[2]-ankle).xy.length for r in window),
                peak_ball_cm=max((r[3]-toe).xy.length for r in window),
                peak_sole_cm=max(slip)[0],worst_s=max(slip)[1],final_sole_cm=slip[-1][0],
                z_range_cm=[min(r[5] for r in window),max(r[5] for r in window)])
    return result


def dodge_trace(data,clip):
    # UE component +X forward. In the user's test facing world -Y the back axis becomes +Y.
    axis = Vector(AXES[clip])
    result = []
    for t in sorted(float(k) for k in data["A_QY_"+clip]):
        p = pose(data,clip,t)
        travel = clock["dodge"](t)[0]
        chest = (p["spine_02"] @ inverse["spine_02"]).to_3x3() @ Vector((1,0,0))
        result.append(dict(t=t,travel_cm=travel,chest_dot=chest.x,
            ankle_r_cm=list(p["foot_r"].translation+axis*travel),
            ankle_l_cm=list(p["foot_l"].translation+axis*travel)))
    assert min(r["chest_dot"] for r in result)>0
    return dict(min_chest_dot=min(r["chest_dot"] for r in result),
                snapshots=[r for r in result if r["t"] in (0.,round(14*H,9),.2375,round(15*H,9),D)])


def upper_body(lower,upper):
    # At the contact samples the shoulder mask is at full weight.
    join = lower["pelvis"] @ upper["pelvis"].inverted()
    return {k:(join @ upper[k] if k.startswith(("spine_","clavicle_","upperarm_","lowerarm_","hand_"))
               or k in ("neck","head") else v) for k,v in lower.items()}


def contact(data,source):
    clip = source["clip"]
    hit = ref["clips"]["A_QY_"+clip]["contact"]
    t = hit+source["start"]
    assert abs(t-source["clock"])<1e-6
    p = pose(data,clip,hit)
    air = clip.startswith("Air")
    if air:
        base = pose(data,"Jump",t) if t<.55 else pose(data,"Land",t-.55)
        p = upper_body(base,p)
    side = "l" if clip.endswith(("Punch1","Punch3")) else "r"
    hand = "hand_"+side
    closed = 0 if clip.endswith("Pull") else 1
    wrist = p[hand].translation
    pts = skin(hand,p,closed)
    reach = max(v.x for v in pts)
    face = [v for v in pts if v.x>=reach-2]
    lo,hi = min(v.z for v in face),max(v.z for v in face)
    z = clock["jump"](t) if air else 0.
    if not batch["FIT"]:
        assert max(abs(reach-source["forward"]),abs(lo-source["lower"]),abs(hi-source["upper"]))<1.,clip
    center = Vector((reach,sum(v.y for v in face)/len(face),(lo+hi)/2))
    return dict(clip=clip,start_s=source["start"],event_s=t,hand=hand,fist=closed,
                wrist_cm=list(wrist),face_cm=list(center),offset_component_cm=list(center-wrist),
                relative_z_cm=[lo,hi],world_lower_cm=lo+z,
                height_ok=clock["contact"](z,lo,hi) if "Punch" in clip else None)


def gap(a,b):
    return max((a[k].translation-b[k].translation).length for k in a)


def angle(a,b):
    def difference(k):
        x,y = a[k].to_quaternion(),b[k].to_quaternion()
        d,s = (x-y).magnitude,(x+y).magnitude
        return math.degrees(4*math.atan2(min(d,s),max(d,s)))
    return max(difference(k) for k in a)


def run_check(data):
    result = {}
    for label,axis in [("Run",(1,0)),("RunLeft",(0,-1)),("RunRight",(0,1)),("RunBack",(-1,0))]:
        first = "l" if label in ("Run","RunLeft") else "r"
        windows = [(first,0,2),("r" if first=="l" else "l",0,6),("l",24,36),("r",60,72),
                   ("l",96,108),("r",132,144),("l",144,156)]
        anchors = {}
        worst = 0.
        low = math.inf
        for i in range(157):
            if i<24:
                p = pose(data,label+"Start",i/120)
            elif i<132:
                p = pose(data,label,((i+12)%72)/120)
            else:
                p = pose(data,label+"Stop",(i-132)/120)
            for side in "rl":
                low = min(low,min(v.z for v in skin("sole_"+side,p)))
            for side,a,b in windows:
                if a<=i<=b:
                    ankle = p["foot_"+side].translation.xy+Vector(axis)*(5*min(i,132))
                    worst = max(worst,(ankle-anchors.setdefault((side,a),ankle)).length)
        result[label] = dict(max_stance_cm=worst,low_cm=low)
    return result


def check_c(data):
    guard = []
    for t in (.26,.266667,.267,.270,.275,.279,.28,.281,.283,.283333,.285,.29):
        p = pose(data,"DodgeBack",t) if t<=D else pose(data,"DodgeBackSettle",t-D)
        hand = p["hand_r"]
        guard.append(dict(t=t,wrist_cm=list(hand.translation),elbow_cm=list(p["lowerarm_r"].translation),
                          hand_axis=list((hand@inverse["hand_r"]).to_3x3() @ Vector((1,0,0)))))
    jump = []
    for i in range(4):
        p = pose(data,"Jump",i/60)
        hip,knee,ankle = [p[k+"_r"].translation for k in ("thigh","calf","foot")]
        jump.append(math.degrees((knee-hip).angle(ankle-knee)))
    return dict(running=run_check(data),right_knee_jump_deg=jump,guard=guard,
                step_267_283_cm=math.dist(guard[2]["wrist_cm"],guard[8]["wrist_cm"]))


def interrupt(data):
    p = pose(data,"DodgeBack",.28)
    b = pose(data,"DodgeBackSettle",0)
    a = pose(data,"DodgeBack",16/60)
    c = pose(data,"DodgeBackSettle",17/60-.28)
    def delta(m,n):
        return (m["hand_r"].translation-n["hand_r"].translation).length
    result = dict(wrist_seam_cm=delta(p,b),frame_16_17_cm=delta(a,c),shoe_cm={},pull={})
    for t in (.033,.05,.054166667,.058333333,.133,.235):
        q = pose(data,"DodgeBack",t)
        result["shoe_cm"][str(t)] = [min(x.z for x in skin("sole_"+s,q)) for s in "rl"]
    for t in (0,.003333,.020,.045,.105,.12,.136667,.18):
        q = pose(data,"Pull",t)
        u = min(1,t/.105)
        w = u*u*(3-2*u)
        result["pull"][str(t)] = dict(alpha=w,unblended_hand_gap_cm=delta(p,q),
                                      target_r_cm=list(q["hand_r"].translation))
    return result


def seams(data):
    result = {}
    for a,t,b,v in [("Jump",.55,"Land",0),("RunStart",.2,"Run",.3),
                    ("Run",0,"RunStop",0),("Land",.2,"DodgeBack",0)]:
        p,q = pose(data,a,t),pose(data,b,v)
        result[a+"_"+b] = dict(cm=gap(p,q),degrees=angle(p,q))
    for name in ("Idle","Run","RunLeft","RunRight","RunBack"):
        p,q = pose(data,name,0),pose(data,name,ref["clips"]["A_QY_"+name]["seconds"])
        result[name] = dict(cm=gap(p,q),degrees=angle(p,q))
    if ref["take"].startswith("C"):
        for k in ("Run","RunLeft","RunRight","RunBack"):
            for a,t,b,v in [("Idle",0,k+"Start",0),(k+"Start",.2,k,.3),
                            (k,0,k+"Stop",0),(k+"Stop",.2,"Idle",0)]:
                p,q = pose(data,a,t),pose(data,b,v)
                result[a+"_"+b] = dict(cm=gap(p,q),degrees=angle(p,q))
    return result


def crossing(data):
    result = []
    event = .35 + ref["clips"]["A_QY_AirPunch1"]["contact"]
    for hz in (30,60):
        age = 0.
        events = []
        for i in range(math.ceil(.60*hz)):
            a,b = i/hz,(i+1)/hz
            cuts = sorted({a,b,*[v for v in (.35,.55) if a<v<b]})
            for start,end in zip(cuts,cuts[1:]):
                if start < .35:
                    continue
                hit = event-.35
                if age<hit<=age+end-start:
                    events.append(start+hit-age)
                age += end-start
        assert len(events)==1 and abs(events[0]-.57)<1e-6
    for t in (.549,.55,.551,.57):
        base = pose(data,"Jump",t) if t<.55 else pose(data,"Land",t-.55)
        p = upper_body(base,pose(data,"AirPunch1",t-.35))
        result.append(dict(t=t,age=t-.35,hand_cm=list(p["hand_l"].translation),hit=abs(t-event)<1e-8))
    assert sum(r["hit"] for r in result)==1
    return result


def back_profile(data):
    """Keep the stance target and the measured plant position as distinct anchors."""
    frames = []
    for clip,offset in (("DodgeBack",0.),("DodgeBackSettle",D)):
        if "A_QY_"+clip not in data:
            continue
        for local in sorted(float(k) for k in data["A_QY_"+clip]):
            p = pose(data,clip,local)
            t = local+offset
            shift = Vector((-clock["dodge"](t)[0],0,0))
            frame = dict(t=t,clip=clip,pelvis_cm=p["pelvis"].translation.z)
            for side in "rl":
                ankle = p["foot_"+side].translation+shift
                lead = side=="r"
                pushing = t<=(2 if lead else 3)*H+1e-8
                braking = t>=(14 if lead else 15)*H-1e-8
                target = Vector((-13.,16.9) if lead else (12.6,-16.9))
                if braking:
                    target.x -= 450
                sole = [v+shift for v in skin("sole_"+side,p)]
                frame[side] = dict(z=min(v.z for v in sole),sole=sole,
                    stance=(ankle.xy-target).length if pushing or braking else None)
            frames.append(frame)
    moments = (.2,13/60,.225,14*H,14/60,.2375,15*H,.28)
    clearances = []
    for t in moments:
        row = min(frames,key=lambda r:abs(r["t"]-t))
        assert abs(row["t"]-t)<1e-7
        clearances.append(dict(t=t,right_cm=row["r"]["z"],left_cm=row["l"]["z"]))
    result = dict(clearance=clearances,lowest_cm=min(r[k]["z"] for r in frames for k in "rl"),
                  pelvis_low_cm=min(r["pelvis_cm"] for r in frames))
    for side in "rl":
        valid = [r for r in frames if r[side]["stance"] is not None]
        peak = max(valid,key=lambda r:r[side]["stance"])
        result[side] = dict(peak_stance_cm=peak[side]["stance"],t=peak["t"])
        for hz in (30,60,240):
            selected = [r for r in frames if r["clip"]=="DodgeBackSettle" and
                        (abs(r["t"]*hz-round(r["t"]*hz))<1e-6 or
                         abs(r["t"]-D)<1e-7 or abs(r["t"]-.48)<1e-7)]
            if not selected:
                continue
            foot = selected[0][side]
            indices = [i for i,v in enumerate(foot["sole"]) if v.z<=foot["z"]+.2]
            result[side]["settle_"+str(hz)] = dict(samples=len(selected),
                low_cm=min(r[side]["z"] for r in selected),
                high_cm=max(r[side]["z"] for r in selected),
                max_sole_cm=max((r[side]["sole"][i]-foot["sole"][i]).xy.length
                                for r in selected for i in indices))
    if "A_QY_DodgeBackSettle" in data:
        a,b,c,d = (pose(data,k,t) for k,t in (("DodgeBack",D),("DodgeBackSettle",0),
                                                ("DodgeBackSettle",.2),("Idle",0)))
        result["seams"] = dict(back_settle_cm=gap(a,b),back_settle_deg=angle(a,b),
                               settle_idle_cm=gap(c,d),settle_idle_deg=angle(c,d))
        if ref["take"]=="C2B":
            assert gap(a,b)>.5 or angle(a,b)>1, "B mismatch no longer reproducible"
        else:
            assert gap(a,b)<.5 and angle(a,b)<1
        assert abs(ref["clips"]["A_QY_DodgeBackSettle"]["seconds"]-.20)<1e-6
        assert abs(ref["clips"]["A_QY_DodgeBack"]["seconds"]-D)<1e-6
    return result


def rounded(v):
    if isinstance(v,dict):
        return {k:rounded(n) for k,n in v.items()}
    if isinstance(v,list):
        return [rounded(n) for n in v]
    return round(v,7) if isinstance(v,float) else v


if __name__=="__main__":
    assert __debug__
    ref = read("reference")
    check = read("reload")
    assert read("import")["packages"]==check["packages"]
    count = batch["EXPECTED"]
    assert len(check["packages"])==count+(7 if batch["FIT"] else 2)
    for name,h in check["packages"].items():
        assert batch["digest"](folder/"Content"/ref.get("destination","TA10")/(name+".uasset"))==h
    points = probes()
    raw,packed = read("raw"),read("compressed")
    assert raw["rest"]==packed["rest"]
    inverse = {k:transform(v).inverted() for k,v in packed["rest"].items()}
    report = {k:check[k] for k in ("engine","height_cm","base_cm","bones","morphs","rest_cm","inputs")}
    report.update(protocol="QY_01 TA10_v01",prototype="709ebc1 v04, diagnostic only",
                  source="ANIM-03 9c67fb0",client="CL-12 b7213ee",unchanged_packages=len(check["packages"]),clips={})
    for name,entry in check["animations"].items():
        p = entry["compressed"]
        assert raw[name].keys()==packed[name].keys()
        compression = max(math.dist(row[k][:3],packed[name][t][k][:3])
                          for t,row in raw[name].items() for k in row)
        report["clips"][name] = dict(**p,raw_peak_cm=entry["raw"]["peak_cm"],
                                     compression_delta_cm=compression)
    report["support"] = {clip:{str(hz):support(packed,clip,hz) for hz in (30,60,240)}
                         for clip in AXES}
    report["braking_travel_cm"] = [450-clock["dodge"](t)[0] for t in (14*H,15*H)]
    report["back_profile"] = back_profile(packed)
    if ref["take"]=="B":
        report["back_source"] = "ANIM-03 3793d10"
    if ref["take"].startswith("C"):
        report.update(owners=ref["owners"],back_source="b1556df C + 3793d10 Settle",
                      ground="a8f1a4d",technical=check_c(packed))
    if ref["take"].startswith("C2"):
        report["back_source"] = "d0610ba C2 paired"
        report["technical"]["raw_267_283_cm"] = check_c(raw)["step_267_283_cm"]
        report["technical"]["switch"] = interrupt(packed)
    if batch["SHORT"]:
        report["short"] = runpy.run_path(str(HERE/"fit_short.py"))["measure"](globals())
        if (folder/"UE03.glb").is_file():
            runpy.run_path(str(HERE/"fit_tracks.py"))["tracks"](globals(),folder)
            report["ue03"] = runpy.run_path(str(HERE/"fit_short.py"))["measure"](globals(),True)
    report["raw_brake_r"] = support(raw,"DodgeBack",240)["brake_r"]
    report["travel"] = {k:dodge_trace(packed,k) for k in AXES}
    source = batch["ANI"]/"contacts.json"
    assert batch["script_id"](source)=="044e63d23bb221feba82ab3e1fb96b1dfe0fdaf47253d41a7551863e1b421ab4"
    contacts = json.loads(source.read_text("utf8"))
    report["contacts"] = [contact(packed,c) for c in contacts]
    report["seams"] = seams(packed)
    report["cross_land"] = crossing(packed)
    print("TA10 SUPPORT",report["support"]["DodgeBack"]["240"]["brake_r"])
    print("TA10 CONTACT",[(c["clip"],round(c["world_lower_cm"],2)) for c in report["contacts"]])
    print("TA10 SEAMS",report["seams"])
    assert len(report["contacts"])==12 and len(report["clips"])==count
    if batch["FIT"]:
        del report["prototype"]
        report.update(model="ART-29 c902ffd / FitA v01",destination=ref["destination"],packages=check["packages"])
    else:
        assert [c["height_ok"] for c in report["contacts"] if c["clip"]=="AirPunch1"]==[False,True,True]
    assert all(v["cm"]<.5 and v["degrees"]<1 for v in report["seams"].values())
    (folder/"audit.json").write_text(json.dumps(rounded(report),indent=2,allow_nan=False)+"\n",encoding="utf8")
    print("TA10 AUDIT PASS")
