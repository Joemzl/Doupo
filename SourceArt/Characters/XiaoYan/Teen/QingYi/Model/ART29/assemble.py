"""ART-29. Assemble two authorized sources for QY_01 fitting, metres, +Z up, -Y front."""
import sys, math, json, hashlib, runpy
from pathlib import Path
from math import sin, cos, pi
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HEAD='1b245a9ed2a44ad6499d72e1cba1842ed1aa1b37120c4b851263087c05cfea9c'
BODY='c91718680678f0a6ab28a49a6e6a0b41d3a0d179ae453f9063051d6273af007c'


def ramp(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def tint(name,color,metal=0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1.)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1.)
    p.inputs['Roughness'].default_value=.65 if metal==0 else .29
    p.inputs['Metallic'].default_value=metal
    return mat


def build(name,pts,faces,mat,uv=None,bone='',source='ART29'):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(pts)*.001,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    for f in mesh.polygons:
        f.use_smooth=True
    if uv is not None:
        layer=mesh.uv_layers.new()
        layer.data.foreach_set('uv',np.asarray(uv,dtype=np.float32).ravel())
    obj['bone']=bone
    obj['source']=source
    return obj


def extract(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    o,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    me=o.data
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
    bm.to_mesh(me)
    bm.free()
    me.update()
    p=np.array([o.matrix_world @ v.co for v in me.vertices])
    xyz=p[:,[1,0,2]]*np.array([1,-1,1])*(1740/np.ptp(p[:,2]))
    xyz[:,2]-=xyz[:,2].min()
    uv=np.array([l.uv for l in me.uv_layers.active.data])
    idx=np.array([l.vertex_index for l in me.loops])
    mat=me.materials[0]
    im=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image.name.startswith('Color'))
    pix=np.empty(2048*2048*4,dtype='f')
    im.pixels.foreach_get(pix)
    rgb=pix.reshape(2048,2048,4)[np.clip((uv[:,1]*2048).astype(int),0,2047),np.clip((uv[:,0]*2048).astype(int),0,2047),:3]
    color=np.stack([np.bincount(idx,weights=v)/np.bincount(idx) for v in rgb.T],axis=1)
    edges=np.array([e.vertices[:] for e in me.edges])
    bpy.data.objects.remove(o,do_unlink=True)
    return xyz,idx.reshape(-1,3),edges,color,uv.reshape(-1,3,2),mat


def labels(p,faces,edges,color):
    x,y,z=p.T
    a=np.abs(x)
    r,g,b=color.T
    i,j=np.concatenate([edges,edges[:,::-1]]).T
    count=np.bincount(i)
    def flood(mask,seed):
        lab=np.zeros(len(x),dtype=bool)
        lab[np.linalg.norm(p-seed,axis=1).argmin()]=True
        ii,jj=i[mask[i]&mask[j]],j[mask[i]&mask[j]]
        while True:
            before=lab.sum()
            lab[ii[lab[jj]]]=True
            if lab.sum()==before: break
        return lab
    def blur(v,n):
        v=v.astype(float)
        for _ in range(n):
            v=.42*v+.58*np.bincount(i,weights=v[j])/count
        return v
    # Separate the hanging sash by tracing the connected strip below the left knot.
    sx=np.interp(z,[493,550,650,750,850,950,1045],[196,202,199,183,161,138,110])
    gold=(r>.48)&(b<g*.64)&(g>.23)
    region=(z>487)&(z<1048)&(abs(x-sx)<39)&(y<-24)
    sash=flood(region&((z<810)|gold|(blur(gold,4)>.35)),[197,-82,570])
    sash|=region&gold
    sash&=(x<208)|(z<726)
    if sash.sum()>9000 or sash.sum()<500:
        raise ValueError('check sash bridge')
    arms=np.zeros(len(x),dtype=bool)
    for s in (-1,1):
        arms|=flood((z<1210)&(z>734)&(s*x>114)&(~sash),[s*245,-15,950])
    attach=np.interp(z,[1200,1230,1270,1320,1380,1410],[116,118,121,125,149,180])
    arms|=(z>=1209)&(a>attach)&(z<1401)
    arm_weight=blur(arms,95)
    arm_weight=arm_weight*ramp(1140,1240,z)+arms*ramp(1240,1140,z)
    arm_weight=np.where((a<98)&(z<1210),0,arm_weight)
    # Keep high collar even though it reaches above the chin. Remove other head faces.
    collar=(a>44)|(y>32)|((a>24)&(y<-58)&(y>-101)&(z<1467))
    cut=(z>1465)|((z>1456)&(~collar))|((z>1441)&(y<-67)&(a<28))
    cut|=(z>1448)&(y<-75)&(r>b*1.18)
    # Warm skin is separate from the original high collar, even at equal height.
    neck=(z>1386)&(a<48)&(y<38)&(y>-72)&(r>b*1.12)
    cuff=arms&(z<1157)&(z>1041)&(r>.54)&(b>.51)
    cuff|=arms&(z<1118)&(z>1074)
    cuff=blur(cuff,3)>.43
    arm_skin=arms&(z<1103)&(~cuff)
    waist=(z>1046)&(z<1081)&(a<127)&(~arms)
    waist|=(z>1016)&(z<1060)&(x>93)&(x<131)&(r>.4)&(g>b*1.3)
    # Split on the white hem and outer cloth, keep trousers under the overhang.
    lowline=798+np.minimum(a,163)*.39+np.where(y>0,7,0)
    flap=(z>lowline)&(z<1054)&(~arms)&(~sash)&(~waist)
    flap&=((z>888)|(b>.47)|(y<-119)|(y>59)|(a>136))
    # Planar fallback below the opening. Materials remain original along the seam.
    flap|=(z>lowline-7)&(z<899)&(r>.55)&(b>.56)&(~arms)&(~sash)
    face_xyz=p[faces].mean(1)
    fx,fy,fz=face_xyz.T
    def maj(v):
        return v[faces].sum(1)>=2
    tags=np.full(len(faces),'Tunic',dtype='<U24')
    for side,s in [('L',1),('R',-1)]:
        m=fx*s>=0
        tags[m&(fz<896)]='Trouser_'+side
        tags[m&(fz<287)]='Boot_'+side
        tags[m&(fz<289)&(fz>202)]='BootCuff_'+side
        tags[m&maj(arms)]='Sleeve_'+side
        tags[m&maj(arm_skin)]='Forearm_'+side
        tags[m&maj(cuff)]='Cuff_'+side
        tags[m&maj(arms)&(fz<916)]='Palm_'+side
        tags[m&maj(arms)&(fz<832)]='DiscardDigits'

    tags[maj(flap)&(fy< -28)]='FrontFlap'
    tags[maj(flap)&(fy>=-28)]='BackFlap'
    tags[maj(waist)]='Belt'
    tags[maj(sash)]='Tail_L'
    tags[(fz>1393)&(~maj(neck))]='Collar'
    tags[maj(neck)]='Neck'
    tags[maj(cut)]='DiscardHead'
    # Transfer tiny face islands to the neighbouring surface sharing the longest border.
    from collections import defaultdict, Counter
    by_edge={}
    near=defaultdict(list)
    for fi,(a,b,c) in enumerate(faces.tolist()):
        for m,n in ((a,b),(b,c),(c,a)):
            key=(min(m,n),max(m,n))
            if key in by_edge:
                other=by_edge[key]
                near[fi].append(other)
                near[other].append(fi)
            else: by_edge[key]=fi
    seen=set()
    for fi,tag in enumerate(tags.tolist()):
        if fi in seen: continue
        seen.add(fi)
        cluster=[fi]
        border=Counter()
        for u in cluster:
            for v in near[u]:
                if tags[v]!=tag:
                    border[tags[v]]+=1
                elif v not in seen:
                    cluster.append(v)
                    seen.add(v)
        if len(cluster)<65 and border:
            tags[cluster]=border.most_common(1)[0][0]
    return tags,arm_weight,sash,arms,blur


def adjust(p,weight,sash,arms,blur,do_pose):
    x,y,z=p.T
    a=abs(x)
    s=np.where(x<0,-1,1)
    q=p.copy()
    # Reduce the relief of the old painted cord. Bridge onto the independent study neck.
    sternum=ramp(46,29,a)*ramp(1327,1339,z)*ramp(1422,1393,z)*ramp(-37,-59,y)
    surface=np.interp(z,[1320,1340,1360,1380,1390,1410],[107,96,85,60,49,45])
    q[:,1]=y*(1-sternum)+(-surface+.003*x*x)*sternum
    for _ in range(2):
        q[:,1]+=sternum*(blur(q[:,1],1)-q[:,1])
    # Center the neck beneath the eye rig. Preserve the native boot sole ground.
    q[:,1]+=ramp(1150,1410,z)*12*(1-weight)
    q[:,0]+=ramp(930,734,z)*8.5*(~sash)*(~arms)
    q[:,0]-=ramp(366,164,z)*s*14*(~sash)*(~arms)
    # Raise the cloth interior near the shoulders to avoid a gap after arm rotation.
    q[:,2]+=ramp(1280,1375,z)*ramp(1435,1390,z)*ramp(54,115,a)*9
    neck=ramp(1390,1440,z)*ramp(51,38,a)*ramp(-79,-48,y)*ramp(37,29,y)
    q[:,1]+=np.where(y<0,5,-2)*neck
    q[:,0]*=1-.08*neck
    q[:,2]+=neck*5
    # Redistribute minor bumps where the input sash touched the original hand.
    strip=ramp(640,697,z)*ramp(855,790,z)*sash
    for ax in [0,1]:
        q[:,ax]+=strip*(blur(q[:,ax],7)-q[:,ax])*.6
    # Turn the topmost white collar edge into a level rim.
    collar=(z>1452)&(z<1472)&((a>44)|(y>32)|((a>26)&(y<-58)&(y>-99)))
    q[collar,2]=1452+np.minimum(9,(z[collar]-1452)*1.25)
    q[:,1]+=np.where((z>1437)&(a<27)&(y<-55),19,0)
    # Raise the underarm transition, soften the cloth ridge without moving the wrist.
    q[:,2]+=ramp(1167,1210,z)*ramp(1310,1245,z)*ramp(171,140,a)*ramp(78,112,a)*14
    q[:,2]+=ramp(1305,1365,z)*ramp(1410,1380,z)*ramp(56,110,a)*ramp(195,150,a)*7
    # Keep the waist tail separate from the thigh in A pose.
    q[:,0]+=sash*(ramp(966,655,z)*8)
    q[:,1]-=sash*(ramp(964,668,z)*6)
    if do_pose:
        q[:,1]+=np.interp(z,[0,88,203,512,775],[17,18,7,-10,0])*(~sash)*(~arms)
        # Wrist-centred lower arm transform, rigid below distal forearm.
        theta=math.radians(15.8)
        dx=a-253
        dz=z-916
        lower=np.column_stack((s*(435+cos(theta)*dx-sin(theta)*dz),
                               y+12,916+sin(theta)*dx+cos(theta)*dz))
        # Blend shoulder and elbow frames only above the wrist.
        alpha=math.radians(18.4)
        dx=a-147
        dz=z-1352
        upper=np.column_stack((s*(166+cos(alpha)*dx-sin(alpha)*dz),y,1382+sin(alpha)*dx+cos(alpha)*dz))
        v=ramp(1070,1280,z)[:,None]
        target=lower*(1-v)+upper*v
        q+=(target-q)*weight[:,None]
        shoulder=ramp(1190,1300,z)*ramp(1410,1360,z)*ramp(70,130,a)
        q[:,2]-=ramp(1342,1372,z)*ramp(72,144,a)*ramp(1410,1375,z)*12
        for ax in range(3):
            for _ in range(19):
                q[:,ax]+=shoulder*(blur(q[:,ax],1)-q[:,ax])*.88
    return q


def split(q,faces,uv,tags,mat,skin,orig,audit):
    parts={}
    p0,p1,p2=q[faces].transpose(1,0,2)
    area=np.cross(p1-p0,p2-p0)
    average=np.zeros_like(q)
    for corner in range(3):
        np.add.at(average,faces[:,corner],area)
    average/=np.maximum(np.linalg.norm(average,axis=1,keepdims=True),1e-10)
    for tag in np.unique(tags):
        if tag.startswith('Discard'):continue
        fmask=tags==tag
        ids,index=np.unique(faces[fmask].ravel(),return_inverse=True)
        tris=index.reshape(-1,3)
        stem=tag.split('_')[0]
        side=tag[-2:].lower() if '_' in tag else ''
        bone={'Sleeve':'upperarm','Cuff':'lowerarm','Forearm':'lowerarm','Palm':'hand',
              'Trouser':'thigh','Boot':'foot','BootCuff':'calf','Neck':'neck','Collar':'spine_02',
              'Tunic':'spine_01'}.get(stem,'pelvis')
        if stem!='Tail': bone+=side
        ob=build('QY_'+tag,q[ids],tris,mat,uv[fmask],bone)
        parts[tag]=ob
        # A continuous normal field across the original cloth seams.
        ob.data.normals_split_custom_set_from_vertices(average[ids].tolist())
        audit[tag]=int(fmask.sum())
        if stem=='Palm':
            ob.data.materials[0]=skin
        if stem in ('Tunic','Neck','Collar'):
            cent=orig[faces[fmask]].mean(1)
            cx,cy,cz=cent.T
            old=(np.abs(cx)<np.interp(cz,[1324,1348,1390,1420,1450],[33,31,38,40,38]))&(cz>1334)&(cy<-37)&(cz<1421)&(np.abs(cx)<33)
            if stem=='Neck':old[:]=True
            ob.data.materials.append(skin)
            for k in np.flatnonzero(old):
                ob.data.polygons[int(k)].material_index=1
        if stem in ('Sleeve','Cuff','Forearm','Tunic'):
            under=np.flatnonzero((orig[ids,2]>1190)&(orig[ids,2]<1310)&(abs(orig[ids,0])>97)&(abs(orig[ids,0])<154))
            if len(under): ob.vertex_groups.new(name='Axilla'+side).add(under.tolist(),1.,'REPLACE')
    return parts

def sweep(name, centers, radii, mat, bone, sides=14, closed=False, axis=(0,1,0)):
    rows=len(centers)
    pts=[]
    loops=[]
    uv=[]
    previous=Vector(axis).normalized()
    for k,c in enumerate(centers):
        prev=centers[(k-1)%rows if closed else max(0,k-1)]
        nxt=centers[(k+1)%rows if closed else min(rows-1,k+1)]
        tangent=(Vector(nxt)-Vector(prev)).normalized()
        u=(previous-tangent*previous.dot(tangent)).normalized()
        v=tangent.cross(u).normalized()
        previous=u
        for i in range(sides):
            t=i*2*pi/sides
            pts.append(tuple(Vector(c)+float(radii[k])*(cos(t)*u+sin(t)*v)))
    last=rows if closed else rows-1
    for k in range(last):
        for i in range(sides):
            a=i+k*sides
            b=(i+1)%sides+k*sides
            loops.append((a,b,(b+sides)%len(pts),(a+sides)%len(pts)))
            uv.extend([(i/sides,k/last),((i+1)/sides,k/last),((i+1)/sides,(k+1)/last),(i/sides,(k+1)/last)])
    if not closed:
        for k in [0,rows-1]:
            ix=list(range(sides))
            if not k: ix.reverse()
            loops.append([i+k*sides for i in ix])
            uv.extend([(.5+.08*cos(i*2*pi/sides),.5+.08*sin(i*2*pi/sides)) for i in ix])
    return build(name,pts,loops,mat,uv,bone,'ART29 local fitting')


def digits(pose,skin):
    # Five distinct articulated sweeps per hand, generated in the natural palm frame.
    for s,side in [(1,'L'),(-1,'R')]:
        def fit(pt):
            x,y,z=pt
            if not pose: return (s*x,y,z)
            a=math.radians(15.8)
            return (s*(435+(x-253)*cos(a)-(z-916)*sin(a)),y+12,916+(x-253)*sin(a)+(z-916)*cos(a))
        for f,(cy,length,width) in enumerate([(-60,75,9.2),(-40,84,9.7),(-20,79,9.0),(-1.5,64,7.6)]):
            points=[]
            for t in (0,.09,.24,.38,.44,.51,.64,.7,.76,.865,.935,.977,1.):
                x=257+f*2.1+sin(pi*t)*6-t**2*(29+3.5*f)
                y=cy+(.5-f)*2.15*t+4*t*t
                z=852-length*t
                points.append(fit((x,y,z)))
            radii=np.array([1.14,1.08,.94,.925,1,.945,.89,.925,.845,.8,.7,.47,.20])*width
            name=['Index','Middle','Ring','Pinky'][f]
            ob=sweep('Digit_'+name+'_'+side,points,radii,skin,'hand_'+side.lower())
            for n in range(3):
                vg=ob.vertex_groups.new(name=name+'_'+str(n+1)+'_'+side)
                for row in range(len(points)):
                    weight=float(np.clip(1-abs([1.8,6.2,10.3][n]-row)/4.4,0,1))
                    if weight:vg.add(list(range(row*14,row*14+14)),weight,'REPLACE')
        centers=[(242,-50,877),(237,-57,865),(229,-63,854),(225,-66,846),(222,-68,832),
                 (221,-68,823),(221,-67,816),(222,-65,808),(224,-62,802),(225,-60,799)]
        ob=sweep('Digit_Thumb_'+side,[fit(p) for p in centers],[14,13.8,12.8,11.5,10.3,10.8,9.9,9.3,7.5,3.6],skin,'hand_'+side.lower())
        for n,(lo,hi) in enumerate([(0,3),(3,6),(6,10)]):
            ob.vertex_groups.new(name='Thumb_'+str(n+1)+'_'+side).add(list(range(lo*14,hi*14)),1.,'REPLACE')


def jewellery():
    dark=tint('QY_Obsidian',(.018,.014,.019),.63)
    cord=tint('QY_Braid',(.024,.011,.008))
    # A closed torus around Y. The doubled cord passes the upper hole and loops behind the tube.
    centers=[(11.8*cos(t),-108.,1355+11.8*sin(t)) for t in np.arange(80)*2*pi/80]
    sweep('QY_Ring',centers,[2.8]*80,dark,'spine_02',20,True)
    for s,side in [(1,'L'),(-1,'R')]:
        pts=[(s*38,-17,1414),(s*40,-37,1404),(s*35,-50,1397),(s*23,-64,1387),
             (s*10,-89,1375),(s*3,-102,1372),(s*2.2,-103,1367),(s*1.5,-104,1363),
             (s*1.5,-108,1361.8),(s*1.5,-112,1363),(s*1.5,-112.7,1367),(s*1.7,-111,1371),
             (s*3,-107,1373),(s*4,-102,1374)]
        sweep('QY_Cord_'+side,pts,[1.57]*len(pts),cord,'spine_02',12,False,(1,0,0))


def head_from_file(path):
    with bpy.data.libraries.load(str(path),link=False) as (data,linked):
        linked.objects=[o for o in data.objects if not o.startswith(('Key','Fill','Rear','Orthographic'))]
    for ob in linked.objects:
        if ob.type not in ('MESH','EMPTY'):continue
        bpy.context.scene.collection.objects.link(ob)
        ob['source']='ART28 fbd4881'
        if ob.type=='MESH':ob['bone']='head'
        if ob.parent is None:
            ob.location.y-=.004
    bpy.context.view_layer.update()
    h=bpy.data.objects['QY_Head_H35']
    skin=bpy.data.materials['QY_Skin']
    h.data.materials.append(skin)
    for vert in h.data.vertices:
        x,y,z=vert.co
        t=float(ramp(1.479,1.453,z)*ramp(.046,.040,math.hypot(x,y)))
        vert.co.z-=.068*t
        vert.co.y-=.001*t
        vert.co.y*=1-.18*t**2
        vert.co.x*=1-.11*t**2
    for f in h.data.polygons:
        if f.center.z<1.486 and abs(f.center.x)<.042 and -.054<f.center.y<.034:
            f.material_index=len(h.data.materials)-1
    # Keep the skin transition below the chin inside the existing body neck.
    for v in h.data.vertices:
        if v.co.z<1.457 and math.hypot(v.co.x,v.co.y)<.047:
            v.co.y+=.008*float(ramp(1.453,1.410,v.co.z))
    h.data.update()
    return h

def shape_hands(parts,pose,skin):
    # Cut at the MCP line in natural space, then round the rim into the digit roots.
    for s,side in [(1,'L'),(-1,'R')]:
        palm=parts['Palm_'+side]
        bm=bmesh.new()
        bm.from_mesh(palm.data)
        angle=math.radians(15.8) if pose else 0.
        normal=Vector((-s*sin(angle),0,cos(angle)))
        center=Vector((s*(.435 if pose else .253),-.016 if pose else -.028,.916))
        cut=center-.061*normal
        result=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                      dist=1e-6,plane_co=cut,plane_no=normal,clear_inner=True)
        edges=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        assert edges
        boundary={v for e in edges for v in e.verts}
        for _ in range(5):
            positions={}
            for v in boundary:
                adj=[e.other_vert(v).co for e in v.link_edges if e.is_boundary]
                if len(adj)==2:positions[v]=.4*v.co+.3*(adj[0]+adj[1])
            for v,p in positions.items():v.co=p
        for k in range(3):
            extruded=bmesh.ops.extrude_edge_only(bm,edges=edges)['geom']
            edges=[e for e in extruded if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
            for v in {v for e in edges for v in e.verts}:
                v.co-=normal*.0046
                u=Vector((s*cos(angle),0,sin(angle)))
                d=(v.co-center).dot(u)
                v.co+=u*((.007-d)*(.12+.095*k))
                v.co.y+=(center.y-v.co.y)*.029
        bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(palm.data)
        bm.free()
        for f in palm.data.polygons:f.use_smooth=True
        palm.data.update()


def finger_test(pose):
    # Local finger articulation study. No new armature or permanent finger bone names.
    for ob in bpy.context.scene.objects:
        if not ob.name.startswith('Digit_'): continue
        _,finger,side=ob.name.split('_')
        s=1 if side=='L' else -1
        thumb=finger=='Thumb'
        rows=len(ob.data.vertices)//14
        pts=np.asarray([v.co for v in ob.data.vertices]).reshape(rows,14,3)
        centers=pts.mean(axis=1)
        arc=math.radians(15.8) if pose else 0
        ay=np.array([[s*cos(arc),0,-s*sin(arc)],[0,1,0],[sin(arc),0,cos(arc)]])
        ob.shape_key_add(name='Basis')
        flex=ob.shape_key_add(name='Flex_'+side,from_mix=False)
        flex.value=0
        prev=centers[0]
        bent=[]
        for k in range(rows):
            t=k/(rows-1)
            theta=math.radians((14+19*t) if thumb else (27+103*float(ramp(.09,.65,t))))
            rot=np.array([[cos(theta),0,sin(theta)],[0,1,0],[-sin(theta),0,cos(theta)]])
            if thumb:
                aa=math.radians(64*t)
                rot=np.array([[1,0,0],[0,cos(aa),-sin(aa)],[0,sin(aa),cos(aa)]])@rot
            m=ay@rot@ay.T
            if k: prev=prev+m@(centers[k]-centers[k-1])
            bent.extend(prev+(pts[k]-centers[k])@m.T)
        for v,co in zip(flex.data,bent):v.co=co


def binding_edges(parts):
    # Add a short turnover along open garment cuts. Preserve the imported exterior UVs.
    for name,ob in parts.items():
        if name.startswith(('Sleeve','Cuff','FrontFlap','BackFlap','Tail','Collar')):
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            edges=[e for e in bm.edges if e.is_boundary]
            if not edges:
                bm.free()
                continue
            bm.normal_update()
            # Extrude each edge strip with shared vertices, using source boundary normals.
            result=bmesh.ops.extrude_edge_only(bm,edges=edges)['geom']
            for e in edges: e.smooth=False
            bm.normal_update()
            new=[v for v in result if isinstance(v,bmesh.types.BMVert)]
            for v in new:
                seeds=[e.other_vert(v) for e in v.link_edges if not e.is_boundary]
                if seeds:
                    v.co-=seeds[0].normal.normalized()*.0017
            for f in result:
                if isinstance(f,bmesh.types.BMFace): f.smooth=False
            bm.to_mesh(ob.data)
            bm.free()
            ob.data.update()


def normalize_accessories():
    for ob in list(bpy.context.scene.objects):
        if ob.type!='MESH':continue
        if ob.name.startswith('Digit_'):
            for v in ob.data.vertices:
                total=sum(w.weight for w in v.groups)
                for w in v.groups:
                    w.weight/=total
        if not ob.data.uv_layers:
            # Non-final planar chart for solid-color eye controls only.
            uv=ob.data.uv_layers.new()
            xyz=np.array([v.co for v in ob.data.vertices])
            axes=np.ptp(xyz,axis=0).argsort()[-2:]
            coords=xyz[:,axes]
            coords=(coords-coords.min(0))/np.maximum(np.ptp(coords,axis=0),1e-9)
            for i,l in enumerate(ob.data.loops):
                uv.data[i].uv=coords[l.vertex_index]
            ob['temporary_uv']=True
    bpy.context.view_layer.update()


def assemble(glb,head,pose):
    p,faces,edges,color,uv,mat=extract(glb)
    flags,weights,sash,arms,blur=labels(p,faces,edges,color)
    q=adjust(p,weights,sash,arms,blur,pose)
    skin=tint('QY_Skin',(.98,.634,.415))
    audit={}
    parts=split(q,faces,uv,flags,mat,skin,p,audit)
    shape_hands(parts,pose,skin)
    digits(pose,skin)
    jewellery()
    h=head_from_file(head)
    return h,parts,audit


def audit_fit(parts,h):
    def triangles(obj):
        me=obj.data
        me.calc_loop_triangles()
        return np.asarray([t.vertices[:] for t in me.loop_triangles],dtype=np.int32)
    def coords(obj):
        return np.asarray([obj.matrix_world@v.co for v in obj.data.vertices])
    data={}
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH': continue
        tris=triangles(ob)
        points=coords(ob)
        a,b,c=points[tris].transpose(1,0,2)
        data[ob.name]=dict(vertices=len(points),triangles=len(tris),materials=len(ob.data.materials),
                          uv=len(ob.data.uv_layers),source=ob.get('source'),bone=ob.get('bone'),
                          zero_area=int((np.linalg.norm(np.cross(b-a,c-a),axis=1)<1e-12).sum()),
                          vertex_sha256=hashlib.sha256(np.array(points,dtype='<f4').tobytes()).hexdigest(),
                          triangle_sha256=hashlib.sha256(tris.astype('<i4').tobytes()).hexdigest())
    def tree(ob):
        return BVHTree.FromPolygons(coords(ob),triangles(ob),all_triangles=True)
    obj=bpy.data.objects
    head=tree(h)
    ring=tree(obj['QY_Ring'])
    checks=dict(collar_head_pairs=len(head.overlap(tree(parts['Collar']))),
                cord_ring_pairs=[len(ring.overlap(tree(obj['QY_Cord_'+s]))) for s in ['L','R']],
                ring_chest_pairs=len(ring.overlap(tree(parts['Tunic']))))
    bands={}
    for side,s in [('L',1),('R',-1)]:
        for z,label,groups in [(1382,'shoulder',['Sleeve']),(1138,'elbow',['Cuff','Sleeve']),
                               (916,'wrist',['Forearm','Palm']),(512,'knee',['Trouser']),(88,'ankle',['Boot'])]:
            pts=np.concatenate([coords(parts[g+'_'+side]) for g in groups])*1000
            pts=pts[abs(pts[:,2]-z)<6]
            if len(pts):
                bands[label+'_'+side]=((pts.min(0)+pts.max(0))/2).round(2).tolist()
        bands['sole_'+side]=float(coords(parts['Boot_'+side])[:,2].min()*1000)
    return dict(meshes=data,checks=checks,section_mm=bands)


def save_and_test(path,pose,parts,h,src):
    bpy.context.view_layer.update()
    audit=audit_fit(parts,h)
    audit['original_faces_assigned']=src
    audit['head_sha256']=HEAD
    audit['body_sha256']=BODY
    audit['fit']='A' if pose else 'Natural'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=h
    for im in bpy.data.images:
        if im.packed_file: im.filepath_raw='//'+im.name+'.png'
    name='QY_A.blend' if pose else 'QY_Natural.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path/name),compress=True)
    if pose:
        for ob in list(bpy.context.scene.objects):
            if ob.type!='MESH':continue
            if len(ob.data.polygons)==len(ob.data.loop_triangles):continue
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='FIXED',ngon_method='EAR_CLIP')
            bm.to_mesh(ob.data)
            bm.free()
            ob.data.update()
        bpy.ops.wm.save_as_mainfile(filepath=str(path/'QY_A_Tri.blend'),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(path/'QY_A_Tri.blend'))
        tri={}
        for ob in bpy.context.scene.objects:
            if ob.type!='MESH':continue
            points=np.array([ob.matrix_world@v.co for v in ob.data.vertices],dtype='<f4')
            assert hashlib.sha256(points.tobytes()).hexdigest()==audit['meshes'][ob.name]['vertex_sha256'],ob.name
            assert all(len(f.vertices)==3 for f in ob.data.polygons)
            faces=np.asarray([f.vertices[:] for f in ob.data.polygons],dtype='<i4')
            tri[ob.name]=hashlib.sha256(faces.tobytes()).hexdigest()
        assert len(tri)==len(audit['meshes'])
        audit['triangle_lock']=tri
    bpy.ops.wm.open_mainfile(filepath=str(path/name))
    audit['blend_sha256']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in path.glob('*.blend')}
    assert all(im.packed_file for im in bpy.data.images if im.source=='FILE' and im.type=='IMAGE')
    (path/'fit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf8')
    print(path.name,audit['checks'],audit['section_mm'],flush=True)


def shoot_body(path,ref,pose):
    camera=Vector((0.,0.,.87))
    scene=ref['studio'](camera,1.89,1200,4)
    parts=[o for o in scene.objects if o.type=='MESH']
    for ob in parts:
        if ob.get('source')=='ART29' or ob.name=='QY_Head_H35':
            if ob.name.startswith('QY_Palm'): continue
            keep=list(ob.data.materials)[1:]
            for i in range(1,len(ob.data.materials)):
                ob.data.materials[i]=ob.data.materials[0]
            ref['review_materials'](ob,False)
            for i,m in enumerate(keep,1): ob.data.materials[i]=m
    close=path/'Details'
    views=path/'Views'
    close.mkdir()
    views.mkdir()
    cam=scene.camera
    for label,target,span,angle in [
        ('01_Neck',(0,0,1.388),.36,0),('02_Nape',(0,0,1.455),.37,145),
        ('03_Hand',(.457 if pose else .246,0,.841),.236,78),
        ('04_Thumb',(-.457 if pose else -.246,0,.841),.236,60 if pose else 18),
        ('05_Hem',(.05,0,.862),.67,41),('06_Boot',(0,0,.231),.56,-30)]:
        cam.data.ortho_scale=span
        scene.render.resolution_x=scene.render.resolution_y=640
        ref['shoot'](scene,Vector(target),span,close,label,angle)
    if pose:
        for amount,label in [(.5,'07_FlexHalf'),(1.,'08_Flex'),(0.,'09_Return')]:
            for ob in parts:
                if ob.name.startswith('Digit_'):
                    ob.data.shape_keys.key_blocks[1].value=amount
            cam.data.ortho_scale=.236
            ref['shoot'](scene,Vector((.457,0,.841)),.236,close,label,71)
    for grey in [False, True]:
        if grey:
            clay=tint('QY_Clay',(.49,.49,.49))
            for part in parts:
                for slot in part.material_slots: slot.material=clay
        cam.data.type='ORTHO'
        cam.data.ortho_scale=1.89
        scene.render.resolution_x,scene.render.resolution_y=880,1200
        suffix='_Clay' if grey else '_Base'
        for name,deg in ref['VIEWS']:
            ref['shoot'](scene,camera,1.89,views,name+suffix,deg)
        cam.data.type='PERSP'
        cam.data.lens=45
        scene.render.resolution_x,scene.render.resolution_y=1280,800
        for label,pos,aim in [('07_Free',(1.12,3.72,1.82),(0,0,.928)),('08_Shoulder',(.50,1.29,1.79),(.18,0,1.45))]:
            cam.location=pos
            cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath=str(views/(label+suffix+'.png'))
            bpy.ops.render.render(write_still=True)


def main():
    glb,head,out=[Path(v).resolve() for v in sys.argv[sys.argv.index('--')+1:]]
    assert hashlib.sha256(glb.read_bytes()).hexdigest()==BODY
    assert hashlib.sha256(head.read_bytes()).hexdigest()==HEAD
    out.mkdir(exist_ok=False)
    ref=runpy.run_path(str(Path(__file__).with_name('review.py')))
    for pose in (True,False):
        path=out/('FitA' if pose else 'Natural')
        path.mkdir()
        h,parts,src=assemble(glb,head,pose)
        binding_edges(parts)
        finger_test(pose)
        normalize_accessories()
        save_and_test(path,pose,parts,h,src)
    for pose in (True,False):
        path=out/('FitA' if pose else 'Natural')
        bpy.ops.wm.open_mainfile(filepath=str(path/('QY_A.blend' if pose else 'QY_Natural.blend')))
        shoot_body(path,ref,pose)


if __name__=='__main__':
    main()
