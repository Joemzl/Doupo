"""Run offline in Blender 5.3 with --factory-startup --disable-autoexec.
Only writes to a previously absent subdirectory of this Workflow folder.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
PORTS = {'main_view':(0,-1,0), 'back_view':(0,1,0),
         'left_view':(1,0,0), 'right_view':(-1,0,0)}

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def require(ok, why):
    if not ok:
        raise ValueError(why)

def bounds(points):
    return [Vector(op(p[i] for p in points) for i in range(3)) for op in (min,max)]

def flat_material(m):
    # Preserve each V03 per-face linear colour. Soft camera-space key,
    # no baked shadows, highlights, linked shaders or sampled lights.
    color = tuple(m.diffuse_color)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    make = nt.nodes.new
    link = nt.links.new
    normal = make('ShaderNodeNewGeometry').outputs['Normal']
    transform = make('ShaderNodeVectorTransform')
    transform.vector_type = 'NORMAL'
    transform.convert_from, transform.convert_to = 'WORLD', 'CAMERA'
    link(normal,transform.inputs[0])
    key = make('ShaderNodeVectorMath')
    key.operation = 'DOT_PRODUCT'
    key.inputs[1].default_value = Vector((-.46,.62,.64)).normalized()
    link(transform.outputs[0],key.inputs[0])
    lift = make('ShaderNodeMath')
    lift.operation = 'MULTIPLY_ADD'
    lift.inputs[1].default_value = .52
    lift.inputs[2].default_value = .69
    link(key.outputs['Value'],lift.inputs[0])
    shader = make('ShaderNodeEmission')
    shader.inputs[0].default_value = color
    link(lift.outputs[0],shader.inputs[1])
    link(shader.outputs[0],make('ShaderNodeOutputMaterial').inputs[0])

def main():
    parser = argparse.ArgumentParser()
    for key in ('source','sha256','version','out','concept','revision'):
        parser.add_argument('--'+key,required=True)
    parser.add_argument('--marker', default='SashTail')
    parser.add_argument('--side', choices=('left','right'), default='left')
    parser.add_argument('--meters-per-unit',type=float,default=1.)
    parser.add_argument('--height-cm',type=float,default=175.024)
    parser.add_argument('--head-bone',default='head')
    parser.add_argument('--hair',default=r'(?:Cap|Lock)(?:\.\d+)?')
    parser.add_argument('--size',type=int,default=1024)
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    src,concept=Path(a.source).resolve(),Path(a.concept).resolve()
    require(re.fullmatch('V[0-9]+',a.version),'expected version Vnn')
    require(re.fullmatch(a.version+r'(?:_[a-zA-Z0-9-]+)?',a.out),'output must begin with version')
    out=ROOT/a.out
    require(not out.exists(),'refuse existing output, including partial runs')
    require(src.stem.lower().endswith('_'+a.version.lower()) and src.suffix=='.blend','version mismatch')
    require(digest(src)==a.sha256.lower(),'source SHA-256 mismatch')
    require(512<=a.size<=2048 and a.size%8==0,'invalid resolution')
    require(a.meters_per_unit>0 and a.height_cm>0,'invalid scale')
    concept_sha=digest(concept)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    require(not bpy.data.libraries,'linked data unsupported')
    require(s.unit_settings.system=='METRIC' and abs(s.unit_settings.scale_length-a.meters_per_unit)<1e-6,'unit mismatch')
    meshes={o.name:o for o in s.objects if o.type=='MESH'}
    require(a.marker in meshes and all(not o.modifiers and not o.animation_data for o in meshes.values()),'need static editable meshes and marker')
    for o in meshes.values():
        if o.data.shape_keys:
            require(not o.data.shape_keys.animation_data,'animated shape keys')
            for key in list(o.data.shape_keys.key_blocks)[1:]:
                key.value=0
        require(o.data.materials and all(m and m.diffuse_color[3]==1 for m in o.data.materials),'requires opaque constant material slots')
    bpy.context.view_layer.update()
    pts={n:[o.matrix_world@v.co for v in o.data.vertices] for n,o in meshes.items()}
    def box(group):
        return bounds([p for n in group for p in pts[n]])
    head=[n for n,o in meshes.items() if o.get('bone')==a.head_bone]
    hair=[n for n in head if re.fullmatch(a.hair,n)]
    require(0<len(hair)<len(head)<len(meshes),'head / hair grouping failed')
    lo,hi=box(meshes)
    H=hi.z-lo.z
    require(abs(H*a.meters_per_unit*100-a.height_cm)<.1 and abs(lo.z*a.meters_per_unit)<.002,'height or floor mismatch')
    mark=sum(pts[a.marker],Vector())/len(pts[a.marker])
    require(mark.x*(1 if a.side=='left' else -1)>H*.01,'wrong asymmetric marker side')
    require('Face' in head and 'Iris' in head and box(['Iris'])[0].y<box(['Face'])[0].y+H*.02,'expected face forward -Y')
    # New camera and world in memory only. No source save.
    for m in {m for o in meshes.values() for m in o.data.materials}:
        flat_material(m)
    world=bpy.data.worlds.new('Neutral')
    if world.node_tree is None:
        world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.53,.53,.53,1.)
    bg.inputs[1].default_value=1.
    s.world=world
    cam=bpy.data.objects.new('Ortho',bpy.data.cameras.new('Ortho'))
    s.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.clip_start=H*.01
    cam.data.clip_end=H*10
    s.camera=cam
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=12
    s.render.dither_intensity=0
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=False
    s.cycles.seed=25
    s.render.resolution_x=s.render.resolution_y=a.size
    s.render.resolution_percentage=100
    s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
    s.render.use_border=s.render.use_compositing=s.render.use_sequencer=False
    s.render.film_transparent=s.render.use_stamp=False
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.view_settings.view_transform='Standard'
    s.view_settings.look='None'
    s.view_settings.exposure=0
    s.view_settings.gamma=1
    info=dict(schema=1,asset='XiaoYan_Teen_QingYi',period='M1 / 1-3',version=a.version,
              purpose='Reverse study only. Not concept approval or generation authorization.',
              license='Project internal review only',revision=a.revision,source=src.name,
              source_sha256=digest(src),concept=concept.name,concept_sha256=concept_sha,
              renderer_lf_sha256=hashlib.sha256(Path(__file__).read_text(encoding='utf8').encode()).hexdigest(),blender=bpy.app.version_string,
              size=a.size,meters_per_unit=a.meters_per_unit,height_cm=H*a.meters_per_unit*100,
              floor=lo.z,mesh_count=len(meshes),pose='source basis, all non-basis shape weights zero',
              forward='-Y',up='+Z',actor_left='+X',marker=a.marker,side=a.side,
              marker_center=list(mark),head_bone=a.head_bone,hair_pattern=a.hair,
              ports=list(PORTS),sets={})
    out.mkdir()
    head_low,head_high=box(head)
    head_center=(head_high+head_low)*.5
    head_scale=max(head_high-head_low)/.88
    for name,group in [('Full',list(meshes)),('Head',head),('Hair',hair),('EyeCheck',head)]:
        folder=out/name
        folder.mkdir()
        for n,o in meshes.items():
            o.hide_render=n not in group
        center,scale=head_center,head_scale
        if name=='Full':
            center=Vector((0,0,(hi.z+lo.z)*.5))
            scale=max(H,2*abs(lo.x),2*abs(hi.x),2*abs(lo.y),2*abs(hi.y))/.88
        cam.data.ortho_scale=scale
        views=PORTS
        if name=='EyeCheck':
            t=math.radians(38)
            views={'left38':(math.sin(t),-math.cos(t),0),'right38':(-math.sin(t),-math.cos(t),0)}
        meta=dict(center=list(center),ortho_scale=scale,parts=sorted(group),views={})
        info['sets'][name]=meta
        for port,xyz in views.items():
            direction=Vector(xyz)
            cam.location=center+direction*(H*3)
            cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
            bpy.context.view_layer.update()
            right=cam.matrix_world.to_3x3()@Vector((1,0,0))
            up=cam.matrix_world.to_3x3()@Vector((0,1,0))
            require(up.z>.9999,'camera rolled')
            if port in ('left_view','right_view'):
                require(right.y*(1 if port=='left_view' else -1)>.999,'side view swapped')
            margin=max(abs((p-center).dot(right)) for n in group for p in pts[n])/scale
            require(margin<.49,'subject would clip')
            image=folder/(port+'.png')
            s.render.filepath=str(image)
            bpy.ops.render.render(write_still=True)
            meta['views'][port]=dict(file=image.relative_to(out).as_posix(),sha256=digest(image),
                                    camera_direction_from_center=list(direction),screen_right=list(right),
                                    marker_u=(.5+(mark-center).dot(right)/scale if name=='Full' else None))
    require(digest(src)==info['source_sha256'] and digest(concept)==concept_sha,'input changed')
    with (out/'manifest.json').open('x',encoding='utf8') as f:
        json.dump(info,f,indent=2,ensure_ascii=False)
        f.write('\n')

main()
