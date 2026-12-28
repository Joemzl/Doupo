"""Read-only, per-object UV diagnostics for Blender 5.3 (run with --disable-autoexec)."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="source .blend")
    parser.add_argument("--out", type=Path, required=True, help="new JSON report")
    parser.add_argument("--size", type=int, nargs=2, required=True, metavar=("W", "H"))
    parser.add_argument("--uv", help="exact name, defaults to each mesh's render UV")
    parser.add_argument("--bounds-mm", nargs=6, type=float,
                        metavar=("XMIN", "YMIN", "ZMIN", "XMAX", "YMAX", "ZMAX"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.input = args.input.resolve(strict=True)
    args.out = args.out.absolute()
    if args.input.suffix.lower() != ".blend" or args.out.suffix.lower() != ".json":
        parser.error("expected .blend input and new .json output")
    if args.out.exists():
        raise FileExistsError(args.out)
    if min(args.size) <= 0 or args.uv == "":
        parser.error("positive texture dimensions and nonempty UV names required")
    if args.bounds_mm:
        low, high = np.reshape(args.bounds_mm, (2, 3))
        if not np.isfinite(args.bounds_mm).all() or (low > high).any():
            parser.error("bounds must be finite and ordered along each axis")
    return args


def read_array(collection, prop, width=1, dtype=np.int32):
    values = np.empty(len(collection) * width, dtype=dtype)
    collection.foreach_get(prop, values)
    if dtype == np.float32:
        values = values.astype(np.float64)
    return values.reshape(-1, width) if width > 1 else values


def findings(mask, faces):
    ids = np.unique(faces[mask])
    return {"triangles": int(mask.sum()), "faces": len(ids), "example_faces": ids[:6].tolist()}


def audit(obj, args, scale):
    mesh = obj.data
    mesh.calc_loop_triangles()
    triangles = mesh.loop_triangles
    layer = (mesh.uv_layers.get(args.uv) if args.uv else
             next((uv for uv in mesh.uv_layers if uv.active_render), None))
    row = {"object": obj.name, "mesh": mesh.name, "triangles": len(triangles),
           "layers": list(mesh.uv_layers.keys()), "uv": layer.name if layer else None}

    matrix = np.asarray(obj.matrix_world, dtype=np.float64)
    xyz = read_array(mesh.vertices, "co", 3, np.float32)
    world = (xyz @ matrix[:3, :3].T + matrix[:3, 3]) * scale
    points = world[read_array(triangles, "vertices", 3)]
    faces = read_array(triangles, "polygon_index")
    selected = np.isfinite(points).all(axis=(1, 2))
    row["unlocatable_geometry_whole_object"] = findings(~selected, faces)
    if args.bounds_mm:
        low, high = np.reshape(args.bounds_mm, (2, 3))
        centers = points.mean(axis=1)
        selected &= ((centers >= low) & (centers <= high)).all(axis=1)
    row["selected_triangles"] = int(selected.sum())
    if not selected.any() or layer is None:
        row["status"] = "outside_or_empty" if not selected.any() else "missing_uv"
        return row

    points, faces = points[selected], faces[selected]
    edge = points[:, 1:] - points[:, :1]
    mm2 = np.linalg.norm(np.cross(edge[:, 0], edge[:, 1]), axis=1) * 0.5
    loops = read_array(triangles, "loops", 3)[selected]
    uv = read_array(layer.uv, "vector", 2, np.float32)[loops]
    finite = np.isfinite(uv).all(axis=(1, 2))
    outside = ((uv < 0) | (uv > 1)).any(axis=(1, 2))
    with np.errstate(invalid="ignore"):
        a, b = (uv[:, 1:] - uv[:, :1]).transpose(1, 0, 2)
        signed = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) * 0.5
    valid = finite & (mm2 > 0) & (signed != 0)
    row.update(
        status="audited",
        zero_geometry=findings(mm2 == 0, faces),
        nonfinite_uv=findings(~finite, faces),
        zero_uv=findings(finite & (signed == 0), faces),
        negative_winding=findings(finite & (signed < 0), faces),
        outside_01=findings(finite & outside, faces),
        valid_triangles=int(valid.sum()),
        selected_mm2=float(mm2.sum()),
        valid_mm2=float(mm2[valid].sum()),
        texels_per_mm=None,
    )
    if valid.any():
        width, height = args.size
        texel_area = np.abs(signed[valid]) * width * height
        density = np.sqrt(texel_area / mm2[valid])
        row["texels_per_mm"] = {
            "area_equivalent": float(np.sqrt(texel_area.sum() / mm2[valid].sum())),
            "triangle_percentiles": dict(zip(("p05", "p50", "p95"),
                                             np.percentile(density, [5, 50, 95]).tolist())),
        }
    return row


def main():
    args = arguments()
    with args.input.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if "FINISHED" not in bpy.ops.wm.open_mainfile(filepath=str(args.input), load_ui=False, use_scripts=False):
        raise ValueError(f"Unable to open {args.input}")
    scene = bpy.context.scene
    scale = 1000 * scene.unit_settings.scale_length
    rows = [audit(obj, args, scale) for obj in scene.objects if obj.type == "MESH"]
    if not any(row["status"] == "audited" for row in rows):
        raise ValueError(f"No selected triangles with UV {args.uv or '<active_render>'}: {rows}")
    report = {
        "input": str(args.input), "sha256": digest, "blender": bpy.app.version_string,
        "scene": scene.name, "frame": scene.frame_current,
        "unit_system": scene.unit_settings.system, "mm_per_blender_unit": scale,
        "bounds_mm": args.bounds_mm, "size_px": args.size, "requested_uv": args.uv,
        "scope": "当前场景所有网格对象（含隐藏）。用原始网格和对象世界矩阵，未应用修改器或形态键。"
                 "按三角重心落入闭区间取整片。坐标非有限的三角形单列全对象数。面号为零基原多边形索引。",
        "method": "密度为 sqrt(Σ(|UV面积| × 宽 × 高) / Σ世界面积mm²)，百分位按三角形等权。"
                  "仅排除非有限或任一面积为零的三角形。负向和超出[0,1]者仍计入。各类问题可重叠。",
        "limits": "局部层非覆盖区塌UV、镜像负向与跨格UV可能有意。面积密度不能证明无重叠、"
                  "无拉伸、实际材质采样或可见细节。单位未指定时需核实场景比例。缺层对象不计密度。",
        "partial_missing_uv": any(row["status"] == "missing_uv" for row in rows),
        "objects": rows,
    }
    payload = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(payload + "\n")
    print("UV audit:", args.out)


if __name__ == "__main__":
    main()
