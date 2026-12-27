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


def hands():
    # Millimetres relative to wrist in palm space. Coordinate +u means back of hand.
    thumb_curve=np.array([[-11,-22,-39],[-19,-33,-44],[-27,-43,-49],[-35,-46,-56],[-46,-44,-61],
                          [-52,-36,-65],[-54,-27,-69],[-55,-18,-72],[-55,-10,-74],[-54,-6,-75]])
    for side,s in [('L',1),('R',-1)]:
        frame=np.array(Matrix.Rotation(math.radians(-15.8),3,'Y'))
        frame[0]*=s
        wrist=np.array([435*s,-16,916])
        base=objects['QY_Palm_'+side].data
        local=(np.array([v.co for v in base.vertices])*1000-wrist)@frame
        x,y,z=local.T.copy()
        edge=ramp(-46,-76,z)*ramp(-15,-36,y)
        local[:,1]+=7*edge*ramp(9,-9,x)
        local[:,0]+=4.8*ramp(-16,-34,x)*ramp(-25,-49,z)*ramp(-6,-27,y)
        local[:,2]+=edge*5*ramp(8,-12,x)
        # Tuck the distal cut behind the four proximal phalanges.
        t=ramp(-60,-77,z)
        local[:,0]+=t*(6-x)*.38
        local[:,1]+=t*(-4-y)*.105
        local[:,2]+=t*(.7+2.8*ramp(24,39,np.abs(y)))
        for v,p in zip(base.vertices,(local@frame.T+wrist)*.001):
            v.co=p
        base.update()
        for n,name in enumerate(digits):
            ob=objects['Digit_'+name+'_'+side]
            me=ob.data

            for k,key in enumerate(me.shape_keys.key_blocks):
                pts=(np.array([v.co for v in key.data])*1000-wrist)@frame
                pts=pts.reshape(-1,14,3)
                mid=pts.mean(axis=1)
                dv=pts-mid[:,None,:]
                if n<4:
                    t=np.linspace(0,1,len(mid))
                    dv[:,:,1]*=.91-.084*(1-ramp(.08,.28,t[:,None]))
                    mid[:,1]+=np.array([-.56,.0,.54,.91])[n]+np.array([3,1,0,-1.4])[n]*(1-ramp(0,.21,t))
                    # Sink the dorsal end of the root cap into the original palm.
                    mid[:,0]-=(1-ramp(0,.19,t))*np.array([1.4,1.,1.,3.8])[n]
                    mid[:,2]+=4*(1-ramp(0,.21,t))
                    dv*=1-.22*(1-ramp(0,.19,t[:,None,None]))
                    if k:
                        mid[:,0]+=np.array([6.,7.,3.,-2.])[n]*ramp(.5,1,t)
                        mid[:,2]-=np.array([8,11,14,17])[n]*ramp(.6,1,t)
                        mid[:,2]-=np.array([4,5,3,1])[n]*np.sin(t*math.pi)
                        mid[:,0]+=np.array([-9.,1.,5.6,-2.45])[n]*ramp(.425,.865,t)
                        mid[:,2]-=np.array([6,0,0,0])[n]*ramp(.49,.83,t)
                    mid[:,0]+=np.array([3,2.6,2,1.3])[n]*(1-ramp(.07,.30,t))
                    dv[:,:,0]*=1+.25*(1-ramp(.08,.28,t[:,None]))
                elif k:
                    mid=thumb_curve.astype(float)
                    mid[:,0]+=[2,3,2,1,-4,-4,-3,0,4,9]
                    mid[:,1]+=[6,5,3,2,0,0,0,0,0,0]
                    dv*=.94
                fixed=((mid[:,None,:]+dv).reshape(-1,3)@frame.T+wrist)*.001
                for j,v in enumerate(key.data):
                    v.co=fixed[j]
                    if k==0: me.vertices[j].co=fixed[j]
            me.update()



def wrist_preview():
    for side in 'LR':
        ob=objects['QY_Forearm_'+side]
        mat=ob.data.materials[0].copy()
        ob.data.materials[0]=mat
        nt=mat.node_tree
        dest=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color']
        tex=dest.links[0].from_socket
        attr=ob.data.attributes.new('WristFade','FLOAT','POINT')
        for v,a in zip(ob.data.vertices,attr.data):
            a.value=float(ramp(.971,.932,v.co.z))
        inp=nt.nodes.new('ShaderNodeAttribute')
        inp.attribute_name=attr.name
        mix=nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(inp.outputs['Fac'],mix.inputs[0])
        nt.links.new(tex,mix.inputs[1])
        mix.inputs[2].default_value=objects['QY_Palm_'+side].data.materials[0].diffuse_color
        nt.links.new(mix.outputs[0],dest)


def measure():
    dep=bpy.context.evaluated_depsgraph_get()
    result={}
    for side in 'LR':
        palm=BVHTree.FromObject(objects['QY_Palm_'+side],dep)
        prev={}
        result[side]=q={'pairs':{},'palm':{},'total':0}
        for f in digits:
            ob=objects['Digit_'+f+'_'+side]
            me=ob.evaluated_get(dep).data
            tree=BVHTree.FromObject(ob,dep)
            for other,t in prev.items():
                count=len(t.overlap(tree))
                if count:q['pairs'][other+'-'+f]=count
                q['total']+=count
            prev[f]=tree
            limit=5 if f=='Thumb' else 4
            rows=[max(i//14 for i in me.polygons[j].vertices) for _,j in palm.overlap(tree)]
            tip=Vector(np.mean([v.co for v in me.vertices][-14:],0))
            pt,normal,_,dist=palm.find_nearest(tip)
            q['palm'][f]=dict(root=sum(i<limit for i in rows),distal=sum(i>=limit for i in rows),
                              tip_signed_mm=round(float(np.sign((tip-pt).dot(normal))*dist*1000),2))
    return result


names=['Digit_'+f+'_'+s for s in 'LR' for f in digits]+['QY_Palm_L','QY_Palm_R']


def signature():
    def sha(arr,dtype):
        return hashlib.sha256(np.asarray(arr,dtype=dtype).tobytes()).hexdigest()
    result={}
    for name in names:
        me=objects[name].data
        keys=me.shape_keys.key_blocks if me.shape_keys else []
        if name.startswith('Digit_'):
            assert len(keys)==2 and keys[1].name in ('Flex_'+name[-1],'Fist_'+name[-1])
        result[name]=dict(verts=len(me.vertices),tris=sha([p.vertices[:] for p in me.polygons],'<i4'),
            uv=sha([v.uv[:] for v in me.uv_layers.active.data],'<f4'),
            position=sha([v.co[:] for v in me.vertices],'<f4'),shapes=sha([[v.co[:] for v in k.data] for k in keys],'<f4'))
    return result


def trial(folder):
    folder.mkdir(exist_ok=False)
    old=signature()
    sc,ref=establish()
    log={}
    for stage in ['1Before','2After']:
        if stage=='2After':
            hands()
            wrist_preview()
        samples={}
        for step in range(21):
            pose(fist=step/20)
            samples[str(step)]=measure()
        log[stage]=samples
        for label,k,angle,s in [('01_Open',0,-43,1),('02_Half',.5,-43,1),('03_Full',1,-43,1),
                                ('04_Knuckles',1,103,1),('05_Front',1,9,1),('06_Right',1,43,-1),
                                ('07_Wrist',.5,16,1),('08_Reopen',0,-43,1)]:
            pose(fist=k)
            wrist=label.startswith('07')
            center=(.435,-.016,.923) if wrist else (.453*s,-.016,.863)
            snap(sc,ref,folder,label+'_'+stage,center,.14 if wrist else .229,angle)
        assert measure()==samples['0']
        for s in 'LR':
            print(stage,s,'finger',[q[s]['total'] for q in samples.values()],
                  'distal',[sum(a['distal'] for a in q[s]['palm'].values()) for q in samples.values()])
    (folder/'motion.json').write_text(json.dumps(log,indent=1)+'\n',encoding='utf8')
    return old,signature()


def unbound(folder,old,new):
    global objects
    src=root/'Assembly/FitA/QY_A_Tri.blend'
    assert hashlib.sha256(src.read_bytes()).hexdigest()=='77a802bb2a1b96dd3d173487109c459a068179e4421555076090f972ee603b59'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(src),link=False) as (available,data):
        data.objects=names.copy()
    for ob in data.objects:
        bpy.context.scene.collection.objects.link(ob)
    objects=bpy.data.objects
    assert old==signature()
    hands()
    assert new==signature()
    dest=folder/'Hands02.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    objects=bpy.data.objects
    assert set(objects.keys())==set(names) and new==signature()
    for name in names:
        assert all(old[name][k]==new[name][k] for k in ('verts','tris','uv'))
    proof=dict(sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),verified=new)
    (folder/'parts.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    output=Path(sys.argv[-1]).resolve()
    unbound(output,*trial(output))
