"""Pair static character studies in the *same* Blender scene, without saving either source."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

VIEWS = {"front": 0, "left38": 38, "right38": -38, "left90": 90, "right90": -90}


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def load(path, camera_name):
    if "FINISHED" not in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False):
        raise ValueError(f"Could not open {path}")
    s = bpy.context.scene
    cam = s.objects.get(camera_name) if camera_name else s.camera
    if cam is None or cam.type != "CAMERA" or cam.data.type != "ORTHO":
        raise ValueError("Select a front orthographic camera with --camera")
    if len(s.view_layers) != 1 or s.view_layers[0].material_override:
        raise ValueError("Use a single studio layer with no material override")
    if cam.data.dof.use_dof or s.render.pixel_aspect_x != s.render.pixel_aspect_y:
        raise ValueError("Use square pixels and disable depth of field in the comparison scene")
    if cam.matrix_world.to_3x3().col[1].normalized().dot(Vector((0, 0, 1))) < .999999:
        raise ValueError("Front camera must be upright, looking horizontally, world Z up")
    if any(c.hide_render for c in s.collection.children_recursive):
        raise ValueError("Remove hidden render collections in both studio copies")
    meshes = []
    for obj in s.view_layers[0].objects:
        if obj.hide_render or obj.type in {"LIGHT", "CAMERA"}:
            continue
        if obj.type == "EMPTY" and not obj.is_instancer:
            continue
        if obj.type != "MESH" or obj.modifiers or obj.data.shape_keys or obj.is_instancer or obj.constraints:
            raise ValueError(f"Expected only static meshes in the studio: {obj.name}")
        if obj.parent or obj.animation_data or obj.data.animation_data:
            raise ValueError(f"Use unparented static meshes: {obj.name}")
        meshes.append(obj)
    if not meshes or not any(o.type == "LIGHT" and not o.hide_render for o in s.view_layers[0].objects):
        raise ValueError("No subject or studio lights")
    for im in bpy.data.images:
        if im.users and (im.source in {"MOVIE", "SEQUENCE", "TILED"} or
                         (im.source == "FILE" and not im.packed_file)):
            raise ValueError(f"Pack external images in a working copy first: {im.name}")
    if bpy.data.libraries:
        raise ValueError("Use self-contained .blend files for this static check")
    return s, cam, sorted(meshes, key=lambda o: o.name)


def matrix(obj):
    return [[round(float(x), 7) for x in row] for row in obj.matrix_world]


def studio(s, cam, meshes):
    lights = []
    for light in s.view_layers[0].objects:
        if light.type == "LIGHT" and not light.hide_render:
            data = light.data
            lights.append([light.name, matrix(light), data.type, list(data.color), data.energy,
                           getattr(data, "size", None), getattr(data, "shape", None)])
    return dict(subject=[(o.name if len(meshes) > 1 else "*", matrix(o)) for o in meshes],
                unit_m=s.unit_settings.scale_length, lights=sorted(lights),
                front=matrix(cam), lens=cam.data.lens, span=cam.data.ortho_scale,
                shift=[cam.data.shift_x, cam.data.shift_y], clip=[cam.data.clip_start, cam.data.clip_end],
                exposure=s.view_settings.exposure, gamma=s.view_settings.gamma,
                view=s.view_settings.view_transform, look=s.view_settings.look, frame=s.frame_current)


def take(s, cam, args, stage, proof):
    neutral = bpy.data.materials.new("Audit clay")
    bs = next(node for node in neutral.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (.43, .43, .43, 1)
    bs.inputs["Roughness"].default_value = .75
    bs.inputs["Specular IOR Level"].default_value = .15
    layer = s.view_layers[0]
    for mode in ("lit", "clay"):
        layer.material_override = neutral if mode == "clay" else None
        for name, pose in proof["poses"].items():
            cam.matrix_world = Matrix(pose)
            bpy.context.view_layer.update()
            if s.camera != cam or any(abs(x - y) > 1e-5 for a, b in zip(matrix(cam), pose)
                                      for x, y in zip(a, b)):
                raise ValueError("Camera constrained or animated")
            path = args.out / f"{stage}_{mode}_{name}.png"
            if path.exists():
                raise FileExistsError(path)
            s.render.filepath = str(path)
            if "FINISHED" not in bpy.ops.render.render(write_still=True):
                raise RuntimeError(f"Cancelled: {path.name}")
            proof["frames"][path.name] = sha(path)
    layer.material_override = None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("before", "after", "concept", "out"):
        p.add_argument("--" + key, type=lambda a: Path(a).resolve(), required=True)
    p.add_argument("--camera", help="Front camera in both files. Defaults to active.")
    p.add_argument("--pivot", nargs=3, type=float, help="Orbit pivot in world Blender units")
    p.add_argument("--size", type=int, default=1200)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--rear", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.out.exists():
        raise FileExistsError(f"Use a new output directory: {args.out}")
    if not 128 <= args.size <= 8192 or args.samples < 1:
        raise ValueError("Use 128–8192 px and positive samples")
    for path in (args.before, args.after):
        if path.suffix.lower() != ".blend" or not path.is_file():
            raise ValueError(f"Missing .blend: {path}")
    digests = {k: sha(getattr(args, k)) for k in ("before", "after", "concept")}
    post, camera, after = load(args.after, args.camera)
    check = studio(post, camera, after)
    names = [o.name for o in after]
    s, cam, before = load(args.before, args.camera)
    config = studio(s, cam, before)
    mismatch = [k for k, v in config.items() if v != check[k]]
    if mismatch:
        raise ValueError(f"Different studio or subject settings: {mismatch}")
    if cam.constraints or cam.parent or cam.animation_data or cam.data.animation_data:
        raise ValueError("Use a fixed front camera")
    # Append only the checked post-edit meshes. Both stages use the exact same world,
    # light shaders, camera, view transform, render settings and view layer.
    with bpy.data.libraries.load(str(args.after), link=False) as (src, dst):
        dst.objects = names
    edited = dst.objects
    if not all(edited):
        raise ValueError("Mesh unavailable on append")
    s.camera = cam
    r = s.render
    r.engine = "CYCLES"
    r.resolution_x = r.resolution_y = args.size
    r.resolution_percentage = 100
    r.use_border = r.use_stamp = r.use_compositing = r.use_sequencer = False
    r.use_motion_blur = r.use_multiview = r.film_transparent = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    s.cycles.samples = args.samples
    s.cycles.use_animated_seed = False
    s.cycles.seed = 16
    front = cam.matrix_world.copy()
    pivot = Vector(args.pivot or (0, 0, 0))
    if not all(math.isfinite(x) for x in pivot):
        raise ValueError("Nonfinite pivot")
    angles = dict(VIEWS)
    if args.rear:
        angles["rear"] = 180
    poses = {}
    for name, degree in angles.items():
        orbit = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degree), 4, "Z") @ Matrix.Translation(-pivot)
        poses[name] = [list(row) for row in orbit @ front]
    proof = dict(schema=1, blender=bpy.app.version_string, size=args.size, samples=args.samples,
                 sha256=digests, studio=config, pivot=list(pivot), poses=poses, frames={})
    args.out.mkdir(parents=True, exist_ok=False)
    take(s, cam, args, "before", proof)
    for obj in before:
        bpy.data.objects.remove(obj, do_unlink=True)
    for obj in edited:
        s.collection.objects.link(obj)
    bpy.context.view_layer.update()
    if sorted(matrix(o) for o in edited) != sorted(pose for _, pose in config["subject"]):
        raise ValueError("Subject transformed during append")
    take(s, cam, args, "after", proof)
    if any(sha(getattr(args, k)) != v for k, v in digests.items()):
        raise RuntimeError("Input changed during rendering")
    with (args.out / "manifest.json").open("x", encoding="utf8") as output:
        json.dump(proof, output, ensure_ascii=False, indent=2, allow_nan=False)
    print(f"Captured {len(proof['frames'])} matched frames in {args.out}")


if __name__ == "__main__":
    main()
