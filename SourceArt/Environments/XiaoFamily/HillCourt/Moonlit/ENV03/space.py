"""ENV-03. Offline design measurements, no creation or engine calls."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
# CL-12 5002dc3 TrainingCourt.cpp, FRock.Center followed by half extents.
BOXES = [
    [-265,-330,50.625,103.71,74.35,50.625],
    [-60,-430,83.49,121.26,98.13,83.49],
    [245,-380,38.895,105.29,103.13,38.895],
]


def test(ok, message):
    if not ok:
        raise ValueError(message)


def pairs(poly):
    return zip(poly, poly[1:]+poly[:1])


def turn(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def point_segment(p,a,b):
    x,y = b[0]-a[0],b[1]-a[1]
    t = ((p[0]-a[0])*x+(p[1]-a[1])*y)/(x*x+y*y)
    t = max(0,min(1,t))
    return math.dist(p,(a[0]+t*x,a[1]+t*y))


def inside(p,poly):
    return len(poly)>2 and all(turn(a,b,p)>=0 for a,b in pairs(poly))


def distance(one,two):
    # Convex CCW polygons or two-point segments, continuous rather than sampled.
    if inside(one[0],two) or inside(two[0],one):
        return 0
    result = math.inf
    for a,b in pairs(one):
        for c,d in pairs(two):
            if turn(a,b,c)*turn(a,b,d)<0 and turn(c,d,a)*turn(c,d,b)<0:
                return 0
            result = min(result,point_segment(a,c,d),point_segment(b,c,d),
                         point_segment(c,a,b),point_segment(d,a,b))
    return result


def box(a,b,c,d):
    return [(a,b),(c,b),(c,d),(a,d)]


def old(i,r=0):
    x,y,_,w,d,_ = BOXES[i]
    return box(x-w-r,y-d-r,x+w+r,y+d+r)


def verify_source(req, folder, client):
    raw = (folder/"layout.json").read_bytes()
    art = req["baseline"]["art27"]
    source_hash = hashlib.sha256(raw.replace(b"\r\n",b"\n")).hexdigest()
    test(source_hash in (art["layout_sha256"],art["approved_layout_sha256"]), "layout SHA")
    data = json.loads(raw)
    for name,meta in data["images"].items():
        image = (folder/meta["file"]).read_bytes()
        test(hashlib.sha256(image).hexdigest()==meta["sha256"]==art["images"][name],name)
    test(set(data["images"])=={"A","B220","B170","Post","Plan"}, "five views")
    layout = json.loads(req["input"]["layout"])
    if source_hash == art["layout_sha256"]:
        layout['rock_proposals']=art['original_rocks']
    views = json.loads(req["input"]["views"])
    test(all(data[k]==layout[k] for k in ("court","target","units","rock_proposals")), "layout")
    test(views["camera"]==data["camera"] and len(data["shots"])==3 and
         all(all(s[k]==ref[k] for k in ("id","d","P","T","eye_free"))
             for s,ref in zip(views["shots"],data["shots"])), "shots")
    src = client.read_text(encoding="utf-8-sig")
    table = src.split("static const FRock Bounds[] = {",1)[1].split("};",1)[0]
    vals = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?",table)]
    if vals == sum(BOXES,[]):
        print("CL12 5002dc3 historical boxes detected: NOT compatible")
    else:
        normalized = re.sub(r"\s+", "", src)
        test("RockShift()-40." in normalized and 'TEXT("M1Art27Original"))?0.:40.' in normalized,
             "review CL shift/default")
        expected = []
        for rock in json.loads(req["input"]["layout"])["rock_proposals"]:
            x,y = zip(*rock["outline_xy"])
            half = rock["height"]/2
            expected += [*rock["center_xy"],half,(max(x)-min(x))/2,(max(y)-min(y))/2,half]
            expected += sum(rock["outline_xy"],[])
        test(vals==expected, "CL rock prism mismatch")
        print("CL12 3 prisms and 18 vertices match approved default")
    print("ART27 images, layout and camera match")


def measure(req,offset=0):
    layout=json.loads(req["input"]["layout"])
    views=json.loads(req["input"]["views"])
    c,t = layout["court"],layout["target"]
    v=t["visual_proposal"]
    test(c["empty_min"]==[-150,-250,0] and c["empty_max"]==[150,450,270]
         and c["player_half_height"]*2+c["jump_height"]==270, "clearance")
    test(t["count"]==1 and t["pivot"]==[0,0,0] and t["front"]=="+Y" and t["height"]==160
         and v["rope_outer_radius"]==t["radius"]==26 and v["rope_z"]==[88,120]
         and v["rope_turns"]*4==32 and v["knot_side"]=="+X,+Y", "target")
    w,d,h=v["runner_size"]
    tip=math.hypot(max(map(abs,v["runners_center_x"]))+w/2,d/2)
    test(tip<=26 and math.hypot(*v["bridge_size"][:2])/2<=26, "base exceeds radius")
    print(f"runner corner R={tip:.3f} | knot and cloth pending actual mesh")
    print(f"\nART27 y offset={offset} cm", "approved" if offset else "reference")
    layout["rock_proposals"] = json.loads(json.dumps(req["baseline"]["art27"]["original_rocks"]))
    for rock in layout["rock_proposals"]:
        rock["center_xy"][1]+=offset
        for pt in rock["outline_xy"]:
            pt[1]+=offset
    shapes = [rock["outline_xy"] for rock in layout["rock_proposals"]]
    lane = box(-150,-250,150,450)
    path = [(0,-200),(0,130)]
    for i,rock in enumerate(layout["rock_proposals"]):
        poly = shapes[i]
        center=rock["center_xy"]
        test(all(turn(poly[k-2],poly[k-1],poly[k])>0 for k in range(len(poly)))
             and inside(center,poly), "rock contour "+rock["id"])
        far = max(math.hypot(*p) for p in poly)
        test(far<600 and distance(lane,poly)>40 and distance(path,poly)>26, "rock clearance")
        dx,dy = (center[k]-BOXES[i][k] for k in range(2))
        dz=rock["height"]-BOXES[i][2]-BOXES[i][5]
        print(f"{rock['id']} delta XY/top {dx:+} {dy:+} {dz:+.2f} | lane gap {distance(poly,lane):.2f}"
              f" | rear edge margin P/T {600-far-80:.2f}/{600-far-52:.2f}")
        if offset:
            test(far+40<546 and far+26<546,"outer path R546")
    if offset:
        test(layout==json.loads(req["input"]["layout"]), "must apply +40 once")
        start,player=(-160,-305),(320,-200)
        d=math.dist(start,player)
        end=[x+(y-x)*(1-220/d) for x,y in zip(start,player)]
        los=min(distance([start,player],s) for s in shapes)
        test(los>0 and distance([start,end],shapes[1])<26,"grazing case")
        low,high=0,1
        for _ in range(40):
            t=(low+high)/2
            p=[x+(y-x)*t for x,y in zip(start,end)]
            if min(distance([start,p],s) for s in shapes)>26:
                low=t
            else:
                high=t
        print(f"line gap {los:.2f}, pull first touch {math.dist(start,p):.2f} at {p[0]:.2f},{p[1]:.2f}")
    for i in (0,1):
        gap=distance(shapes[i],shapes[i+1])
        print(f"pair {i} surface={gap:.2f} | new P/T gap {gap-80:.2f}/{gap-52:.2f}"
              f" | CL box raw {distance(old(i),old(i+1)):.2f}")
    for r in (40,26):
        # Free margin between the center line of a moving object and its first contact.
        for name,seg in [("CR",[(115,-250),(115,-540)]),("P_to_T",[(0,350),(0,-200)])]:
            new_gap=min(distance(s,seg) for s in shapes)-r
            cl_hit=any(distance(old(i,r),seg)==0 for i in range(3))
            print(f"{name} r={r} margin={new_gap:.2f} old_hit={cl_hit}")
            if name=="CR":
                test(new_gap>0 and math.hypot(115,540)<=600-r and cl_hit, "C/R regression")
    test(min(distance(s,path) for s in shapes)>40, "old target location")
    # Full 450 dash from the origin before collision response. No actor or target.
    for i in range(8):
        a=math.pi*i/4
        seg=[(0,0),(450*math.cos(a),450*math.sin(a))]
        print(f"dash {i*45:3} deg +X toward +Y, static rock hit",
              [distance(seg,s)<=40 for s in shapes])
    cam=views["camera"]
    theta=math.radians(cam["pitch"])
    f=960/math.tan(math.radians(cam["horizontal_fov_design"]/2))
    test(len(views["shots"])==3 and cam["shoulder"]==45 and cam["yaw"]==-90,"camera")
    for shot in views["shots"]:
        test(math.dist(shot["P"],shot["T"])==shot["d"],"distance")
        eye=[cam["shoulder"],shot["P"][1]+cam["free_arm"]*math.cos(theta),
             cam["pivot_z"]-cam["free_arm"]*math.sin(theta)]
        test(math.dist(eye,shot["eye_free"])<.01, "eye "+shot["id"])
        def project(y,z):
            forward=eye[1]-y
            up=z-eye[2]
            depth=forward*math.cos(theta)+up*math.sin(theta)
            return 960-f*eye[0]/depth,540-f*(up*math.cos(theta)-forward*math.sin(theta))/depth
        x,y=project(shot["T"][1],104)
        print(f"{shot['id']} rope=({x:.2f},{y:.2f}) bottom_y={project(shot['T'][1],0)[1]:.2f}"
              f" hair_dx={x-project(shot['P'][1],174)[0]:.2f}")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("ART27_DIR","TRAINING_COURT_CPP"))
    args=parser.parse_args()
    req=json.loads((ROOT/"A01.request.json").read_text(encoding="utf-8-sig"))
    if args.compare:
        verify_source(req,*args.compare)
    measure(req)
    measure(req,40)
