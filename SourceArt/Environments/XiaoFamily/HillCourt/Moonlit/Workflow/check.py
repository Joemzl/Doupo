"""Read-only ART10 portable handoff for the existing Moonlit layout."""
import ast
import json
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EPS = 0.05  # UE centimetres


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    require(path.is_file(), f"缺文件 {path.name}")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def expect(label, actual, expected):
    a, b = np.asarray(actual, float), np.asarray(expected, float)
    require(a.shape == b.shape and np.allclose(a, b, atol=EPS, rtol=0),
            f"{label} 实测 {a.round(4).tolist()}，预期 {b.tolist()}，检查轴序、单位和枢轴")


def workflow(path, ident):
    w = read(path)
    require(w["format"] == "age.workflow.v1" and w["id"] == ident, "工作流格式或 ID 不匹配")
    nodes = {n["id"]: n for n in w["nodes"]}
    for name, kind in (("start", "start"), ("scene", "agent"), ("end", "end")):
        require(name in nodes and nodes[name]["kind"] == kind, f"工作流缺节点或类型错误 {name}/{kind}")
    require("scene" in nodes["start"]["inputSchema"]["required"] and
            "age-genesis" in nodes["scene"]["prompt"] and "{{scene}}" in nodes["scene"]["prompt"],
            "缺 scene 输入或 Genesis 调用锚点")
    edges = {(e["source"], e["target"]) for e in w["edges"]}
    require({("start", "scene"), ("scene", "end")} <= edges, "工作流连线不完整")


def portable(path):
    require(path.is_file(), f"缺导出 {path.name}")
    data = path.read_bytes()
    magic, version, total, length, kind = struct.unpack_from("<4sIII4s", data)
    require((magic, version, total, kind) == (b"glTF", 2, len(data), b"JSON"),
            "需要完整 GLB 2 文件，检查 Git LFS 或 portable 导出")
    doc = json.loads(data[20:20+length])
    size, kind = struct.unpack_from("<I4s", data, 20+length)
    start = 28+length
    require(kind == b"BIN\0" and start+size == total and "uri" not in doc["buffers"][0],
            "需要单一内嵌 BIN，不能使用外部缓冲")
    nodes = doc["nodes"]
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    require(0 in roots and nodes[0].get("name") == "HillCourt", "缺 HillCourt 根节点或序号改变")
    names = ["Court_12m", "TrainingPost", "RearStone_L", "RearStone_C", "RearStone_R"]
    require(len(doc["meshes"]) == 5, "应有圆场、木桩、三岩共五个网格，检查缺失或额外障碍")
    require(sorted(n["mesh"] for n in nodes if "mesh" in n) == list(range(5)), "网格实例丢失或重复")
    result = {}
    for j, name in enumerate(names):
        i = 1+3*j
        require(any(n.get("name") == name for n in nodes), f"缺节点 {name}")
        require(i in nodes[0]["children"] and nodes[i].get("name") == name and
                nodes[i].get("children") == [i+1] and nodes[i+1].get("children") == [i+2] and
                nodes[i+2].get("mesh") == j, f"{name} 层级或顺序改变，geometry.py 预期节点 {i} / mesh {j}")
        for k in (0, i, i+1, i+2):
            n = nodes[k]
            require(not {"translation", "rotation", "scale"}.intersection(n), f"{name} 节点 {k} 含未烘焙 TRS")
            if k != i:
                require(np.array_equal(np.asarray(n.get("matrix", np.eye(4))).reshape(4, 4), np.eye(4)),
                        f"{name} 父级或实例变换未烘焙")
        require("matrix" in nodes[i], f"{name} 缺 matrix 位置锚点")
        mat = np.asarray(nodes[i]["matrix"], float).reshape(4, 4)
        prim = doc["meshes"][j]["primitives"]
        require(len(prim) == 1 and prim[0].get("mode", 4) == 4, f"{name} 需要单一三角网格")
        a = doc["accessors"][prim[0]["attributes"]["POSITION"]]
        view = doc["bufferViews"][a["bufferView"]]
        offset = a.get("byteOffset", 0)
        base = view.get("byteOffset", 0)
        require(a["type"] == "VEC3" and a["componentType"] == 5126 and "sparse" not in a and
                view["buffer"] == 0 and view.get("byteStride", 12) == 12 and
                min(base, offset) >= 0 and 0 < a["count"]*12 <= view["byteLength"]-offset and
                base+view["byteLength"] <= size, f"{name} POSITION 非连续 float3 或越界")
        xyz = np.frombuffer(data, "<f4", a["count"]*3, start+base+offset).reshape(-1, 3)
        result[name] = (xyz @ mat[:3, :3]+mat[3, :3])[:, [0, 2, 1]]*100
    return result


def capture_anchors(foot, target, yaw):
    # Parse only literal spawn arguments. Never import Unreal or execute the script.
    code = (HERE.parent/"capture.py").read_text(encoding="utf-8-sig")
    found = set()
    for stmt in ast.parse(code).body:
        if not isinstance(stmt, ast.Assign) or not isinstance(stmt.targets[0], ast.Name):
            continue
        name = stmt.targets[0].id
        if name not in ("hero", "post"):
            continue
        call = stmt.value
        require(isinstance(call, ast.Call) and len(call.args) >= 2 and isinstance(call.args[1], ast.Call),
                f"capture.py {name} 缺生成位置")
        expect("capture.py "+name, [ast.literal_eval(v) for v in call.args[1].args],
               foot if name == "hero" else target)
        if name == "hero":
            require(len(call.args)>2 and isinstance(call.args[2], ast.Call), "capture.py 缺角色朝向")
            expect("capture.py Yaw", ast.literal_eval(call.args[2].args[-1]), yaw)
        found.add(name)
    require(found == {"hero", "post"}, "capture.py 缺 hero 或 post 位置锚点")


def check(path):
    c = read(path)
    workflow(path.parent/c["workflow"], c["workflow_id"])
    require(c["axes"] == "glTF_m_XZY_to_UE_cm", "轴向错误，UE=(X,Z,Y)×100")
    meshes = portable(path.parent/c["portable"])
    for key, ref in [("court_top", [0,0,0]), ("court_size", [1200,1200,24]),
                     ("target_size", [52,52,160]), ("capsule_center", [0,350,90]),
                     ("radius_halfheight", [40,90]), ("spawn_yaw", -90),
                     ("target_front", [0,1,0]), ("target_base", [0,-200,0]),
                     ("pulled_base", [0,130,0]), ("lane_xmin_ymin_xmax_ymax", [-150,-250,150,450])]:
        expect("GD-06 "+key, c[key], ref)
    for name, anchor, size, sign in [("Court_12m", "court_top", "court_size", 1),
                                     ("TrainingPost", "timber_base", "target_size", -1)]:
        pts = meshes[name]
        extent = np.ptp(pts, axis=0)
        center = (pts.max(0)+pts.min(0))/2
        expect(name+" 全长", extent, c[size])
        expect(name+" 锚点", center+[0,0,sign*extent[2]/2], c[anchor])
        if sign == 1:
            radial = np.linalg.norm(pts[:, :2], axis=1)
            require(np.all((radial <= EPS) | (np.abs(radial-600) <= EPS)), "圆场边沿半径偏离 600 cm")
    x0,y0,x1,y1 = c["lane_xmin_ymin_xmax_ymax"]
    gap = []
    for name in ("RearStone_L", "RearStone_C", "RearStone_R"):
        pts = meshes[name]
        lo, hi = pts.min(0), pts.max(0)
        center, size = c["rocks_center_size"][name]
        expect(name+" 中心", (lo+hi)/2, center)
        expect(name+" 全长", hi-lo, size)
        require(hi[1] < 0 and (hi[0]<x0 or lo[0]>x1 or hi[1]<y0 or lo[1]>y1),
                f"{name} 越过后岩侧或侵入牵引带，AABB {lo.round(2)} 至 {hi.round(2)}")
        gap.append(y0-hi[1])
    radius, half = c["radius_halfheight"]
    foot = np.array(c["capsule_center"])-[0,0,half]
    capture_anchors(foot, c["target_base"], c["spawn_yaw"])
    for center, r in [(foot,radius), (c["target_base"],26), (c["pulled_base"],26)]:
        x,y,z = center
        require(x0+r <= x <= x1-r and y0+r <= y <= y1-r and np.hypot(x,y)+r <= 600 and abs(z)<EPS,
                f"角色或靶越出牵引带、圆场或悬空 {center}")
    expect("起始与收束距离", [np.linalg.norm(foot-c[k]) for k in ("target_base","pulled_base")], [550,220])
    review = HERE.parent/"Review"
    bounds = read(review/"blender.json")
    expect("本地地面", np.array(bounds["SM_Court"]["bounds"])*100, [[-600,-600,-24],[600,600,0]])
    expect("本地靶底心", np.array(bounds["SM_TrainingTarget"]["bounds"])*100, [[-26,-26,0],[26,26,160]])
    actors = read(review/"audit.json")["actors"]
    require({"SM_Court","SM_Crags"} <= {a.get("mesh") for a in actors}, "历史环境审计缺场地或三岩")
    require(not any(a.get("mesh") == "SM_TrainingTarget" or "PlayerStart" in a["class"] for a in actors),
            "历史环境审计发现固定木桩或出生点")
    print("PASS  AGE 结构、五个网格、三岩中心与全长、12 m 圆场、历史地面及活动靶记录")
    print("PASS  UE cm  胶囊脚底", foot, "原桩至初始平移", np.array(c["target_base"])-c["timber_base"])
    print(f"PASS  牵引 550 → 220 cm，三岩与净空后沿最小 Y 差 {min(gap):.2f} cm")


if __name__ == "__main__":
    try:
        check(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"inputs.json")
    except KeyError as exc:
        sys.exit(f"FAIL  缺少锚点或结构字段 {exc}")
    except (SyntaxError, ValueError, TypeError, IndexError, OSError, struct.error) as exc:
        sys.exit(f"FAIL  检查输入、节点索引或二进制数据：{exc}")
