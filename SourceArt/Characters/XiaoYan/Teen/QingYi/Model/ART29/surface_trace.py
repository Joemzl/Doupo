"""Trace visible triangle IDs, UV provenance and paired seam displacements. Blender 5.3."""
from pathlib import Path
import sys,json,runpy,hashlib
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import bpy

ctx=runpy.run_path(str(Path(__file__).with_name('surface_views.py')))
root,fit,parts,sc,objects,folder=[ctx[k] for k in ('root','fit','parts','sc','objects','folder')]
folder.mkdir(exist_ok=False)
ctx['studio']()


def arr(items,prop,dim,dtype=np.float32):
    v=np.empty(len(items)*dim,dtype=dtype)
    items.foreach_get(prop,v)
    return v.reshape(-1,dim)


def sha(data):return hashlib.sha256(data.tobytes()).hexdigest()


def charts(me):
    return arr(me.uv_layers.active.data,'uv',2).reshape(-1,3,2)


def texels(me):
    bs=next(n for n in me.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    image=bs.inputs['Base Color'].links[0].from_node.image
    assert list(image.size)==[2048,2048]
    buf=np.empty(2048*2048*4,dtype=np.float32)
    image.pixels.foreach_get(buf)
    return sha(buf)


def inspect():
    out={}
    for name in parts:
        me=objects[name].data
        source=fit['original_faces_assigned'][name]
        tri=arr(me.loops,'vertex_index',1,np.int32).reshape(-1,3)
        assert sha(tri)==fit['triangle_lock']['QY_'+name]
        uv=charts(me)
        area=abs(np.linalg.det(uv[:,1:]-uv[:,:1]))*2048**2/2
        zero=area<1e-6
        extra=np.arange(len(uv))>=source
        assert np.array_equal(zero,extra),name
        mat=arr(me.polygons,'material_index',1,np.int32).ravel()
        smooth=arr(me.corner_normals,'vector',3).reshape(-1,3,3).mean(1)
        opposite=(smooth*arr(me.polygons,'normal',3)).sum(1)<0
        verts=int(tri[:source].max())+1
        out[name]=dict(original=source,total=len(tri),new_point_range=[verts,len(me.vertices)-1] if extra.any() else [],
                       old_uv_sha=sha(uv[:source]),base_texture_sha=texels(me),
                       near_zero_all=int(zero.sum()),near_zero_cloth=int((zero&(mat==0)).sum()),
                       opposed_original=np.flatnonzero(opposite&~extra).tolist(),
                       opposed_strip=np.flatnonzero(opposite&extra).tolist())
    return out


seams=[('Tunic','Sleeve_R'),('Tunic','Sleeve_L'),('Tunic','Collar'),('Tunic','Belt'),
       ('Belt','Tail_L'),('Belt','FrontFlap'),('Belt','BackFlap'),('Head_H35','Collar')]


def boundary(dep):
    data={}
    for a,b in seams:
        l,r=objects[a],objects[b]
        lookup={v.co[:]:v.index for v in l.data.vertices}
        pairs=[(lookup[v.co[:]],v.index) for v in r.data.vertices if v.co[:] in lookup]
        p,q=[o.evaluated_get(dep).data.vertices for o in (l,r)]
        gap=np.array([1000*(p[i].co-q[j].co).length for i,j in pairs])
        data[a+'__'+b]=dict(pairs=pairs,count=len(pairs),over1=int((gap>1).sum()),
            maximum_mm=float(gap.max(initial=0)),worst=pairs[gap.argmax()] if pairs else None,
            bvh=len(BVHTree.FromObject(l,dep).overlap(BVHTree.FromObject(r,dep))))
    return data


# 480 x 540, origin at top left. Pin only visible pixels in local regions of interest.
boxes={'RestArm':[(192,182,245,336)],'DodgeFront':[(190,184,250,292)],
       'DodgeBack':[(194,192,235,328),(0,405,190,474)],
       'Collar':[(50,164,447,226),(85,276,424,312)],'Waist':[(95,230,427,307)],
       'BeltFront':[(63,232,330,316)],'Tail':[(172,51,304,462)]}


def rays(dep,label,view,info):
    ctx['aim'](*view)
    cam=sc.camera
    axes=cam.matrix_world.to_3x3()
    ray=axes@Vector((0,0,-1))
    step=cam.data.ortho_scale/540
    dx=axes@Vector((step,0,0))
    dy=axes@Vector((0,-step,0))
    start=cam.location-239.5*dx-269.5*dy
    result=[]
    for x0,y0,x1,y1 in boxes[label]:
        samples=[]
        for y in range(y0,y1):
            origin=start+y*dy
            for x in range(x0,x1):
                hit,pt,n,i,obj,_=sc.ray_cast(dep,origin+x*dx,ray,distance=4)
                if not hit or obj.name[3:] not in info:continue
                tag=obj.name[3:]
                samples.append((x,y,parts.index(tag),i,int(i>=info[tag]['original']),int(n.dot(ray)>0)))
        result.append(np.array(samples,dtype=np.int32).reshape(-1,6))
    return result


def run():
    info=inspect()
    log={'mesh':info,'seams':{},'parts':parts}
    samples={}
    for dodge in (False,True):
        views=ctx['cameras'](dodge)
        dep=bpy.context.evaluated_depsgraph_get()
        log['seams']['right130' if dodge else 'rest']=boundary(dep)
        for label,view in views.items():
            for i,rows in enumerate(rays(dep,label,view,info)):
                samples[label+str(i)]=rows
    np.savez_compressed(folder/'rays.npz',**samples)
    glb=root/'Full_v01/Received/original.glb'
    assert hashlib.sha256(glb.read_bytes()).hexdigest()==fit['body_sha256']
    source=runpy.run_path(str(root/'assemble.py'))
    xyz,tri,edges,color,uv,mat=source['extract'](glb)
    tags=source['labels'](xyz,tri,edges,color)[0]
    tex=texels(type('Source',(),dict(materials=[mat]))())
    for name in parts:
        a=info[name]
        assert len(uv[tags==name])==a['original'],name
        a['source_uv_match']=sha(uv[tags==name].astype(np.float32))==a['old_uv_sha']
        a['source_color_match']=tex==a['base_texture_sha']
        print(name,a['source_uv_match'],a['source_color_match'],a['near_zero_all'])
    (folder/'audit.json').write_text(json.dumps(log,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')


if __name__=='__main__':run()
