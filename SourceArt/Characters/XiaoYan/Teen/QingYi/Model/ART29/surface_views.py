"""ART-29 FitB surface audit. Offline read-only inputs. No .blend output."""
from pathlib import Path
import hashlib, sys, json
import numpy as np
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
fit=json.loads((root/'Assembly/FitA/fit.json').read_text())
binding=Path(bpy.data.filepath)
assert hashlib.sha256(binding.read_bytes()).hexdigest()=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'
rig=bpy.data.objects['Armature']
sc=bpy.context.scene
assert len(rig.data.bones)==22
objects={o.name[3:]:o for o in sc.objects if o.type=='MESH' and o.name.startswith('QY_')}
parts=['Sleeve_R','Sleeve_L','Cuff_R','Cuff_L','Collar','Tail_L','FrontFlap','BackFlap','Tunic','Belt']
action_file,folder=[Path(x).resolve() for x in sys.argv[-2:]]
assert hashlib.sha256(action_file.read_bytes()).hexdigest()=='00ce5f2aeeedc6f017cab7239d47d175b84bde191cdb9ed25129c32104a944b6'
if __name__=='__main__':folder.mkdir(exist_ok=False)


def studio():
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=5
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=2
    sc.render.use_persistent_data=True
    sc.render.resolution_x,sc.render.resolution_y=480,540
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.film_transparent=False
    sc.world=bpy.data.worlds.new('TA10 Study')
    sc.world.color=(.15,.18,.22)
    cam=bpy.data.objects.new('Audit',bpy.data.cameras.new('Audit'))
    sc.collection.objects.link(cam)
    cam.data.type='ORTHO'
    sc.camera=cam
    for i,(loc,power) in enumerate([((-2,-3,4),270),((3,-2,2.3),130),((1,1,3),155)]):
        light=bpy.data.objects.new(str(i),bpy.data.lights.new(str(i),'AREA'))
        sc.collection.objects.link(light)
        light.data.energy,light.data.size=power,2.2
        light.location=loc
        light.rotation_euler=(Vector((0,0,1.2))-light.location).to_track_quat('-Z','Y').to_euler()


def pose(dodge):
    rig.animation_data_clear()
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    if dodge:
        with bpy.data.libraries.load(str(action_file),link=False) as (src,dst):
            dst.actions=['A_QY_DodgeRight']
        ad=rig.animation_data_create()
        ad.action=dst.actions[0]
        ad.action_slot=ad.action.slots[0]
        sc.frame_set(8,subframe=.8)
    bpy.context.view_layer.update()
    dep=bpy.context.evaluated_depsgraph_get()
    a,b=objects['Tunic'],objects['Sleeve_R']
    lookup={v.co[:]:v.index for v in a.data.vertices}
    pairs=[(lookup[v.co[:]],v.index) for v in b.data.vertices if v.co[:] in lookup]
    assert len(pairs)==156
    left,right=[o.evaluated_get(dep).data.vertices for o in (a,b)]
    assert max((left[i].co-right[j].co).length for i,j in pairs)<1.e-6
    return np.mean([left[i].co[:] for i,j in pairs],axis=0)


def cameras(dodge):
    center=pose(dodge)
    if dodge:
        return dict(DodgeBack=(center,(-.75,1,.12),.47),DodgeFront=(center,(-.9,-1,.12),.47))
    return dict(RestArm=(center,(-.75,1,.12),.47),
                Collar=((0,.008,1.419),(-.42,1,.18),.237),
                Waist=((0,.015,1.067),(-.16,1,.15),.346),
                Tail=((.165,-.06,.774),(0,1,.21),.657),
                BeltFront=((.035,-.045,1.065),(.4,-1,.14),.373))


def aim(target,direction,span):
    cam=sc.camera
    cam.location=Vector(target)+Vector(direction).normalized()*3
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span
    bpy.context.view_layer.update()


def make_mode(src,mode):
    if mode=='1Lit':return src
    mat=src.copy()
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface']
    geo=nodes.new('ShaderNodeNewGeometry')
    bs=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    if mode=='3FlatLit':
        if bs:
            for name in ['Normal','Metallic','Roughness']:
                for l in list(bs.inputs[name].links):mat.node_tree.links.remove(l)
            bs.inputs['Metallic'].default_value=0
            bs.inputs['Roughness'].default_value=.78
        return mat
    if mode=='4Clay':
        diff=nodes.new('ShaderNodeBsdfDiffuse')
        diff.inputs[0].default_value=(.45,.45,.45,1.)
        link(diff.outputs[0],out)
        return mat
    emis=nodes.new('ShaderNodeEmission')
    link(emis.outputs[0],out)
    dest=emis.inputs[0]
    if mode=='2Color':
        color=bs.inputs['Base Color'] if bs else None
        if color and color.is_linked:link(color.links[0].from_socket,dest)
        else:dest.default_value=color.default_value if color else mat.diffuse_color
    elif mode=='5Normals':
        op=nodes.new('ShaderNodeVectorMath')
        op.operation='MULTIPLY_ADD'
        link(geo.outputs['Normal'],op.inputs[0])
        op.inputs[1].default_value=op.inputs[2].default_value=(.5,.5,.5)
        link(op.outputs[0],dest)
    else:
        mix=nodes.new('ShaderNodeMixRGB')
        mix.inputs[1].default_value=(.055,.12,.19,1.)
        mix.inputs[2].default_value=(1,.065,.018,1.)
        link(geo.outputs['Backfacing'],mix.inputs[0])
        link(mix.outputs[0],dest)
    return mat


def render():
    studio()
    preset=sc.view_settings.view_transform
    slots=[(slot,slot.material) for ob in sc.objects if ob.type=='MESH' for slot in ob.material_slots if slot.material]
    for dodge in (False,True):
        views=cameras(dodge)
        for mode in ['1Lit','2Color','3FlatLit','4Clay','5Normals','6Reverse']:
            mats={src:make_mode(src,mode) for src in set(src for _,src in slots)}
            for slot,src in slots:slot.material=mats[src]
            raw=mode in ('2Color','5Normals','6Reverse')
            sc.view_settings.view_transform='Standard' if raw else preset
            sc.cycles.samples=3 if raw else 5
            sc.cycles.use_denoising=not raw
            for label,view in views.items():
                aim(*view)
                sc.render.filepath=str(folder/(label+'_'+mode+'.png'))
                bpy.ops.render.render(write_still=True)
    print('TA10 view transform',preset)


if __name__=='__main__':render()
