"""Inventory the active scene's base meshes and file dependencies. Never save the blend."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def array(items, field, width, dtype=np.float32):
    values = np.empty(len(items) * width, dtype=dtype)
    if values.size:
        items.foreach_get(field, values)
    if not np.isfinite(values).all():
        raise ValueError(f"Non-finite {field}")
    return values.reshape(-1, width)


def digest(values):
    return hashlib.sha256(values).hexdigest()


def extent(points):
    if len(points):
        return [points.min(axis=0).tolist(), points.max(axis=0).tolist()]


def texture(image):
    files = [digest(p.packed_file.data) for p in image.packed_files]
    status = "packed" if files else "internal"
    if not files and image.source in {"FILE", "MOVIE", "SEQUENCE", "TILED"}:
        path = Path(bpy.path.abspath(image.filepath, library=image.library))
        status = "unverified" if image.source in {"SEQUENCE", "TILED"} else "missing"
        if path.is_file():
            files.append(file_hash(path))
            if status == "missing":
                status = "external"
    return dict(name=image.name_full, source=image.source, path=image.filepath,
                status=status, sha256=files, size=list(image.size),
                color_space=image.colorspace_settings.name)


def mesh_info(obj, mm):
    mesh = obj.data
    matrix = np.array(obj.matrix_world)
    xyz = array(mesh.vertices, "co", 3)
    world = (xyz @ matrix[:3, :3].T + matrix[:3, 3]) * mm
    if not np.isfinite(world).all():
        raise ValueError(f"Non-finite world position in {obj.name}")
    uv = {u.name: digest(array(u.uv, "vector", 2)) for u in mesh.uv_layers}
    primary = next((u.name for u in mesh.uv_layers if u.active_render), next(iter(uv), None))
    topology = {
        "edges": digest(array(mesh.edges, "vertices", 2, np.int32)),
        "face_sizes": digest(array(mesh.polygons, "loop_total", 1, np.int32)),
        "face_order": digest(array(mesh.loops, "vertex_index", 1, np.int32)),
    }
    custom = mesh.attributes.get("custom_normal")
    raw_normals = None
    if custom and custom.data_type == "INT16_2D":
        raw_normals = digest(array(custom.data, "value", 2, np.int16))
    mesh.calc_loop_triangles()
    info = dict(vertices=len(xyz), faces=len(mesh.polygons), triangles=len(mesh.loop_triangles),
                matrix_world=matrix.tolist(), bounds_mm=extent(world), topology_sha256=topology,
                primary_uv=primary, uv_sha256=uv, custom_normals=mesh.has_custom_normals,
                custom_normals_sha256=raw_normals,
                corner_normals_sha256=digest(array(mesh.corner_normals, "vector", 3)),
                materials=[slot.name for slot in obj.material_slots],
                modifiers=[mod.type for mod in obj.modifiers])
    return info, world


def snapshot(path):
    path = path.resolve(strict=True)
    if path.suffix.lower() != ".blend":
        raise ValueError(f"Expected .blend input: {path}")
    if "FINISHED" not in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False):
        raise ValueError(f"Unable to open {path}")
    scene = bpy.context.scene
    units = scene.unit_settings
    mm = units.scale_length * 1000
    meshes, coords, cameras = {}, {}, {}
    for obj in scene.objects:
        if obj.type == "MESH":
            if obj.name in meshes:
                raise ValueError(f"Ambiguous mesh name: {obj.name}")
            meshes[obj.name], coords[obj.name] = mesh_info(obj, mm)
        elif obj.type == "CAMERA":
            cameras[obj.name_full] = dict(type=obj.data.type, lens_mm=obj.data.lens,
                                          ortho_scale=obj.data.ortho_scale,
                                          matrix_world=np.array(obj.matrix_world).tolist())
    paths = sorted(set(bpy.utils.blend_paths(absolute=True, packed=False)))
    images = [texture(im) for im in bpy.data.images if im.type not in {"RENDER_RESULT", "COMPOSITING"}]
    info = dict(source=str(path), sha256=file_hash(path), blender=bpy.app.version_string,
                scene=scene.name, frame=scene.frame_current, unit_system=units.system,
                exposure=scene.view_settings.exposure, view_transform=scene.view_settings.view_transform,
                mm_per_unit=mm, meshes=meshes, cameras=cameras,
                active_camera=scene.camera.name_full if scene.camera else None,
                materials=[mat.name_full for mat in bpy.data.materials], textures=images,
                external_paths=paths, unresolved_paths=[p for p in paths if not Path(p).exists()])
    return info, coords


def run(parser, action):
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.out.suffix.lower() != ".json" or args.out.exists():
        parser.error("--out must be a new .json file")
    try:
        report = action(args)
    except Exception as error:
        report = {"errors": [f"{type(error).__name__}: {error}"]}
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        stream.write(payload + "\n")
    print(args.out)
    if report.get("errors"):
        raise RuntimeError(" | ".join(report["errors"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    run(parser, lambda args: snapshot(args.input)[0])
