"""QY_01 trial only, private copy of TA-10 65af085. Never save the binding."""
from pathlib import Path
import hashlib, sys, json, runpy, math
import numpy as np
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
shared=runpy.run_path(str(root/'collar_trial.py'))
pose,scan,establish,snap,objects,rig,digits=[shared[k] for k in
    ('pose','scan','establish','snap','objects','rig','digits')]


def ramp(lo,hi,x):
    t=np.clip((x-lo)/(hi-lo),0,1)
    return t*t*(3-2*t)


initial={}
def part(name):
    ob=objects['QY_'+name]
    if name not in initial:
        initial[name]=np.array([v.co for v in ob.data.vertices])*1000
    return ob,initial[name].copy()


def setpoints(ob,points):
    ob.data.vertices.foreach_set('co',np.ascontiguousarray(points*.001,dtype=np.float32).ravel())
    ob.data.update()


def inverse_pose(ob,p):
    weights=np.zeros((len(p),3))
    for v in ob.data.vertices:
        for g in v.groups:
            name=ob.vertex_groups[g.group].name
            if name in ('pelvis','thigh_l','thigh_r'):
                weights[v.index,['pelvis','thigh_l','thigh_r'].index(name)]=g.weight
    assert np.allclose(weights.sum(1),1)
    mats=[]
    for name in ('pelvis','thigh_l','thigh_r'):
        bone=rig.pose.bones[name]
        mats.append(np.array(bone.matrix@bone.bone.matrix_local.inverted()))
    arr=(weights@np.asarray(mats).reshape(3,16)).reshape(len(p),4,4)
    return np.linalg.solve(arr[:,:3,:3],(p-1000*arr[:,:3,3])[:,:,None])[:,:,0]


def corrections(yaw=0,down=0,shrug=0,knee=0,fist=0):
    pose(yaw,down,shrug,knee,fist)
    k=knee/78
    for name in ['FrontFlap','BackFlap','Tail_L','Trouser_L']:
        ob,p=part(name)
        x,y,z=p.T.copy()
        if name=='Tail_L':
            t=ramp(1045,964,z)
            h=1045-z
            th=np.radians(knee)*.29
            p[:,0]+=(9+k*23)*t+6.5*ramp(1051,1033,z)
            p[:,1]=-51+(y+51)*np.cos(th)-h*np.sin(th)-4*t
            p[:,2]=1045-h*np.cos(th)-(y+51)*np.sin(th)
            p=inverse_pose(ob,p)
        if name=='Trouser_L':
            # Narrow the hidden surface beneath the skirt instead of opening its side seam.
            t=ramp(735,823,z)
            p[:,0]+=t*(88-x)*.158
            p[:,1]+=t*(-28-y)*.158
            p[:,2]-=t*8+14*ramp(796,854,z)*k**3
            p[:,1]+=k**3*t*7
            p[:,1]+=ramp(48,25,x)*ramp(-135,-165,y)*ramp(779,799,z)*16
        if name=='FrontFlap':
            # Rotate the leading panel towards the raised leg using its top as hinge.
            theta=np.radians(knee)*ramp(-70,35,x)*ramp(1050,990,z)*.99
            pivot=-121+38*ramp(60,132,x)
            h=1043-z
            p[:,0]+=k*ramp(-10,130,x)*ramp(1046,935,z)*15
            # Turn the cut edge under the white facing.
            y-=ramp(0,105,x)*ramp(-91,-30,y)*ramp(1043,955,z)*k*17
            p[:,1]=pivot+(y-pivot)*np.cos(theta)-h*np.sin(theta)
            p[:,2]=1043-h*np.cos(theta)-(y-pivot)*np.sin(theta)+10*ramp(0,120,x)*k*ramp(1044,987,z)
            p[:,2]+=ramp(78,94,knee)*ramp(1047,946,z)*ramp(-52,35,x)*18
            p=inverse_pose(ob,p)
        if name=='BackFlap':
            p[:,1]+=k*ramp(-35,30,x)*ramp(986,872,z)*6
            p=inverse_pose(ob,p)
        setpoints(ob,p)
    bpy.context.view_layer.update()

def lift(x,z,drift):
    return max(0,drift-.09)*ramp(46,136,x)*ramp(1045,834,z)*205


def moving(knee,values,fists):
    corrections(knee=knee)
    ob,p=part('Trouser_R')
    x,y,z=p.T.copy()
    t=ramp(735,823,z)
    p[:,0]+=t*(-88-x)*.16
    p[:,1]+=t*(-28-y)*.16
    p[:,2]-=t*8
    setpoints(ob,p)
    dep=bpy.context.evaluated_depsgraph_get()
    goals={}
    for tag in ('FrontFlap','BackFlap','Tail_L'):
        ob=objects['QY_'+tag]
        goals[tag]=np.array([v.co for v in ob.evaluated_get(dep).data.vertices])*1000
    apply(values,fists)
    mat=np.array(transform('pelvis'))
    # Compress only the buried, raised thigh crown at extreme flexion.
    ob=objects['QY_Trouser_L']
    dep=bpy.context.evaluated_depsgraph_get()
    live=np.array([v.co for v in ob.evaluated_get(dep).data.vertices])*1000
    local=(live-mat[:3,3]*1000)@mat[:3,:3]
    z=local[:,2]
    delta=ramp(67,94,knee)*np.maximum(0,z-953)*.60*ramp(-245,-154,local[:,1])
    axis=np.array(transform('thigh_l'))[:3,:3].T@mat[:3,2]
    rest=np.array([v.co for v in ob.data.vertices])*1000
    setpoints(ob,rest-delta[:,None]*axis)
    rel=transform('pelvis').inverted()
    r=(rel@transform('thigh_r')).to_3x3()@Vector((0,0,-1))
    right_angle=math.atan2(-r.y,-r.z)
    drift=((rel@transform('thigh_l')).to_3x3()@Vector((0,0,-1))).x
    # Fold the high edge back beneath the passing hand, in pelvis space.
    wrist=rel@rig.pose.bones['hand_l'].head*1000
    fold=ramp(1200,1080,wrist.z)*ramp(-100,-176,wrist.y)*ramp(-308,-260,wrist.y)*ramp(275,176,wrist.x)
    for tag,target in goals.items():
        ob=objects['QY_'+tag]
        x,y,z=initial[tag].T
        if tag!='Tail_L':
            target[:,0]+=min(0,r.x-.04)*ramp(-42,-112,x)*ramp(1038,809,z)*175
        if tag=='BackFlap':
            target[:,1]+=7*ramp(0,-80,x)*ramp(964,859,z)
            target[:,0]-=5*ramp(0,-100,x)*ramp(961,864,z)
        if tag=='Tail_L':
            target[:,0]+=max(0,drift-.085)*ramp(1048,791,z)*400
        if tag=='FrontFlap':
            target[:,0]+=lift(x,z,drift)
            target[:,1]+=fold*ramp(10,79,x)*ramp(964,859,z)*94
            theta=max(0,right_angle)*ramp(45,-48,x)
            h=1043-z
            target[:,1]+=(y+95)*(np.cos(theta)-1)-h*np.sin(theta)
            target[:,2]+=h*(1-np.cos(theta))-(y+95)*np.sin(theta)
        if tag=='BackFlap':
            theta=max(0,-right_angle)*ramp(36,-34,x)
            h=1043-z
            target[:,1]+=(y-45)*(np.cos(theta)-1)+h*np.sin(theta)
            target[:,2]+=h*(1-np.cos(theta))+(y-45)*np.sin(theta)
        target=target@mat[:3,:3].T+mat[:3,3]*1000
        setpoints(ob,inverse_pose(ob,target))
    bpy.context.view_layer.update()
    return drift,fold

def lining(angle):
    a=np.radians(angle)
    ob=objects.get('QY_Lining_L')
    pts=[]
    faces=[]
    uv=[]
    n=40
    for i,t in enumerate(np.linspace(0,1,13)):
        for j,ph in enumerate(np.arange(n)*2*np.pi/n):
            si,co=np.sin(ph),np.cos(ph)
            start=np.array([46+44*si,-42-51*co,1057])
            end=np.array([82+61*si,-23-127*np.sin(a)-82*co*np.cos(a),925-127*np.cos(a)+82*co*np.sin(a)])
            pts.append((start*(1-t)+end*t+np.sin(np.pi*t)*np.array([5+14*si,-11*co,0]))*.001)
            if i:
                h=i*n+j
                m=i*n+(j+1)%n
                faces.append((h,m,m-n,h-n))
                uv.extend([(j/n,i/12),((j+1)/n,i/12),((j+1)/n,(i-1)/12),(j/n,(i-1)/12)])
    if ob is None:
        me=bpy.data.meshes.new('Lining')
        me.from_pydata(pts,[],faces)
        uvs=me.uv_layers.new()
        for loop,co in zip(uvs.data,uv):loop.uv=co
        ob=bpy.data.objects.new('QY_Lining_L',me)
        bpy.context.scene.collection.objects.link(ob)
        mat=bpy.data.materials.new('Lining')
        mat.use_nodes=True
        mat.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.024,.051,.063,1.)
        me.materials.append(mat)
        for f in me.polygons:f.use_smooth=True
    else:setpoints(ob,np.array(pts)*1000)
    bpy.context.view_layer.update()

def facing(knee,rear=False,drift=0,fold=0):
    name='QY_FacingRear_L' if rear else 'QY_Facing_L'
    ob=objects.get(name)
    pts=[]
    faces=[]
    uv=[]
    n=13
    for i,z in enumerate(np.linspace(1047,844 if not rear else 845,36)):
        w=np.interp(z,[840,855,885,925,965,1005,1047],[151,157,154,146,135,122,105])
        for j,y in enumerate(np.linspace(-41,9,n) if rear else np.linspace(-113,-19,n)):
            x=w-0.005*max(0,-41-y)**2+1.8
            if rear:x=w-0.0086*max(0,y+23)**2-.5
            pts.append([x,y,z])
            if i and j:
                a=i*n+j
                faces.append((a-1,a,a-n,a-1-n))
                uv.extend([((j-1)/12,i/35),(j/12,i/35),(j/12,(i-1)/35),((j-1)/12,(i-1)/35)])
    p=np.array(pts)
    x,y,z=p.T.copy()
    rest=p.copy()
    k=knee/78
    theta=np.radians(knee)*ramp(-70,35,x)*ramp(1050,990,z)*.99
    pivot=-121+38*ramp(60,132,x)
    h=1043-z
    p[:,0]+=k*ramp(-10,130,x)*ramp(1046,935,z)*15
    y-=ramp(0,105,x)*ramp(-91,-30,y)*ramp(1043,955,z)*k*17
    p[:,1]=pivot+(y-pivot)*np.cos(theta)-h*np.sin(theta)
    p[:,2]=1043-h*np.cos(theta)-(y-pivot)*np.sin(theta)+10*ramp(0,120,x)*k*ramp(1044,987,z)
    p[:,2]+=ramp(78,94,knee)*ramp(1047,946,z)*ramp(-52,35,x)*18
    p[:,1]+=fold*ramp(10,79,x)*ramp(964,859,z)*94
    p[:,0]+=lift(x,z,drift)
    if rear:
        p=rest
        p[:,1]+=k*ramp(-35,30,x)*ramp(986,872,z)*6
    if ob is None:
        me=bpy.data.meshes.new('Facing')
        me.from_pydata(p*.001,[],faces)
        uvs=me.uv_layers.new()
        for loop,co in zip(uvs.data,uv):loop.uv=co
        ob=bpy.data.objects.new(name,me)
        bpy.context.scene.collection.objects.link(ob)
        for col in [(.035,.082,.098,1),(.79,.81,.87,1)]:
            mat=bpy.data.materials.new('Facing')
            mat.use_nodes=True
            mat.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=col
            me.materials.append(mat)
        for f in me.polygons:
            f.use_smooth=True
            if (f.index%12<3 if rear else f.index%12>=10) or f.index//12>=33:f.material_index=1
    else:setpoints(ob,p)
    bpy.context.view_layer.update()

def action(path,name,seconds):
    # ANIM-03 0228eef FitA/fit.py, exact two samples before the 280 ms transition.
    take=json.loads((path/'take.json').read_text())
    key='A_QY_'+name
    meta=take['clips'][key]
    file=meta['file']
    assert hashlib.sha256((path/file).read_bytes()).hexdigest()==take['sha256'][file]
    with bpy.data.libraries.load(str((path/file).resolve())) as (avail,data):
        data.actions=[key]
    ad=rig.animation_data_create()
    ad.action=data.actions[0]
    ad.action_slot=ad.action.slots[0]
    dur=meta['duration_s']
    n=meta['samples']-1
    q=seconds/dur*n
    pts=[]
    for i in (int(q),int(q)+1):
        frame=1+60*dur*i/n
        bpy.context.scene.frame_set(int(frame),subframe=frame%1)
        pts.append({b.name:(b.rotation_quaternion.normalized(),b.location.copy()) for b in rig.pose.bones})
    ad.action=None
    t=q%1
    return {b:(r.slerp(pts[1][b][0],t),v.lerp(pts[1][b][1],t)) for b,(r,v) in pts[0].items()}


def apply(data,fists):
    for name,(r,v) in data.items():
        b=rig.pose.bones[name]
        b.rotation_quaternion=r
        b.location=v
    rig['Fist_L'],rig['Fist_R']=fists
    rig.update_tag()
    bpy.context.view_layer.update()


def transform(name):
    b=rig.pose.bones[name]
    return b.matrix@b.bone.matrix_local.inverted()


def flex():
    rot=transform('pelvis').inverted()@transform('thigh_l')
    direction=rot.to_3x3()@Vector((0,0,-1))
    return float(np.clip(math.degrees(math.atan2(-direction.y,-direction.z)),0,96))


def animations(path):
    clips=[('Run600ms',action(path,'Run',(.6+.1)%.6),(.58,.58),(1,-.45,.05),1.14),
            ('DodgePull166ms',action(path,'DodgeBack',.166),(.12,.78),(.35,-1,-.14),1.20)]
    for num in (100,101,102,145,146):
        t=(num-(87 if num<119 else 119))/24
        name='Run' if num<119 else 'RunBack'
        clip=action(path,name,(t+.1)%.6) if t<1.1 else action(path,'RunBackStop',t-1.1)
        clips.append(('F'+str(num),clip,(.58,.58),(0,-1,.21),1.14))
    return clips


def capture(sc,folder,label,angle,span):
    pos=rig.pose.bones['pelvis'].head.copy()
    pos.z-=.1
    cam=sc.camera
    cam.data.ortho_scale=span
    cam.location=pos+Vector(angle).normalized()*5
    cam.rotation_euler=(pos-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(folder/(label+'.png'))
    bpy.ops.render.render(write_still=True)


extras=['QY_Facing_L','QY_FacingRear_L','QY_Lining_L']


def metrics(after):
    dep=bpy.context.evaluated_depsgraph_get()
    cache={}
    def tree(name):
        if name not in cache:
            ob=objects[name if name.startswith('Digit_') else 'QY_'+name].evaluated_get(dep)
            cache[name]=BVHTree.FromObject(ob,dep) if ob.matrix_world.is_identity else BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],
                                            [f.vertices[:] for f in ob.data.polygons])
        return cache[name]
    result={}
    for a in ['FrontFlap','Tail_L','BackFlap']+([s[3:] for s in extras] if after else []):
        targets=['Trouser_L','Trouser_R']
        if a=='Tail_L':targets+=['FrontFlap','BackFlap']
        if a.startswith(('Facing','Lining')):targets+=['Tail_L','FrontFlap','BackFlap']
        if a in ('FrontFlap','Tail_L','Facing_L','FacingRear_L'):
            targets+=['Forearm_L','Cuff_L','Palm_L']+['Digit_'+f+'_L' for f in digits]
        result[a]={b:len(tree(a).overlap(tree(b))) for b in targets}
    return result

def tail_material():
    import bmesh
    me=objects['QY_Tail_L'].data
    bm=bmesh.new()
    bm.from_mesh(me)
    mat=me.materials[0]
    bs=mat.node_tree.nodes.get('Principled BSDF')
    im=bs.inputs[0].links[0].from_node.image
    w,h=im.size
    px=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(px)
    alluv=np.array([x.uv[:] for x in me.uv_layers[0].data])
    uv=alluv.reshape(-1,3,2)
    uvarea=np.abs(np.linalg.det(uv[:,1:]-uv[:,:1]))
    uv=uv.mean(1)
    c=px.reshape(h,w,4)[(uv[:,1]*h).astype(int)%h,(uv[:,0]*w).astype(int)%w,:3]
    norm=np.array([f.normal[:] for f in me.polygons])
    z=np.array([f.center.z for f in me.polygons])
    stats=dict(verts=len(me.vertices),tris=len(me.polygons),boundary=sum(e.is_boundary for e in bm.edges),
               inconsistent=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
               culling=mat.use_backface_culling,wh=[w,h],uv_extents=[alluv.min(0).tolist(),alluv.max(0).tolist()],
               uv_zero=int(np.sum(uvarea<1.e-12)))
    bm.free()
    for label,mask in [('root',z>=1),('free',z<1)]:
        for direction,sign in [('front',-1),('rear',1)]:
            subset=c[mask&(norm[:,1]*sign>0)]
            stats[label+'_'+direction]=dict(n=len(subset),median_linear=np.median(subset,axis=0).tolist(),
                                                low_R=int(np.sum(subset[:,0]<.08)))
    return stats


def visibility(sc,angle):
    # Orthographic first-hit test. Sample the same face IDs throughout the sequence.
    from collections import Counter
    dep=bpy.context.evaluated_depsgraph_get()
    tail=objects['QY_Tail_L']
    mesh=tail.evaluated_get(dep).data
    direction=Vector(angle).normalized()
    results=Counter()
    for f in list(mesh.polygons)[::12]:
        if tail.data.polygons[f.index].center.z>1:continue
        ok,pt,normal,idx,obj,matrix=sc.ray_cast(dep,f.center+direction*2,-direction,distance=2.05)
        if ok:
            results[obj.name]+=1
            if obj.name==tail.name and normal.dot(direction)<0:results['reverse_hit']+=1
        else:results['miss']+=1
    return dict(results)

def record(bank,label):
    for name in ['QY_'+tag for tag in initial]+extras:
        bank.setdefault(name,{})[label]=[v.co[:] for v in objects[name].data.vertices]


def release(folder,bank):
    # Make an unbound comparison library from immutable source pieces.
    src=root/'Assembly/FitA/QY_A_Tri.blend'
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='77a802bb2a1b96dd3d173487109c459a068179e4421555076090f972ee603b59'
    loose={}
    for n in extras:
        me=objects[n].data
        loose[n]=([p.vertices[:] for p in me.polygons],[x.uv[:] for x in me.uv_layers.active.data],
                  [p.material_index for p in me.polygons],[m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value[:] for m in me.materials])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(src),link=False) as (available,data):
        data.objects=[n for n in bank if n not in extras]
    for ob in data.objects:bpy.context.scene.collection.objects.link(ob)
    for n,(faces,uv,indices,colors) in loose.items():
        me=bpy.data.meshes.new(n)
        me.from_pydata(bank[n]['Rest'],[],faces)
        uvs=me.uv_layers.new()
        for v,c in zip(uvs.data,uv):v.uv=c
        for col in colors:
            m=bpy.data.materials.new('Study')
            m.diffuse_color=col
            me.materials.append(m)
        for p,i in zip(me.polygons,indices):
            p.material_index=i
            p.use_smooth=True
        ob=bpy.data.objects.new(n,me)
        bpy.context.scene.collection.objects.link(ob)
        ob['bone']='pelvis'
    for n,samples in bank.items():
        ob=bpy.data.objects[n]
        assert ob.data.shape_keys is None
        base=ob.shape_key_add(name='Basis',from_mix=False)
        for label,pts in samples.items():
            key=ob.shape_key_add(name='Test_'+label,from_mix=False)
            key.data.foreach_set('co',np.array(pts,dtype=np.float32).ravel())
        ob.data.shape_keys.key_blocks['Test_Rest'].value=1.
    dest=folder/'Hem02.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    assert set(bpy.data.objects.keys())==set(bank)
    for n,samples in bank.items():
        for label,pts in samples.items():
            key=bpy.data.objects[n].data.shape_keys.key_blocks['Test_'+label]
            assert np.array_equal(np.array([p.co[:] for p in key.data]),np.array(pts))
    return hashlib.sha256(dest.read_bytes()).hexdigest()

def main(path,folder):
    folder.mkdir(exist_ok=False)
    log={'tail':tail_material(),'tests':{}}
    clips=animations(path)
    sc,ref=establish()
    bank={}
    for tag in ['FrontFlap','BackFlap','Tail_L','Trouser_L','Trouser_R']:part(tag)
    pure=[]
    for a in (0,10,20,40,55,65,78):
        pose(knee=a)
        values={b.name:(b.rotation_quaternion.copy(),b.location.copy()) for b in rig.pose.bones}
        pure.append(('Knee'+str(a) if a else 'Rest',values,(0.,0.),(1,-.45,.05),1.14))
    for stage in (1,2):
        for index,(label,values,fists,angle,span) in enumerate(clips+pure):
            if stage==2:
                for name,points in initial.items():setpoints(objects['QY_'+name],points)
            apply(values,fists)
            a=flex()
            if stage==2:
                drift,fold=moving(a,values,fists)
                lining(a)
                facing(a,drift=drift,fold=fold)
                facing(a,True)
                for n in extras:objects[n].matrix_world=transform('pelvis')
                bpy.context.view_layer.update()
                record(bank,label)
            m=metrics(stage==2)
            row=log['tests'].setdefault(label,{'angle_deg_clamped':a})
            row['before' if stage==1 else 'after']=m
            if label in ('Knee10','Knee20','Knee40','Knee55','Knee65'):continue
            for suffix,vector in [('A',angle),('B',(0,1,.21) if label=='Rest' else (0,-1,.14) if label=='Knee78' else (.927,.375,.21))]:
                title=f'{index:02}_{label}_{suffix}{stage}'
                capture(sc,folder,title,vector,span)
                m['ray_'+suffix]=visibility(sc,vector)
    assert log['tests']['Run600ms']['before']['Tail_L']['Trouser_L']==128
    assert log['tests']['DodgePull166ms']['before']['FrontFlap']['Trouser_L']==555
    log['sha256']=release(folder,bank)
    (folder/'contact.json').write_text(json.dumps(log,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main(*[Path(x).resolve() for x in sys.argv[-2:]])
