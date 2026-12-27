"""Offline only. Reads the ENV-03 draft or a local Genesis output. No workflow calls."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
OLD = "Doupo_ART10_Hill_20261226_2131"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_draft():
    flow = read(HERE/"A01.workflow.json")
    req = read(HERE/"A01.request.json")
    rec = read(HERE/"receipt.template.json")
    require(req["state"] == "AUTHORIZED_ONCE" and req["revision"] == 1, "修订不符")
    require(flow["id"] == req["workflowId"] == rec["workflowId"] and "env03" in flow["id"]
            and req["requestId"] == rec["requestId"] and req["requestId"]
            and req["input"]["scene"] == rec["scene"] != OLD, "任务或请求串号")
    start, agent, end = flow["nodes"]
    require(flow["format"] == "age.workflow.v1" and
            [n["kind"] for n in flow["nodes"]] == ["start","agent","end"] and
            [(e["source"], e["target"]) for e in flow["edges"]] ==
            [(start["id"], agent["id"]), (agent["id"], end["id"])] and
            end["outputs"]["result"]["nodeId"] == agent["id"], "图结构或返回节点错误")
    schema = start["inputSchema"]
    keys = set(req["input"])
    require(keys == set(schema["properties"]) == set(schema["required"]) == set(agent["inputs"]),
            "开始节点、请求和 Agent 入参不一致")
    for key in keys:
        require(agent["inputs"][key]["pointer"] == "/"+key and "{{"+key+"}}" in agent["prompt"],
                "输入未绑定 "+key)
    require(agent["model"]=="openai-codex/gpt-6.2-astra" and
            flow["execution"]["workDir"].endswith("/ENV03_A01_Work") and
            all(req["input"].values()), "模型、执行路径或输入错误")
    ref = HERE.parents[1]/"StyleStudy/Concept/HillCourt_C_v01.png"
    require(digest(ref) == req["baseline"]["sha256"], "C v01 摘要不符，检查版本或 LFS")
    print("PASS A01 revision 1 | input checks only")
    g = req["baseline"]["gd06_cm"]
    radius = g["court_diameter_thickness"][0]/2
    rp, half = g["capsule_radius_halfheight"]
    rt = g["target_diameter_height"][0]/2
    require([radius-rp, radius-rt] == g["player_target_center_limits"] == [560,574]
            and half*2+90 == g["clear_z"] == 270 and g["dash"] == 450, "活动范围或净空不符")
    cam = g["camera"]
    free, lock = cam["arm_free_lock"]
    ang = math.radians(cam["pitch"])
    rear = g["player_foot"][1]+free*math.cos(ang)
    top = cam["pivot_z"]-free*math.sin(ang)
    risk = radius-rp+math.hypot(lock, cam["right"])+cam["probe"]+cam["margin"]
    require(rear < g["camera_rear_y"] and round(risk) == 1182, "背后镜头复核范围不符")
    print(f"A free eye cm ({cam['right']}, {rear:.2f}, {top:.2f}) | outside check R={risk:.2f}")
    distances = [pose["P_y"]-pose["T_y"] for pose in g["poses"]]
    require(distances == g["camera_distances"] == [550,220,170], "六机位间距错误")
    for pose, d in zip(g["poses"], distances):
        print(f"{pose['label']} d={d} free/lock | P_y={pose['P_y']} T_y={pose['T_y']}")


def inside(root, name, allow_empty=False):
    name = unquote(name).replace(chr(92), "/")
    require(name and not name.startswith("/") and ":" not in name, "拒绝远端或绝对路径")
    p = (root/name).resolve()
    require(p.is_relative_to(root.resolve()) and p.is_file() and (allow_empty or p.stat().st_size), "缺文件或越界 "+name)
    return p


def artifacts(src, build, package, historical):
    # Explicit local snapshots only. Never follow absolute paths from latest.json.
    name = OLD if historical else read(HERE/"A01.request.json")["input"]["scene"]
    cfg = read(src/"elementa.build.json")
    built = read(build/"elementa.build.json")
    require(cfg["title"] == built["title"] == name, "场景串包")
    if not historical:
        old = read(HERE.parents[2]/"ART10/Genesis/elementa.build.json")
        require(all(cfg[k] != old[k] for k in ("sceneId","projectId")), "沿用了旧工程或场景 ID")
    for k in ("sceneId","projectId"):
        require(cfg[k] and cfg[k] == built[k], "工程或场景 ID 不同 "+k)
    report = read(build/"build-report.json")
    require(report["buildPassed"] is True, "原生构建未通过")
    if not historical:
        require(report["sourceHash"] != "a5baa6eddfae6490fa00fb81c2a5e9b9afbe6950e32fb006e61949711fd78432",
                "构建仍是旧灰盒")
    for key, filename in (("entrySha256","index.html"),("appSha256","app.js")):
        require(digest(inside(build, filename)) == report[key], "原生入口摘要不符 "+filename)
    require(digest(inside(src,"src/scene.ts")) == digest(inside(build,"source/src/scene.ts")),
            "源码入口与构建快照不同")
    meta = read(package/"age-scene.json")
    require(meta["name"] == name and meta["sdk"]["profile"] == "portable", "错误场景或导出配置")
    require(meta["sourceVersion"]["sourceHash"] == report["sourceHash"] and report["sourceHash"],
            "导出与构建的源码摘要不同")
    require(meta["coordinates"]["units"] == "meters" and meta["coordinates"]["upAxis"] == "Y",
            "请复核导出单位与竖轴")
    files = set()
    for f in meta["files"]:
        # Non-colliding scenery has a zero-byte geometry placeholder.
        empty = (f["file"]=="collision/geometry.bin" and f["bytes"]==0 and
                 meta["collision"]["objects"]==[] and meta["collision"]["source"]=="unavailable")
        p = inside(package, f["file"], allow_empty=empty)
        require(p.stat().st_size == f["bytes"] and digest(p) == f["sha256"], "包内文件损坏 "+f["file"])
        files.add(p)
    gltf = inside(package,"scenes/scene.gltf")
    export = inside(package,"export-report.json")
    require({gltf,export} <= files, "清单缺场景或报告")
    doc, result = read(gltf), read(export)
    require(doc["meshes"] and not result["emptyScene"], "导出为空")
    for item in doc.get("buffers", [])+doc.get("images", []):
        uri = item.get("uri", "")
        require(not uri.startswith(("/", chr(92))), "拒绝非本地依赖")
        if uri and not uri.startswith("data:"):
            require(inside(package, "scenes/"+uri) in files, "导出清单缺 glTF 依赖 "+uri)
    print("ART10 ONLY" if historical else "ENV03 FILES ONLY", name, report["sourceHash"])
    print("files", len(files), "meshes", len(doc["meshes"]), "materials", len(doc.get("materials", [])),
          "warnings", len(result["warnings"]), "omissions", len(result["omissions"]))
    print("Review warnings, previews, re-open, Blender and UE separately.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", nargs=3, type=Path, metavar=("SOURCE","BUILD","PORTABLE"))
    parser.add_argument("--art10", action="store_true", help="Historical evidence only")
    args = parser.parse_args()
    try:
        if args.files:
            artifacts(*args.files, args.art10)
        elif args.art10:
            parser.error("--art10 requires --files")
        else:
            check_draft()
    except (OSError, KeyError, ValueError, TypeError) as e:
        raise SystemExit(f"FAIL: {e}")
