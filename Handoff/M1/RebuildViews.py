"""Rebuild the R16 camera reference from the project's ART-10 portable scene in Blender.

Run from the project root with --background --factory-startup --disable-autoexec.
Only Saved/M1/Views receives renders. No UE assets or deliverables are overwritten.
"""

from hashlib import sha256
from math import atan, cos, degrees, radians, sin, tan
from pathlib import Path
import json

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path.cwd()
SOURCE = ROOT / "SourceArt/Environments/XiaoFamily/ART10/HillCourt.glb"
OUT = ROOT / "Saved/M1/Views"
SHA = "b26ab2dafe731ec7fbafcaf7178933fd59cf90022c9888334bddae1be08cb2b9"
# R16 / Audit-60: free, at rest. UE centimetres in (X, Y, Z), pitch and yaw in degrees.
VIEWS = {
    "A": ((173.022, 630.598, 180.059), -11.0, -104.00, -200, (1000.72, 558.46)),
    "B": ((304.430, 476.469, 180.059), -11.0, -139.78, 130, (1110.49, 738.61)),
}


def require(result, msg):
    if not result:
        raise ValueError(msg)


def point(x, y, z):
    return Vector((x / 100, -y / 100, z / 100))


def bounds(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return [Vector(f(axis) for axis in zip(*pts)) for f in (min, max)]


def clay(obj, label, color):
    mat = bpy.data.materials.new(label)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Roughness"].default_value = 0.86
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def project(world):
    p = world_to_camera_view(scene, camera, world)
    require(p.z > 0 and 0 <= p.x <= 1 and 0 <= p.y <= 1, "Anchor outside frame")
    return (round(1920 * p.x, 2), round(1080 * (1 - p.y), 2))


require(bpy.app.background, "Use Blender in background mode")
require(sha256(SOURCE.read_bytes()).hexdigest() == SHA, "Unexpected ART-10 revision or LFS pointer")
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
objects = {o.parent.parent.name: o for o in scene.objects if o.type == "MESH"}
require(set(objects) == {"Court_12m", "TrainingPost", "RearStone_L", "RearStone_C", "RearStone_R"},
        "Expected the five ART-10 meshes")
for obj in list(scene.objects):
    if obj.type == "LIGHT":
        bpy.data.objects.remove(obj, do_unlink=True)
for name, obj in objects.items():
    color = {"Court_12m": (.38, .42, .45), "TrainingPost": (.55, .32, .12)}
    clay(obj, name, color.get(name, (.20, .24, .28)))
low, high = bounds(objects["Court_12m"])
require((high-low-Vector((12, 12, .24))).length < .001 and abs(high.z) < .001, "Court dimensions")
post = objects["TrainingPost"]
low, high = bounds(post)
base = Vector(((low.x+high.x)/2, (low.y+high.y)/2, low.z))
require((base-point(-32, -52, 0)).length < .001 and
        (high-low-Vector((.52, .52, 1.6))).length < .001, "Post pivot or scale")
transform = post.matrix_world.copy()

# A conservative collision proxy, not the character's silhouette.
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=.4, location=point(0, 350, 90))
proxy = bpy.context.object
proxy.name = "Capsule_R40_HH90"
for v in proxy.data.vertices:
    v.co.z += .5 if v.co.z > 0 else -.5
clay(proxy, "Clearance", (.065, .29, .34))
low, high = bounds(proxy)
require(abs(low.z) < .001 and abs(high.z-1.8) < .001, "Capsule height")

scene.world = bpy.data.worlds.new("Studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.49, .58, .67, 1)
bpy.ops.object.light_add(type="SUN", rotation=(.7, -.55, -.2))
sun = bpy.context.object.data
sun.energy = 3.1
sun.angle = .18
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.cycles.seed = 24
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
bpy.ops.object.camera_add()
camera = bpy.context.object
scene.camera = camera
camera.data.sensor_fit = "HORIZONTAL"
camera.data.clip_start = .08
# UE maintains the 4:3 reference vertical view in these 16:9 R16 captures.
camera.data.angle = 2 * atan(tan(radians(68) / 2) * (16 / 9) / (4 / 3))
report = {"art10_sha256": SHA, "horizontal_fov": round(degrees(camera.data.angle), 5)}
for name, (eye, pitch, yaw, post_y, expected) in VIEWS.items():
    pose = transform.copy()
    pose.translation += point(0, post_y, 0) - base
    post.matrix_world = pose
    a, p = radians(yaw), radians(pitch)
    camera.location = point(*eye)
    direction = Vector((cos(p)*cos(a), -cos(p)*sin(a), sin(p)))
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    low, high = bounds(post)
    foot = Vector(((low.x+high.x)/2, (low.y+high.y)/2, low.z))
    require((foot-point(0, post_y, 0)).length < .001, "Post position")
    anchor = project(foot)
    require((Vector(anchor)-Vector(expected)).length < .1, "Projection drift")
    report[name] = dict(eye_cm=eye, yaw=yaw, pitch=pitch, player=project(point(0, 350, 0)),
                        post=anchor, top=project(point(0, post_y, 160)))
    print("Projection", name, report[name], flush=True)
    scene.render.filepath = str(OUT / ("Blockout" + name + ".png"))
    bpy.ops.render.render(write_still=True)
(OUT / "projection.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
