"""cc6264c 的逐例规则记录。只验原始流，版本归属由调用方核对。"""
import math
import re

import audit as qa
from audit import close, one, point, require


def proofs(raw):
    cases = [f"B3.{i}" for i in range(8)] + [
        "B5.Gap100","B5.Gap101","B5.Early01","B5.Early30","B5.Replace","B5.Early20"]
    streams = {(hz,c): [] for hz in (30,60,120) for c in cases}
    order = {}
    for m in re.finditer(r"LogTemp: Display: M1Proof(Event)? (.*)",raw):
        s = qa.fields(re.findall(r"(\w+)=(\S+)",m[2]))
        hz, seq = int(s["hz"]), int(s["seq"])
        require(hz in (30,60,120) and seq==order.get(hz,-1)+1, "证明流重复、缺行或错档")
        order[hz] = seq
        require(bool(m[1])==("event" in s), "事件和状态混用")
        if s["case"].startswith(("B3.","B5.")):
            streams[hz,s["case"]].append(s)
    for (hz,c),rows in streams.items():
        require(rows and rows[0].get("edge")=="Pull" and rows[0]["id"]=="0",f"{hz} 缺 {c}")
        try:
            check_case(c,rows)
        except (KeyError,ValueError,IndexError) as ex:
            raise ValueError(f"{hz} {c} seq={rows[0]['seq']} {ex}") from ex


def check_case(case, rows):
    first,last = rows[0],rows[-1]
    events = [r for r in rows if "event" in r]
    kinds = [e["event"] for e in events]
    require(first["t"]==first["real"]=="0.000000" and events[0]["action"]=="Pull","起手错误")
    hits = fee = damage = chains = 0
    clock = real = 0.
    stops = []
    for r in rows:
        t, now = float(r["t"]),float(r["real"])
        require(t>=clock and now>=real and r["round"]==first["round"], "跨轮或时间倒退")
        clock,real = t,now
        expected = now-.95*sum(min(length,max(0.,now-begin)) for begin,length in stops)
        close(t,expected,.000003)
        if r.get("event")=="Start":
            fee += {"Pull":20,"Burst":30}[r["action"]]
        if r.get("event")=="Hit":
            hits += 1
            damage += qa.DAMAGE[r["action"]]
            stops.append((now, .05 if r["action"]=="Pull" else .09))
        chains += int(r.get("event")=="Chain")
        require(int(r["hits"])==hits and int(r["damage"])==damage, "累计伤害不符")
        close(float(r["qi"])-float(r["regen"]),50-fee,.00003)
        close(r["regen"],3*t,.00002)
        if "edge" in r:
            close(math.dist(point(r["p"]),point(r["target"])),float(r["d"]),.001)
            require(int(r["chains"])==chains, "连招数与事件不符")
            dodge,pull,burst = qa.vector(r["cd"],3)
            close(pull,max(0,5-t) if fee else 0,.000003)
            if fee<50:
                close(burst,0,.000003)
    if case.startswith("B3"):
        i = int(case[-1])
        d = (220,221,800,801,550,550,550,550)[i]
        close(first["d"],d)
        close(first["yaw"],(-65 if i==4 else -64 if i==5 else -90))
        require(all(r["p"]==first["p"] for r in rows if "edge" in r), "牵引移人")
        expected = ("Near Hit","PullStart Arrive Hit","PullStart Arrive Hit","Far Miss",
                    "PullStart Arrive Hit","Obstructed Miss","Obstructed Miss","PullStart Blocked Miss")
        require(kinds==["Start"]+expected[i].split(),"边界事件错序")
        end = 220 if i in (0,1,2,4) else (402.00619 if i==7 else d)
        if i in (6,7):
            x = 75 if i==7 else 0
            require(point(first["p"])==(x,20) and point(first["target"])==(x,-530),"阻挡起点")
        close(last["d"],end)
        close(events[1]["t"],.18,.000002)
        close(events[-1]["t"],.18+(d-end)/3200,.000002)
        close(last["real"],.55,.000002)
        return
    key = case.split(".")[1]
    press = one([r for r in rows if r.get("edge")=="Burst"], "按 2")
    gap = {"Gap100":1.,"Gap101":1.01}.get(key,.1)
    when = {"Early01":.01,"Early20":.2,"Early30":.3,"Replace":.32}.get(key,.330625+gap)
    close(press["real"],when,.000002)
    require(kinds[:4]==["Start","PullStart","Arrive","Hit"],"牵引序列")
    close(events[2]["t"],.283125,.000002)
    close(events[3]["real"],.283125,.000002)
    if key=="Replace":
        punch = one([r for r in rows if r.get("edge")=="Punch1"],"先按左键")
        close(punch["real"],.30,.000002)
        require(press["buffered"]==rows[rows.index(punch)+1]["buffered"]=="Punch1","未替换左键")
        close(press["until"],.70,.000002)
    require(last["buffered"]=="Idle","缓存残留")
    if key=="Early01":
        require(kinds[4:]==["Expired"] and fee==20 and damage==30,"过期仍出招")
        # 0.41 恰好到期，严格超过后在下个 tick 或最早起崩分段先到者清缓存。
        close(events[-1]["real"],min(.41+1/int(first["hz"]),.430625),.000002)
        return
    late = key=="Gap101"
    require(kinds[4:]==(["Interrupted","Start","Hit"] if late else ["Start","Hit","Chain"])
            and damage==85 and chains==int(not late),"接招边界错误")
    burst = one([e for e in events if e["event"]=="Start" and e["action"]=="Burst"],"起崩")
    close(burst["t"],.283125+gap,.000002)
    close(burst["real"],.330625+gap,.000002)
    close(events[-1]["t"],.563125+gap,.000002)
