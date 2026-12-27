"""ART-29 full body inspection. Blender 5.3, empty scene, offline. No edits to GLB."""
import argparse
from pathlib import Path
import math
import json
import hashlib
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix


def inspect(ob):
    mesh = ob.data
    xyz = np.asarray([ob.matrix_world @ v.co for v in mesh.vertices])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    islands = []
    for v in bm.verts:
        if v.tag:
            continue
        v.tag = True
        pending = [v]
        count = 0
        while pending:
            current = pending.pop()
            count += 1
            for edge in current.link_edges:
                n = edge.other_vert(current)
                if not n.tag:
                    n.tag = True
                    pending.append(n)
        islands.append(count)
    stats = dict(vertices=len(xyz), faces=len(mesh.polygons), triangles=len(mesh.loop_triangles),
                 islands=len(islands), largest_islands=sorted(islands, reverse=True)[:10],
                 nonmanifold_edges=sum(not e.is_manifold for e in bm.edges),
                 boundary_edges=sum(e.is_boundary for e in bm.edges),
                 degenerate_faces=sum(f.calc_area() <= 1e-13 for f in bm.faces),
                 inconsistent_winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
                 bounds=[xyz.min(0).tolist(), xyz.max(0).tolist()],
                 uv_layers=len(mesh.uv_layers), materials=len(mesh.materials))
    bm.free()
    uv = np.array([v.uv for v in mesh.uv_layers.active.data])
    assert np.isfinite(xyz).all() and np.isfinite(uv).all()
    stats['uv_bounds'] = [uv.min(0).tolist(), uv.max(0).tolist()]
    stats['images'] = {n.image.name: [*n.image.size, n.image.colorspace_settings.name,
                                       bool(n.image.packed_file)]
                       for mat in mesh.materials for n in mat.node_tree.nodes
                       if n.type == 'TEX_IMAGE'}
    return stats, xyz


def review_materials(ob, grey):
    # Compare relief to albedo. Exclude normal, metallic and roughness maps for both passes.
    for slot in ob.material_slots:
        mat = slot.material.copy()
        slot.material = mat
        tree = mat.node_tree
        bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        base = bsdf.inputs['Base Color']
        assert base.is_linked
        source = base.links[0].from_socket
        surface = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface']
        diffuse = tree.nodes.new('ShaderNodeBsdfDiffuse')
        if grey:
            diffuse.inputs['Color'].default_value = (.49, .49, .49, 1)
        else:
            tree.links.new(source, diffuse.inputs['Color'])
        tree.links.new(diffuse.outputs[0], surface)


def register(ob, p, stats, refine, out):
    assert stats['run_id'] == 'efcdb205-19a2-43a9-a772-8130ca0a1fc5'
    h = float(np.ptp(p[:,2]))
    scale = 1.74/h
    transform = Matrix.Translation((0, 0, -p[:,2].min()*scale)) @ Matrix.Rotation(-math.pi/2, 4, 'Z') @ Matrix.Scale(scale, 4)
    ob.matrix_world = transform @ ob.matrix_world
    bpy.context.view_layer.update()
    stats['normalized'] = dict(uniform_scale=scale, matrix=[list(row) for row in transform],
                               ground=0, crown=1.74)
    return Vector((0,0,.87)), 1.89


def studio(target, span, size, samples):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 2
    scene.cycles.use_denoising = True
    scene.cycles.seed = 28
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('Neutral slate')
    scene.world.color = (0.28, 0.305, 0.34)
    camera = bpy.data.cameras.new('Review ortho')
    camera.type = 'ORTHO'
    camera.ortho_scale = span
    camera.clip_start = 0.005
    scene.camera = camera_object = bpy.data.objects.new('Orthographic', camera)
    scene.collection.objects.link(camera_object)
    # Distances scale with the subject. Only the camera moves between views.
    for name, pos, energy, width in [
        ('Key', (-1.5, -1.8, 2.2), 245, 2.3),
        ('Fill', (1.6, -1.2, .65), 95, 2.2),
        ('Rear', (.45, 1.8, 1.6), 215, 2.0),
    ]:
        lamp = bpy.data.lights.new(name, 'AREA')
        lamp.energy = energy * .49 * span**2
        lamp.shape = 'DISK'
        lamp.size = width * span
        ob = bpy.data.objects.new(name, lamp)
        scene.collection.objects.link(ob)
        ob.location = target + Vector(pos) * span
        ob.rotation_euler = (target - ob.location).to_track_quat('-Z', 'Y').to_euler()
    return scene


def shoot(scene, target, span, folder, label, degrees):
    theta = math.radians(degrees)
    ob = scene.camera
    ob.location = target + Vector((math.sin(theta), -math.cos(theta), 0)) * (4 * span)
    ob.rotation_euler = (target - ob.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(folder / (label + '.png'))
    bpy.ops.render.render(write_still=True)


VIEWS = [('01_Front', 0), ('02_Left38', 38), ('03_Right38', -38),
         ('04_Left', 90), ('05_Right', -90), ('06_Back', 180)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('batch', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--preview', action='store_true')
    ap.set_defaults(refine=False)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    batch = args.batch.resolve(strict=True)
    spec = json.loads((batch / 'manifest.json').read_text(encoding='utf8'))
    glb = batch / 'original.glb'
    assert hashlib.sha256(glb.read_bytes()).hexdigest() == spec['output']['sha256']
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    ob, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    stats, p = inspect(ob)
    stats['sha256'] = spec['output']['sha256']
    stats['blender'] = bpy.app.version_string
    stats['run_id'] = spec['output']['run_id']
    if args.preview:
        target = Vector((p.min(0) + p.max(0)) / 2)
        span = max(np.ptp(p, axis=0)) * 1.14
    else:
        target, span = register(ob, p, stats, args.refine, out)
    stats['camera_center'] = list(target)
    stats['span'] = float(span)
    (out / 'mesh.json').write_text(json.dumps(stats, indent=2) + '\n', encoding='utf8')
    scene = studio(target, span, 480 if args.preview else 1280, 2 if args.preview else 5)
    scene.render.resolution_x = 768
    for grey in ([False] if args.preview else [False, True]):
        review_materials(ob, grey)
        for name, deg in VIEWS:
            if args.preview and deg in (38, -38):
                continue
            shoot(scene, target, span, out, name + ('_Clay' if grey else '_Base'), deg)
        # Perspective review only. No UE gameplay camera or gameplay map is implied.
        cam = scene.camera
        cam.data.type = 'PERSP'
        cam.data.lens = 45
        scene.render.resolution_x, scene.render.resolution_y = 1280, 800
        for label, pos, aim in [('07_Free',(1.12,3.72,1.82),(0,0,.928)),
                                ('08_Shoulder',(.50,1.29,1.79),(.18,0,1.45))]:
            cam.location = pos
            cam.rotation_euler = (Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath = str(out / (label + ('_Clay.png' if grey else '_Base.png')))
            bpy.ops.render.render(write_still=True)
        cam.data.type = 'ORTHO'
        scene.render.resolution_x, scene.render.resolution_y = 768, 1280


if __name__ == '__main__':
    main()
