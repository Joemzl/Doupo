"""C3 temporary geometry check, centimetres. Read ground.json, sibling reach.json and A01 Portable glTF.
python -X utf8 -B Tools/QA/M1/contact.py <ground.json> <scene.gltf>
Requires NumPy. Positive = separated; negative = travel past the first surface along
the strike. An interval over the leading band's heights is not skin penetration depth.

GD-08 / C3 联调交接（技术建议，实绑前不改基线）
输入为 ANIM-03 aba5f0c 的 GROUND 与整手 reach.json、ENV-03 1e82f7a A01。
先锁定正对，再自由固定攻击轴，负角为靶在左。正对含实际教学 130、规定 140、
127/168/169，另从 66/82/95/108 各自开始。110/66、70/66、82/108 按拳距/止步
成组对照。起距不足止步值时不倒推，不瞬移。逐拳核定扫掠后的位置与命中。
三段目标时刻 0.22/0.20/0.32 战斗秒，左/右/左。按 32/26/42 截短后再判扇形。
A01 桩底心为原点，Z 0–160，绳带 88–120，逻辑半径 26，裸木约 20。
当前临时拳高 100–120 与原型手部实测分列。跳拳加当拍脚底 Z，越顶只挥空一次。

交 TA、动作与客户端实绑后，用变形后的闭拳网格（除戒）对同帧真实移动桩。
侧面和玩家镜头同步取判定前 100/50 ms、判定帧、其后 1–3 帧与退出判定帧。
记录帧、动作号、两时钟、前后中心距、根位移、拳面世界高度、相交对和接触点。
三角面不相交且最近距离为正是分离。相交时沿攻击轴撤至首次接触，记录回撤量，
另查完全嵌入或穿出背侧。全帧扫描第一接触，不能用腕点、粒子或单帧投影替代。
测量误差按实模导入前后同姿校准，误差内人工复核，不额外放宽命中。
贴身 66 不宜沿用长直拳。先试独立短拳姿态与提前收肘，固定骨长、足底和根。
仅在前摇中连续调整，无法接触则保留挥空反例，交主策划裁定。不得瞬拉人靶、
伸长骨骼或先扣血再贴手。首拳斜向 ±10/15/20/45 在重复录制时保持自由相机，
锁定组另录。82/108 可能在小偏角误拒，应加 ±5 和 0° 对照再定。
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from audit import close, hash_file, one, require


def load_target(path):
    obj = json.loads(path.read_text(encoding="utf-8-sig"))
    node = one([x for x in obj["nodes"] if x.get("name")=="SM_TrainingTarget"], "A01 桩")
    # Ignore preview translation. Check local axes and unit scale before using +Z as UE +Y.
    require(node["matrix"][:12]==[1,0,0,0,0,1,0,0,0,0,1,0], "桩轴或缩放已改变")
    data = one(obj["buffers"],"A01 buffer")
    binary = (path.parent / data["uri"]).resolve()
    require(binary.parent == path.resolve().parents[1]/"buffers" and
            hash_file(binary)==binary.stem, "A01 binary 路径或校验失败")
    buf = binary.read_bytes()

    def read(index, width):
        a = obj["accessors"][index]
        view = obj["bufferViews"][a["bufferView"]]
        dtype = {5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
        offset = a.get("byteOffset",0)+view.get("byteOffset",0)
        item = np.dtype(dtype).itemsize
        return np.ndarray((a["count"],width),dtype,buf,offset,
                          strides=(view.get("byteStride",item*width),item))

    chunks = []
    for primitive in obj["meshes"][node["mesh"]]["primitives"]:
        require(primitive.get("mode",4)==4,"需要三角面")
        xyz = read(primitive["attributes"]["POSITION"],3)
        chunks.append(xyz[read(primitive["indices"],1).reshape(-1,3)])
    mesh = np.concatenate(chunks).astype(float)[:,:,[0,2,1]]*100
    require(len(mesh)==50036 and np.isfinite(mesh).all(), "须单独重测新版桩")
    close(mesh[:,:,2].min(),0)
    close(mesh[:,:,2].max(),160)
    close(np.linalg.norm(mesh[:,:,:2],axis=2).max(),26,.01)
    print("A01",len(mesh),"三角面",hash_file(path),binary.stem)
    return mesh


def surface(mesh, angle, lateral, zmin, zmax):
    # Project triangles onto the plane perpendicular to the ray, then interpolate
    # the outermost intersection along -Facing for each sampled contact height.
    c,s = math.cos(angle),math.sin(angle)
    x,y,z = mesh.transpose(2,0,1)
    side = c*x+s*y
    sel = ((side.min(axis=1)<=lateral) & (side.max(axis=1)>=lateral)
           & (z.min(axis=1)<=zmax) & (z.max(axis=1)>=zmin))
    if not sel.any():
        return None
    u,v,w = side[sel],z[sel],(-s*x[sel]+c*y[sel])
    a,b = u[:,1]-u[:,0],u[:,2]-u[:,0]
    h,k = v[:,1]-v[:,0],v[:,2]-v[:,0]
    det = a*k-b*h
    heights = np.linspace(zmin,zmax,1+math.ceil((zmax-zmin)/.05))[:,None]
    with np.errstate(divide="ignore",invalid="ignore"):
        m = ((lateral-u[:,0])*k-(heights-v[:,0])*b)/det
        n = ((heights-v[:,0])*a-(lateral-u[:,0])*h)/det
        valid = (abs(det)>1e-10) & (m>=-1e-8) & (n>=-1e-8) & (m+n<=1+1e-8)
        depth = w[:,0]+m*(w[:,1]-w[:,0])+n*(w[:,2]-w[:,0])
    front = np.where(valid,depth,-np.inf).max(axis=1)
    if not np.isfinite(front).any():
        return None
    return front[np.isfinite(front)]


def logic(axial, lateral, half, reach):
    radius = math.hypot(axial,lateral)
    proj = min(reach,max(0,axial*math.cos(half)+abs(lateral)*math.sin(half)))
    edge = math.hypot(axial-proj*math.cos(half),abs(lateral)-proj*math.sin(half))
    return radius<=reach+26.00001 and (axial>=radius*math.cos(half) or edge<=26.00001)


def advance(axial,lateral,lunge,stop):
    if abs(lateral)<stop and axial>0:
        return max(0,min(lunge,axial-math.sqrt(stop**2-lateral**2)))
    return lunge


def strike(mesh, hand, d, lunge, angle=0, stop=66):
    # Match ANIM-03: positive when target lies to the right of the attack axis.
    a = -math.radians(angle)
    lateral = d*math.sin(a)
    axial = d*math.cos(a)
    step = advance(axial,lateral,lunge,stop)
    radius = math.hypot(axial-step,lateral)
    half = math.radians(65 if hand["clip"]=="Punch3" else 55)
    hits = [logic(axial-step,lateral,half,reach) for reach in (110,70,82)]
    front = surface(mesh,a,lateral+hand["lateral"],hand["lower"],hand["upper"])
    if front is None:
        result = "代表射线偏离桩面"
    else:
        gap = axial-step-hand["forward"]-front
        result = f"轴向差 {gap.min():+.2f} 至 {gap.max():+.2f}"
    print(f"{hand['clip']} 偏角 {angle:+} 起距 {d:g} 推进 {step:g} 判定距 {radius:.3f}",
          "110/70/82", "".join("中" if hit else "空" for hit in hits),result)
    return radius, hits


def matrix(mesh,hands,data,reach):
    # Same continuation inputs for geometry diagnostics only. No promise that
    # a missed combo remains scheduled. Stop inside the test radius, never push out.
    for stop in (66,108):
        print(f"止步 {stop}，逐段假设继续输入。负数为穿过前表面的轴向量，不等于体内深度。")
        for distance in (66,82,95,108,127,130,140,168,169):
            d = distance
            for hand,lunge in zip(hands,(32,26,42)):
                previous = d
                d,hits = strike(mesh,hand,d,lunge,stop=stop)
                require(66<=d<=previous and (previous>stop or d==previous),"近距被推开或穿过")
                if not any(hits):
                    break
    require(reach["source"]==data["source"], "动作版本不一致")
    for record,hand in zip(reach["normal"],hands,strict=True):
        close(record["forward"],hand["forward"])
        close(record["t"],hand["clock"])
        distances = [s["distance"]-s["signedAxial"] for s in record["samples"]]
        close(max(distances),min(distances),.01)
        print(hand["clip"],"整手首次贴合",round(distances[0],2))
    print("自由斜打，正为靶在右。当前 66 和候选 108 在此组都可推进 32。")
    for angle in (-45,-20,-15,-10,-5,5,10,15,20,45):
        r = one([item for item in reach["oblique"] if item["angle"]==angle],"斜向")
        sample = one(r["samples"],"140 cm 斜打")
        close(sample["start"],140)
        d,hits = strike(mesh,hands[0],140,32,angle)
        close(d,sample["distance"])
        require(hits[:2]==[sample["range110"],sample["range70"]],"扇形交界不一致")
        print("整手相交",sample["overlap"],"最近顶点到桩 cm",round(sample["nearest"],2))


def main():
    parser = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ground",type=Path)
    parser.add_argument("scene",type=Path)
    args = parser.parse_args()
    mesh = load_target(args.scene)
    data = json.loads(args.ground.read_text(encoding="utf-8-sig"))
    print("GROUND",hash_file(args.ground))
    hands = data["contacts"][:3]
    for i,(hand,t) in enumerate(zip(hands,(.22,.20,.32),strict=True),1):
        require(hand["clip"]==f"Punch{i}" and hand["ground"]==0, "接触段或高度基准错")
        close(hand["clock"],t)
        print(hand["clip"],"前伸、横偏、上下沿",*[round(hand[k],3)
              for k in ("forward","lateral","lower","upper")])
    reach_path = args.ground.with_name("reach.json")
    reach = json.loads(reach_path.read_text(encoding="utf-8-sig"))
    require(reach["scene"]==hash_file(args.scene) and
            reach["buffer"]==Path(json.loads(args.scene.read_text(encoding="utf-8-sig"))["buffers"][0]["uri"]).stem,
            "桩版本不一致")
    print("ANIM-03 整手测量",hash_file(reach_path))
    matrix(mesh,hands,data,reach)


if __name__=="__main__":
    main()
