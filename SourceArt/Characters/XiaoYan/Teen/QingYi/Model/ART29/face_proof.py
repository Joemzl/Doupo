"""ART-29 Wear B face and collar trial, private Blender copy only."""
import bpy,numpy as np,math,runpy,sys,hashlib,json,time
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
obs=bpy.data.objects
rig=obs['Armature']
root=Path(__file__).resolve().parent
head=obs['QY_Head_H35']
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(Path(bpy.data.filepath))=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'
poses=Path(sys.argv[-2])
out=Path(sys.argv[-1]).resolve()
out.mkdir(exist_ok=False)
scene=bpy.context.scene
tool=runpy.run_path(str(root/'face_wear.py'))
prep,color,stats,uv,coords=[tool[k] for k in ('prep','color','stats','uv','coords')]
from collections import Counter
cold=json.loads(poses.read_bytes())
assert digest(poses)=='18cda2153e25c5e91b0056745ae9ebcdabb0e172792d402f672e90eb423dba4c'
to_bl=Matrix(((0,-.01,0,0),(-.01,0,0,0),(0,0,.01,0),(0,0,0,1)))
def ue(p):return Matrix.LocRotScale(Vector(p[:3]),Quaternion(p[3:]),None)
def pose(i,tilt=None):
    pose=cold['A_QY_Idle'][str(round(i/30,9))]
    world={p.name:to_bl@ue(pose[p.name])@ue(cold['rest'][p.name]).inverted()@to_bl.inverted()@p.bone.matrix_local for p in rig.pose.bones}
    for p in rig.pose.bones:
        mat=world[p.name]
        if p.parent:mat=p.parent.bone.matrix_local@world[p.parent.name].inverted()@mat
        mat=p.bone.matrix_local.inverted()@mat
        if tilt is not None:mat=Matrix.Rotation(math.radians(tilt if p.name=='head' else 0),4,'X')
        p.rotation_mode='QUATERNION'
        p.rotation_quaternion=mat.to_quaternion()
        p.location=mat.translation
    for n in rig.keys():
        if n.startswith(('Test_','Look')):rig[n]=0.
    rig['Blink']=float(max(0,1-abs(i-6)/2))
    t=math.pi*max(i-10,0)/12
    yaw,pitch=math.radians(15*math.sin(t)),math.radians(-10*math.sin(t*2))
    cz,sz,cx,sx=math.cos(yaw),math.sin(yaw),math.cos(pitch),math.sin(pitch)
    for k,a in zip(('00','01','02','10','11','12','21','22'),((cz-1)/.04,-sz*cx/.26,sz*sx/.05,sz/.26,(cz*cx-1)/.06,-cz*sx/.18,sx/.18,(cx-1)/.02)):
        rig['Look'+k]=a
    rig.update_tag()
    bpy.context.view_layer.update()
cam=bpy.data.objects.new('ProbeCam',bpy.data.cameras.new('ProbeCam'))
scene.collection.objects.link(cam)
scene.camera=cam
def camera(angle,arm=False):
    a=math.radians(angle)
    h=rig.pose.bones['head'].head
    cam.location=h+Vector((1.4*math.sin(a),-1.4*math.cos(a),.11))
    aim=h+Vector((0,0,.04))
    if arm:
        aim=Vector((-.25,0,1.22))
        cam.location=aim+Vector((-.35,-1.4,-.21))
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.angle=math.radians(21)
    bpy.context.view_layer.update()
meshes=[o for o in scene.objects if o.type=='MESH' and max(v.co.z for v in o.data.vertices)>1.018]
def trace(i,angles):
    pose(i)
    dep=bpy.context.evaluated_depsgraph_get()
    pts,tris,names=[],[],[]
    for o in meshes:
        m=o.evaluated_get(dep).data
        if max(v.co.z for v in m.vertices)<1.47:continue
        offset=len(pts)
        pts.extend([tuple(v.co) for v in m.vertices])
        for p in m.polygons:
            tris.append(tuple(offset+v for v in p.vertices))
            names.append(o.name)
    tree=BVHTree.FromPolygons(pts,tris)
    result={}
    for angle in angles:
        camera(angle)
        mat=cam.matrix_world.to_3x3()
        k=math.tan(cam.data.angle/2)/384
        hits=Counter()
        for iy in range(320,462):
            left=mat@Vector((k*(190.5-384),k*(383.5-iy),-1))
            dx=mat@Vector((k,0,0))
            for ix in range(400):
                idx=tree.ray_cast(cam.location,left+ix*dx)[2]
                if idx is not None:hits[names[idx]]+=1
        result[str(angle)]=dict(hits)
        print('TRACE',i,angle,[sum(v for n,v in hits.items() if n.startswith(t)) for t in ('Sclera','Lid','Iris','OrbitalWall','Rim')],flush=True)
    return result

def setup():
    scene.render.engine='CYCLES'
    scene.cycles.samples=4
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=1
    scene.cycles.device='CPU'
    scene.render.resolution_x=scene.render.resolution_y=768
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='Standard'
    scene.world=bpy.data.worlds.new('Soft')
    scene.world.color=(.085,.11,.155)
    for pos,energy,col in [((-.9,-1.3,2.14),80,(1.,.92,.82)),((1.15,-.65,1.75),22,(.47,.66,1.)),((.6,.8,2.2),48,(.48,.67,1.))]:
        l=bpy.data.lights.new('box','AREA')
        l.energy=energy*.33;l.size=1.2;l.color=col
        ob=bpy.data.objects.new('box',l)
        scene.collection.objects.link(ob)
        ob.location=pos
        ob.rotation_euler=(Vector((0,0,1.49))-ob.location).to_track_quat('-Z','Y').to_euler()
    for o in obs:
        if o.type=='MESH':o.hide_render=o not in meshes
    for o in meshes:
        m=o.data
        iris=m.color_attributes.get('IrisColor')
        attr=m.color_attributes.new(name='FitColor',type='BYTE_COLOR',domain='CORNER')
        for p in m.polygons:
            mat=m.materials[p.material_index]
            if mat.name.startswith('tripo_'):continue
            for i in p.loop_indices:
                attr.data[i].color=iris.data[i if iris.domain=='CORNER' else m.loops[i].vertex_index].color if iris else mat.diffuse_color
        v=m.color_attributes.new(name='UEPreview',type='FLOAT_COLOR',domain='CORNER')
        # Simulate the Wear importer reading exported vertex bytes directly as linear.
        for i,c in enumerate(attr.data):v.data[i].color=c.color_srgb[:]

def revise():
    for o in meshes:
        prep(o)
        m=o.data
        attr=m.color_attributes['FitColor']
        v=m.color_attributes['UEPreview']
        for p in m.polygons:
            mat=m.materials[p.material_index]
            if mat.name.startswith('tripo_'):continue
            for i in p.loop_indices:
                color(o,p,i,mat,attr)
                v.data[i].color=attr.data[i].color_srgb[:]
    bpy.context.view_layer.update()

def surface(mode):
    for mat in {mat for o in meshes for mat in o.data.materials}:
        mat.use_nodes=True
        nt=mat.node_tree
        nt.nodes.clear()
        make=nt.nodes.new
        link=nt.links.new
        outnode=make('ShaderNodeOutputMaterial')
        if mode=='Normal':
            n=make('ShaderNodeNewGeometry')
            remap=make('ShaderNodeVectorMath')
            remap.operation='MULTIPLY_ADD'
            remap.inputs[1].default_value=(.5,.5,.5)
            remap.inputs[2].default_value=(.5,.5,.5)
            link(n.outputs['Normal'],remap.inputs[0])
            c=remap.outputs[0]
        elif mode=='Check':
            n=make('ShaderNodeUVMap');n.uv_map='Zone'
            checker=make('ShaderNodeTexChecker')
            checker.inputs[1].default_value=(.025,.085,.14,1.)
            checker.inputs[2].default_value=(.68,.82,.86,1.)
            checker.inputs['Scale'].default_value=96
            link(n.outputs[0],checker.inputs[0])
            mask=make('ShaderNodeVertexColor')
            mask.layer_name='InspectZone'
            mix=make('ShaderNodeMixRGB')
            mix.inputs[1].default_value=(.22,.22,.22,1.)
            link(mask.outputs['Color'],mix.inputs[0])
            link(checker.outputs[0],mix.inputs[2])
            c=mix.outputs[0]
        elif mat.name.startswith('tripo_'):
            node=make('ShaderNodeTexImage')
            node.image=next(im for im in bpy.data.images if im.name.startswith('Color_') and ('5def688b' in mat.name)==('5def688b' in im.name))
            c=node.outputs[0]
        else:
            node=make('ShaderNodeVertexColor')
            node.layer_name='UEPreview'
            c=node.outputs[0]
        if mode in ('Lit','Check'):
            bs=make('ShaderNodeBsdfPrincipled')
            bs.inputs['Roughness'].default_value=.78
            bs.inputs['Specular IOR Level'].default_value=.18
        else:bs=make('ShaderNodeEmission')
        link(c,bs.inputs[0]);link(bs.outputs[0],outnode.inputs[0])
def render(prefix,mode,j,angle,tilt=None,arm=False):
    pose(j,tilt)
    camera(angle,arm)
    scene.render.filepath=str(out/(prefix+'_'+mode+'.png'))
    bpy.ops.render.render(write_still=True)
def zones():
    # Disconnected diagnostic sheets, one 2K square per group. Never overwrite the input UV.
    groups={'Portrait':['QY_Head_H35','QY_Neck','LidUpper_L','LidUpper_R','LidLower_L','LidLower_R','OrbitalWall_L','OrbitalWall_R'],
            'Arms':['QY_Sleeve_L','QY_Sleeve_R','QY_Cuff_L','QY_Cuff_R','QY_Tunic','QY_Collar']}
    packed={}
    info={}
    for group,names in groups.items():
        verts,faces,ranges=[],[],{}
        for n in names:
            o=obs[n]
            m=o.data
            v=coords(m.vertices)
            f=np.array([p.vertices[:] for p in m.polygons])
            x,y,z=v[f].mean(1).T
            select=np.ones(len(f),bool)
            if n=='QY_Head_H35':select=(z<1622)&(y<-3)&(abs(x)<91)
            if n=='QY_Tunic':select=z>1120
            ix=np.flatnonzero(select)
            ranges[n]=(len(faces),ix)
            faces.extend((f[ix]+len(verts)).tolist())
            verts.extend(v.tolist())
        me=bpy.data.meshes.new('Unwrap')
        me.from_pydata(verts,[],faces)
        me.update()
        obj=bpy.data.objects.new('Unwrap',me)
        scene.collection.objects.link(obj)
        obj.hide_render=True
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        me.uv_layers.new(name='Zone')
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(57),island_margin=.0015,margin_method='FRACTION',scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        a=uv(me).reshape(-1,3,2)
        print('UV',group,len(a),a.min(),a.max(),flush=True)
        for n,(start,ix) in ranges.items():
            m=obs[n].data
            before=uv(m)
            trial=m.uv_layers.new(name='Zone',do_init=False)
            data=before.reshape(-1,3,2).copy()
            use=a[start:start+len(ix)]
            u=use[:,1]-use[:,0];v=use[:,2]-use[:,0]
            area=(u[:,0]*v[:,1]-u[:,1]*v[:,0])*.5
            info[n]=dict(sheet=group,faces=len(ix),min_area_px=float(np.abs(area).min()),zero=int(sum(abs(area)<1e-6)),reverse=int(sum(area<0)),tiny=int(sum(abs(area)<.25)))
            data[ix]=use
            trial.data.foreach_set('uv',np.ascontiguousarray(data/2048,'f').ravel())
            m.uv_layers.active=trial
            assert np.max(np.abs(uv(m).reshape(-1,3,2)[ix]-use))<1e-4
            m.uv_layers.active=m.uv_layers[0]
            assert np.array_equal(before,uv(m))
            mask=m.color_attributes.new(name='InspectZone',type='BYTE_COLOR',domain='CORNER')
            co=np.zeros((len(m.polygons),3,4),'f')
            co[ix]=1.
            mask.data.foreach_set('color',co.ravel())
            packed[n]=use
            packed[n+'_faces']=ix.astype('i')
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.meshes.remove(me)
    np.savez_compressed(out/'Zones.npz',**packed)
    (out/'Zones.json').write_text(json.dumps(info,indent=2)+'\n')
def export_study():
    # Isolated static Basis with editable expressions, no armature, camera or action.
    group=bpy.data.collections.new('ART29_FaceP1')
    for o in meshes:
        if o.name.startswith(('QY_Back','QY_Front','QY_Lining','QY_Tail','QY_Facing','QY_Belt','QY_Forearm')):continue
        o.modifiers.clear()
        o.parent=None
        o.animation_data_clear()
        if o.data.shape_keys:
            o.data.shape_keys.animation_data_clear()
            for k in o.data.shape_keys.key_blocks:k.value=0.
        group.objects.link(o)
    for im in bpy.data.images:
        if im.name.startswith('Color_'):
            if not im.packed_file:im.pack()
            im.filepath_raw='//'+im.name+'.png'
    study=bpy.data.scenes.new('FaceP1')
    study.collection.children.link(group)
    study.view_settings.view_transform='Standard'
    bpy.data.libraries.write(str(out/'Portrait.blend'),{study},fake_user=True,compress=True)

setup()
test={}
angles=[0,38,-38,60,-60,75,-75,90,-90]
for label in ['Before','After']:
    if label=='After':revise()
    test[label]={}
    for j in (0,5,6,8,13,16,19,28):
        hits=trace(j,angles if j==6 else angles[:3])
        test[label][str(j)]=hits
        if j==6:
            assert not any(n.startswith(('Sclera','Iris','Limbus','Glint','Spark','Pupil')) for h in hits.values() for n in h)
        else:
            assert all(h.get('Iris_L',0) and h.get('Iris_R',0) for h in hits.values())
    for mode in ['Base','Lit']:
        surface(mode)
        for name,j,angle,tilt,arm in [('E006',6,0,None,False),('E042',6,38,None,False),('Up',0,0,-16,False),('Arm',0,0,None,True)]:
            render(label+'_'+name,mode,j,angle,tilt,arm)
        if mode=='Lit':
            render(label+'_E000',mode,0,0)
            render(label+'_Up38',mode,0,38,-16)
            render(label+'_UpN38',mode,0,-38,-16)
            if label=='After':
                for e in [5,8,13,16,28,41,44,77,78,80]:
                    render('After_E%03d'%e,mode,e%36,[0,38,-38][e//36])
    surface('Normal')
    render(label+'_E006','Normal',6,0)
    render(label+'_Arm','Normal',0,0,arm=True)
    render(label+'_Up','Normal',0,0,-16)
test['trial']=stats
test['source']=digest(Path(bpy.data.filepath))
test['bones']=len(rig.data.bones)
test['area_xywh']=[190,320,400,142]
test['deltas_mm']=max(a.get('key_error_mm',0) for a in stats.values())
(out/'Rays.json').write_text(json.dumps(test,indent=1)+'\n')
zones()
surface('Check')
render('After_E006','Check',6,0)
render('After_Arm','Check',0,0,arm=True)
surface('Lit')
pose(0)
export_study()
print('DONE',flush=True)
