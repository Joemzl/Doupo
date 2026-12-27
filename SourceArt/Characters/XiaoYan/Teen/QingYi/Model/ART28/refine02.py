"""Editable ART-28 H3.5 head study. Run with Blender offline."""
import sys, json, hashlib, math
from math import pi, sin, cos, sqrt
from pathlib import Path
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree


def ramp(a, b, v):
    t = np.clip((v-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def mesh_object(name, points, polys, material, smooth=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], polys)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        mesh.materials.append(material)
    for f in mesh.polygons:
        f.use_smooth = smooth
    return ob


def material(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    if not mat.use_nodes:
        mat.use_nodes = True
    n = mat.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value = (*rgb, 1)
    n.inputs['Roughness'].default_value = .8
    n.inputs['Specular IOR Level'].default_value = .08
    return mat


def group(ob, name, mask):
    ids = np.flatnonzero(mask).tolist()
    assert ids, name
    ob.vertex_groups.new(name=name).add(ids, 1., 'REPLACE')
    return len(ids)


def clean_maps(me, weight, audit):
    # Rasterize the affected mesh triangles in UV space. Extend the edit a few texels
    # into gutters only, never into a neighbouring island.
    nodes = me.materials[0].node_tree.nodes
    images = [n.image for n in nodes if n.type == 'TEX_IMAGE']
    base, = [im for im in images if im.name.startswith('Color')]
    w, h = base.size
    assert all(list(im.size) == [w, h] for im in images)
    uv = np.array([l.uv for l in me.uv_layers.active.data]).reshape(-1, 3, 2)*[w, h]-.5
    tris = np.array([f.vertices[:] for f in me.polygons])
    alpha = np.full((h, w), -1., dtype=np.float32)
    # Batch all faces by barycentric raster offset. Chunk long strips to bound memory.
    for start in range(0, len(uv), 2048):
        sl = slice(start, start+2048)
        a,b,c = uv[sl].transpose(1,0,2)
        lo = np.maximum(0, np.ceil(uv[sl].min(1)).astype(int))
        hi = np.minimum([w-1,h-1], np.floor(uv[sl].max(1)).astype(int))
        dims = np.maximum(hi-lo+1,0)
        counts = dims.prod(1)
        idx = np.repeat(np.arange(len(a)),counts)
        off = np.arange(len(idx))-np.repeat(np.cumsum(counts)-counts,counts)
        ix = lo[idx,0]+off%dims[idx,0]
        iy = lo[idx,1]+off//dims[idx,0]
        v = b-a
        u = c-a
        denom = v[:,0]*u[:,1]-v[:,1]*u[:,0]
        denom[abs(denom)<1e-9] = 1e-9
        dx,dy = ix-a[idx,0],iy-a[idx,1]
        t = (dx*u[idx,1]-dy*u[idx,0])/denom[idx]
        s = (dy*v[idx,0]-dx*v[idx,1])/denom[idx]
        keep = (t>=-1e-5)&(s>=-1e-5)&(t+s<=1.00001)
        wa,wb,wc = weight[tris[sl]].T
        vals = wa[idx]*(1-t-s)+wb[idx]*t+wc[idx]*s
        alpha[iy[keep],ix[keep]] = vals[keep]
    for _ in range(4):
        grown = np.maximum.reduce([np.roll(alpha, i, axis) for i in (-1,1) for axis in (0,1)])
        alpha = np.where(alpha<0, grown, alpha)
    alpha = np.clip(alpha,0.,1.)[:,:,None]
    # Preserve blue sideburns that cross the face mask. Both eye footprints
    # (including their cyan irises) stay fully inside the cleared region.
    coord=np.asarray([v.co.x for v in me.vertices])*1000
    side=np.zeros((h,w),dtype=bool)
    sides = np.abs(coord[tris].mean(axis=1))>60
    for face_uv in uv[sides & (weight[tris].max(axis=1)>.01)]:
        x0,y0=np.maximum(0,np.floor(face_uv.min(0)).astype(int))
        x1,y1=np.ceil(face_uv.max(0)).astype(int)
        side[y0:y1+1,x0:x1+1]=True
    samples=np.empty(w*h*4,dtype='f')
    base.pixels.foreach_get(samples)
    original=samples.reshape(h,w,4)
    alpha[side & (original[:,:,2]>original[:,:,0]*1.38) & (original[:,:,2]>.20)] = 0

    audit['retouched_texels_with_padding'] = int((alpha>.01).sum())
    for im in images:
        target = (1., .828, .678) if im==base else ((.5,.5,1.) if 'Normal' in im.name else (1.,.86,0.))
        pixels = np.empty(w*h*4,dtype='f')
        im.pixels.foreach_get(pixels)
        rgb = pixels.reshape(h,w,4)[:,:,:3]
        rgb[:] = rgb*(1-alpha)+alpha*target
        im.pixels.foreach_set(pixels)
        im.update()
        im.pack()
        im.filepath_raw = '//' + im.name + '.png'


def base_edit(ob, audit):
    me = ob.data
    ob.name = 'QY_Head_H35'
    me.transform(ob.matrix_world)
    ob.parent = None
    ob.matrix_world = Matrix.Identity(4)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=3e-7)
    bm.to_mesh(me)
    bm.free()
    me.update()
    p = np.asarray([v.co for v in me.vertices])*1000
    x,y,z = p.T.copy()
    a = abs(x)
    assert len(x) == 39883
    faces = np.asarray([f.vertices[:] for f in me.polygons])
    edges = np.asarray([e.vertices[:] for e in me.edges])
    i,j = np.concatenate([edges, edges[:,::-1]]).T
    degree = np.bincount(i)
    def island(mask, seed):
        label = np.zeros(len(x), dtype=bool)
        label[np.argmin(np.linalg.norm(p-seed,axis=1))]=True
        while True:
            before=label.sum()
            label[i[label[j]]] = True
            label &= mask
            if before==label.sum():
                return label
    def blur(v,n):
        v=v.astype(float)
        for _ in range(n):
            v=.6*v+.4*np.bincount(i,weights=v[j])/degree
        return v

    bang = island((y<-100.1)&(x>-47)&(x<45)&(z<1584)&(z>1522),[25,-103,1530])
    fringe = blur(bang*ramp(1585,1544,z),4)
    p[:,0] -= fringe*(.36*x+3.0)
    p[:,2] += 13.2*fringe
    p[:,1] += 2.4*fringe
    rear = (y>39.6)&(z<1540)
    nape = blur(rear*ramp(1540,1456,z),5)
    p[:,2] += 29*nape
    low = (y>41)&(z<1515)
    audit['nape_test_mm'] = [float(z[low].min()), float(p[low,2].min())]
    eye = ramp(1531,1541,z)*ramp(1602,1589,z)*ramp(74,67,a)*ramp(-45,-52,y)
    depth_gate = ramp(-105,-100,y)
    eye *= depth_gate
    nose = ramp(25,10,a)*ramp(1511,1521,z)*ramp(1566,1547,z)*ramp(-76,-94,y)
    nose *= ~bang
    mouth = ramp(49,26,a)*ramp(1483,1496,z)*ramp(1525,1516,z)*ramp(-52,-65,y)
    # Resurface nose, lips and sockets without replacing the skull or silhouette.
    frontal = ramp(-45,-62,y)*ramp(1602,1584,z)*ramp(1484,1500,z)*(~bang)
    frontal *= np.where((z>1550)&(y<-103),0.,1.)
    lower = 98.5-.017*x*x-.008*np.maximum(1516-z,0)**2
    upper = 94.5-.009*x*x+np.maximum(1559-z,0)*.17
    blend = ramp(1518,1546,z)
    profile = lower*(1-blend)+upper*blend
    profile += (9.5*np.exp(-((z-1536)/10)**2-(x/7.9)**2)+
                4.2*np.exp(-((z-1544)/19)**2-(x/10)**2))
    face_weight = np.maximum.reduce([nose,mouth,eye]) * frontal
    face_weight *= ramp(65,54,a)
    face_weight = np.maximum(face_weight,ramp(40,22,a)*ramp(1505,1520,z)*ramp(1555,1540,z)*frontal)
    face_weight *= ramp(1592,1578,z)
    ell = np.hypot((a-38)/26,(z-1559)/21)
    socket = ramp(1.10,.68,ell)*eye*(~bang)
    work = y*(1-face_weight)-profile*face_weight
    work = work*(1-socket)+(-76+.42*(a-38)-4.5*ell**2)*socket
    p[:,1] += work-y
    p[:,0] *= 1-.019*ramp(1469,1490,z)*ramp(1546,1506,z)*ramp(-18,-54,y)
    temple=ramp(1577,1583,z)*ramp(1609,1598,z)*ramp(46,53,a)*ramp(73,68,a)*ramp(-46,-54,y)*ramp(-94,-85,y)
    erase = np.maximum.reduce([mouth,nose,eye,temple])*(~bang)
    # Relax the recessed sockets and hidden relief at the lower orbital rim.
    relax = np.maximum.reduce([.5*eye*(~bang),.31*mouth,.26*nose,.19*fringe,.22*nape])
    smooth_mask = blur(relax, 3)
    for ax in range(3):
        for _ in range(6):
            p[:,ax] += smooth_mask*(np.bincount(i,weights=p[j,ax])/degree-p[:,ax])
    for _ in range(15):
        q=BVHTree.FromPolygons(p,faces,all_triangles=True)
        overlap=[(u,v) for u,v in q.overlap(q) if u<v and not set(faces[u]).intersection(faces[v])]
        if not overlap: break
        ids=np.unique(faces[np.array(overlap).ravel()])
        for ax in range(3):
            p[ids,ax]=.5*p[ids,ax]+.5*(np.bincount(i,weights=p[j,ax])/degree)[ids]
    clean_maps(me, erase, audit)
    audit['groups'] = {name:group(ob,name,mask) for name,mask in [
        ('QY_Fringe',fringe>.01), ('QY_Nape',nape>.01),
        ('QY_Orbit_L',(x>0)&(eye>.8)), ('QY_Orbit_R',(x<0)&(eye>.8)),
        ('QY_Lip',mouth>.25), ('QY_Nose',nose>.25)]}
    def normals(q):
        A,B,C = q[faces].transpose(1,0,2)
        return np.cross(B-A,C-A)
    n0,n1 = normals(np.array([v.co for v in me.vertices])*1000),normals(p)
    audit['normals_over_90deg'] = int((np.sum(n0*n1,axis=1)<0).sum())
    bvh=BVHTree.FromPolygons(p,faces,all_triangles=True)
    pairs=[(u,v) for u,v in bvh.overlap(bvh) if u<v and not set(faces[u]).intersection(faces[v])]
    audit['self_overlap']=len(pairs)
    if pairs:
        sample=p[faces[[u for u,v in pairs]]].mean(axis=1)
        print('intersections',np.round(np.percentile(sample,[0,25,50,75,100],axis=0),2))
    for v,co in zip(me.vertices,p):
        v.co = co*.001
    for f in me.polygons:
        f.use_smooth=True
    for e in me.edges:
        e.use_edge_sharp=False
    me.update()
    if me.has_custom_normals:
        bpy.context.view_layer.objects.active=ob
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    return BVHTree.FromPolygons(p,faces,all_triangles=True)


def links(name, points, cols, mat, reverse=False):
    polys = []
    for k in range(len(points)-cols):
        if k%cols!=cols-1:
            quad = (k,k+1,k+1+cols,k+cols)
            polys.append(quad[::-1] if reverse else quad)
    return mesh_object(name,points,polys,mat)


def globe(side, sign, palette):
    # Unit sphere and concentric caps rotate together below a fixed socket transform.
    # Stretch in socket space, never scale the eye's rotation controller.
    s = sign
    parent = bpy.data.objects.new('Socket_'+side, None)
    scene = bpy.context.scene
    scene.collection.objects.link(parent)
    parent.empty_display_size=.007
    parent.location=(s*.038,-.076,1.559)
    ctrl = bpy.data.objects.new('Gaze_'+side,None)
    scene.collection.objects.link(ctrl)
    ctrl.empty_display_size=.55
    ctrl.parent=parent
    ctrl.matrix_parent_inverse = Matrix(((.025,0,0,0),(s*.0105,.010,0,0),(0,0,.021,0),(0,0,0,1)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=1)
    ball=bpy.context.object
    ball.name='Sclera_'+side
    ball.data.materials.append(palette['white'])
    for f in ball.data.polygons:
        f.use_smooth=True
    ball.parent=ctrl

    def cap(label, cx, cz, rx, rz, mat, elevation, iris=False):
        def point(u,v):
            ax=cx+rx*u
            az=cz+rz*v
            return ax, -sqrt(1-ax*ax-az*az)-elevation, az
        verts=[point(0,0)]
        n=56
        polys=[]
        for k in range(1,13):
            for i in range(n):
                t=2*pi*i/n
                verts.append(point(k/12*cos(t),k/12*sin(t)))
                a=1+(k-1)*n+i
                b=1+(k-1)*n+(i+1)%n
                polys.append((0,a,b) if k==1 else (a-n,a,b,b-n))
        part=mesh_object(label+'_'+side,verts,polys,mat)
        part.parent=ctrl
        if iris:
            layer=part.data.color_attributes.new(name='IrisColor',type='FLOAT_COLOR',domain='POINT')
            for i,(u,_,v) in enumerate(verts):
                w=max(0,min(1,.48-v*.84))
                rgb=(1-w)**2*np.array([.004,.016,.055])+2*w*(1-w)*np.array([.004,.17,.45])+w*w*np.array([.008,.94,1.])
                layer.data[i].color=(*rgb,1)
        return part
    cap('Limbus',-s*.036,-.025,.47,.649,palette['navy'],.006)
    cap('Iris',-s*.036,-.025,.432,.60,palette['iris'],.012,True)
    cap('Pupil',-s*.036,.016,.109,.22,palette['navy'],.018)
    cap('Glint',-s*.036-.281,.204,.082,.093,palette['light'],.026)
    cap('Spark',-s*.036+.241,.001,.032,.039,palette['light'],.026)
    return ctrl


def lid(side, sign, up, palette, tree):
    title=('Upper' if up==1 else 'Lower')+'_'+side
    # Both lids follow the socket arc. A narrow margin beyond the globe hides
    # the sclera at the corners. Multiple rings at the leading edge give thickness.
    def shape(blink):
        points, line = [], []
        count=73
        for i in range(count):
            u = (i/(count-1)*2-1)*1.30
            x=38+22*u
            slope=2.8+5.3*u
            across=max(0,1-u*u)
            dz=slope+(6.54*across**.64 if up==1 else -13.89*across**.69)
            shut = slope-6*across
            edge = dz*(1-blink)+blink*shut
            def vertex(dz, offset):
                r2=(22*u/25)**2+(dz/21)**2
                arch=1-.415*r2-.068*r2*r2
                y=-76+.42*22*u-10*arch
                y-=offset
                y+=6*max(0,r2-1.24)
                return (sign*x*.001,y*.001,(1559+dz)*.001)
            for step in range(14):
                t=step/13
                z=edge*(1-t)+up*28*t
                points.append(vertex(z,1.35-.3*t))
            width=(.46+3.48*across**.42) if up==1 else (.1+.53*across**.6)
            width*=min(1,max(0,(1.06-abs(u))*18))
            for k in range(3):
                line.append(vertex(edge+up*(k*.5-.16)*max(.01,width),1.77+.17*(k==1)))
        return points,line
    open_pose=shape(0)
    closed_pose=shape(1)
    for n,(label,cols,mat) in enumerate([('Lid',14,palette['skin']),('Rim',3,palette['ink'] if up==1 else palette['lower'])]):
        ob = links(label+title,open_pose[n],cols,mat,sign*up>0)
        ob.shape_key_add(name='Basis')
        key=ob.shape_key_add(name='Blink',from_mix=False)
        key.value=0.
        ob.active_shape_key_index=0
        for v,co in zip(key.data,closed_pose[n]):
            v.co=co


def trace(tree, name, material, point, width, n=72):
    pts=[]
    for i in range(n+1):
        t=i/n
        x,z=point(t)
        for offset in (-.5,0,.5):
            h=z+offset*max(.035,width(t))
            pos,_,_,_=tree.ray_cast((x,-100.8 if 'Brow' in name else -133,h),(0,1,0))
            if pos is None:
                raise RuntimeError(name)
            pts.append((x*.001,(pos.y-(1.03 if offset else 1.24))*.001,h*.001))
    if 'Brow' in name:
        q=np.array(pts).reshape(-1,3,3)
        for _ in range(4):
            q[1:-1,:,1]=.5*q[1:-1,:,1]+.25*(q[:-2,:,1]+q[2:,:,1])
        pts=q.reshape(-1,3)
    return links(name,pts,3,material,point(0)[0]<point(1)[0])


def shield(side,sign,skin):
    # Extend both lids around the outer canthus with a continuous posterior socket.
    # The anterior opening lies under the actual upper and lower eyelid sheets.
    points=[]
    faces=[]
    n=80
    last=22
    for j in range(last+1):
        theta=1.01+(pi-1.01)*j/(last+1)
        rho=1.082*sin(theta)
        for i in range(n):
            u=2*pi*i/n
            x=rho*cos(u)
            z=rho*sin(u)
            points.append((sign*(.038+.025*x),-.076+.0105*x-.01082*cos(theta),1.559+.021*z))
            a=j*n+i
            b=j*n+(i+1)%n
            if j<last:faces.append([a,a+n,b+n,b])
    points.append((sign*.038,-.06518,1.559))
    for i in range(n):
        faces.append([last*n+i,len(points)-1,last*n+(i+1)%n])
    if sign<0:faces=[f[::-1] for f in faces]
    obj=mesh_object('OrbitalWall_'+side,points,faces,skin)
    # Orient closed rear faces outward.
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.faces.ensure_lookup_table()
    if bm.faces[-1].normal.y<0: bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
    return obj

def features(tree):
    colors=dict(white=(.97,.981,1),skin=(1,.652,.417), ink=(.01,.006,.009),
                lower=(.099,.041,.029), navy=(.002,.011,.036), light=(1,1,1),
                brow=(.006,.023,.044), lip=(.116,.039,.022), iris=(.01,.35,.68))
    palette={key:material('QY_'+key,c) for key,c in colors.items()}
    mat=palette['iris']
    node=mat.node_tree.nodes.new('ShaderNodeVertexColor')
    node.layer_name='IrisColor'
    mat.node_tree.links.new(node.outputs[0],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
    for s,side in [(1,'L'),(-1,'R')]:
        globe(side,s,palette)
        shield(side,s,palette["skin"])
        for up in [1,-1]:
            lid(side,s,up,palette,tree)
        trace(tree,'Brow_'+side,palette['brow'],
              lambda t: (s*(12+49*t),1569.7+19.7*t+2.9*sin(pi*t)),
              lambda t: (4.55-3.85*t)*min(1,15*t,12*(1-t)))
    trace(tree,'LipLine',palette['lip'],lambda t: ((t-.5)*49.,1506.6+2.65*(2*t-1)**4),
          lambda t: 1.36*min(1,t*28,(1-t)*28))


def polish(ob, out, stats):
    tree=base_edit(ob,stats)
    features(tree)
    bpy.context.view_layer.update()

    for part in bpy.context.scene.objects:
        if part.type!='MESH' or not (part==ob or part.name.startswith(('Lid','OrbitalWall'))):
            continue
        me=part.data
        normals=[]
        for vert in me.vertices:
            x,y,z=vert.co
            normal=vert.normal.copy()
            factor=1.
            if part==ob:
                # Reduce abrupt shadow terminators at the rim, lips and nose.
                factor=float(ramp(-.043,-.065,y)*ramp(.075,.056,abs(x))*ramp(1.479,1.504,z)*ramp(1.606,1.577,z))
                if y<-.100 and z>1.548: factor=0.
                if y<-.101 and x>.007 and z>1.534: factor=0.
                if z>1.522 and abs(x)<.014 and z<1.548: factor*=.76
                factor*=.96
            target=Vector((x*10.7,-1.,(z-1.545)*2.6)).normalized()
            normals.append(tuple(normal.lerp(target,factor).normalized()))
        me.normals_split_custom_set_from_vertices(normals)
    bpy.context.view_layer.update()

def pose(blink=0., yaw=0., pitch=0.):
    for part in bpy.context.scene.objects:
        if part.type=='MESH' and part.data.shape_keys:
            part.data.shape_keys.key_blocks['Blink'].value=blink
        if part.name.startswith('Gaze_'):
            part.rotation_euler=(-math.radians(pitch),0,math.radians(yaw))
    bpy.context.view_layer.update()


def test_closed(scene,target,span,angle):
    # First-hit visibility at one orthographic sample per output pixel in both eye strips.
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    t=math.radians(angle)
    vec=Vector((math.sin(t),-math.cos(t),0))
    right=Vector((math.cos(t),math.sin(t),0))
    deps=bpy.context.evaluated_depsgraph_get()
    points,faces,eyes=[],[],[]
    for obj in scene.objects:
        if obj.type!='MESH': continue
        inst=obj.evaluated_get(deps)
        me=inst.data
        start=len(points)
        points.extend([inst.matrix_world @ v.co for v in me.vertices])
        faces.extend([[i+start for i in f.vertices] for f in me.polygons])
        eyes.extend([obj.name.startswith(('Glint','Iris','Spark','Limbus','Pupil','Sclera'))]*len(me.polygons))
    tree=BVHTree.FromPolygons(points,faces)
    leaks=0
    for j in range(452,640):
        center=target+vec+Vector((0,0,span*(.5-(j+.5)/896)))
        for i in range(80,816):
            origin=center+right*(span*((i+.5)/896-.5))
            idx=tree.ray_cast(origin,-vec)[2]
            if idx is not None and eyes[idx]: leaks+=1
    return leaks


def isolated_scan(out, test, angles):
    # Deliberately ignore the head, brows and all hair. Only ocular parts may occlude.
    deps=bpy.context.evaluated_depsgraph_get()
    for side,sign in [('L',1),('R',-1)]:
        points,faces,eyes=[],[],[]
        for obj in bpy.context.scene.objects:
            if obj.type!='MESH' or not obj.name.endswith('_'+side) or obj.name.startswith('Brow'):continue
            inst=obj.evaluated_get(deps)
            me=inst.data
            start=len(points)
            points.extend([inst.matrix_world @ v.co for v in me.vertices])
            faces.extend([[i+start for i in f.vertices] for f in me.polygons])
            eyes.extend([obj.name.startswith(('Glint','Iris','Spark','Limbus','Pupil','Sclera'))]*len(me.polygons))
        tree=BVHTree.FromPolygons(points,faces)
        for angle in angles:
            t=math.radians(angle*sign)
            vec=Vector((math.sin(t),-math.cos(t),0))
            right=Vector((math.cos(t),math.sin(t),0))
            step=.326/896
            center=Vector((sign*.038,-.076,1.559))
            mid=round(448+(center-Vector((0,.00930762,1.59659052))).dot(right)/step)
            mask=np.zeros((156,190),dtype=np.uint8)
            for j in range(156):
                cen=Vector((0,.00930762,1.59659052-(j+472.5-448)*step))+vec
                for i in range(190):
                    origin=cen+right*((mid+i-94.5-448)*step)
                    idx=tree.ray_cast(origin,-vec)[2]
                    mask[j,i]=int(idx is not None and eyes[idx])
            # Count 8-connected eye patches without a tolerance on isolated specks.
            total=int(mask.sum())
            patches=[]
            for j,i in zip(*np.nonzero(mask)):
                if not mask[j,i]: continue
                mask[j,i]=0
                stack=[(j,i)]
                size=0
                while stack:
                    row,col=stack.pop()
                    size+=1
                    for a in range(max(0,row-1),min(156,row+2)):
                        for b in range(max(0,col-1),min(190,col+2)):
                            if mask[a,b]:
                                mask[a,b]=0
                                stack.append((a,b))
                patches.append(size)
            out[f'{test}_{side}_{angle}']=[total,sorted(patches,reverse=True)]


def render_edit():
    import runpy
    ref=runpy.run_path(str(Path(__file__).with_name('review.py')))
    rec,out=map(lambda x: Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
    glb=rec/'original.glb'
    spec=json.loads((rec/'manifest.json').read_text(encoding='utf8'))
    assert hashlib.sha256(glb.read_bytes()).hexdigest()==spec['output']['sha256']
    out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    ob,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    stats,p=ref['inspect'](ob)
    stats['run_id']=spec['output']['run_id']
    target,span=ref['register'](ob,p,stats,False,out)
    polish(ob,out,stats)
    pose()
    stats['edited_base'],_=ref['inspect'](ob)
    scene=ref['studio'](target,span,896,4)
    scene.render.filepath='//Preview.png'
    for obj in scene.objects:
        if obj.type in ('LIGHT','CAMERA'): obj.hide_set(True)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    scene.camera.location=(0,-1.25,target.z)
    scene.camera.rotation_euler=(pi/2,0,0)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'HeadStudy.blend'),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out/'HeadStudy.blend'))
    scene=bpy.context.scene
    ob=bpy.data.objects['QY_Head_H35']
    ref['review_materials'](ob,False)
    for folder in ['Views','Motion']:
        (out/folder).mkdir()
    for name,angle in ref['VIEWS']:
        ref['shoot'](scene,target,span,out/'Views',name+'_Base',angle)
    stats['closed_visible_eye_pixels']={}
    for name,blink,yaw,pitch,angle in [('01_Left',0,15,10,0),('02_Right',0,-15,-10,0),
                                       ('03_Half',.5,0,0,0),('04_Shut',1,0,0,0),
                                       ('05_ShutR',1,15,10,-38),('06_ShutL',1,-15,-10,38),
                                       ('07_Open',0,0,0,0)]:
        pose(blink,yaw,pitch)
        ref['shoot'](scene,target,span,out/'Motion',name,angle)
        if blink==1:
            stats['closed_visible_eye_pixels'][name]=test_closed(scene,target,span,angle)
    def rgb(path):
        im=bpy.data.images.load(str(path),check_existing=False)
        arr=np.empty(len(im.pixels),dtype='f')
        im.pixels.foreach_get(arr)
        bpy.data.images.remove(im)
        return arr
    stats['reopen_same_pixels']=bool(np.array_equal(rgb(out/'Motion/07_Open.png'),rgb(out/'Views/01_Front_Base.png')))
    (out/'Sweep').mkdir()
    report={}
    for label,blink,yaw,pitch in [('Forward',0,0,0),('Left',0,15,0),('Right',0,-15,0),
                                 ('Up',0,0,10),('Down',0,0,-10),('Half',.5,0,0),
                                 ('Shut',1,0,0),('ShutUp',1,15,10),('ShutDown',1,-15,-10),
                                 ('Reopened',0,0,0)]:
        pose(blink,yaw,pitch)
        isolated_scan(report,label,[0,38,60,75,90,-38,-60,-75,-90])
        if label=='Forward':
            q=Vector((1,target.y+(241.5-448)*span/896,target.z-(546.5-448)*span/896))
            result=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),q,Vector((-1,0,0)))
            stats['left_profile_241_546']=result[4].name
            for angle in (38,-38,60,-60,75,-75,90,-90):
                ref['shoot'](scene,target,span,out/'Sweep',('L' if angle>0 else 'R')+str(abs(angle)),angle)
    (out/'visibility.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    stats['isolated_extra_regions']={k:v for k,v in report.items() if len(v[1])>1}
    stats['shut_leaks']={k:v for k,v in report.items() if k.startswith('Shut') and v[0]}
    clay=material('Review clay',(.49,.49,.49))
    for part in scene.objects:
        if part.type=='MESH':
            for slot in part.material_slots: slot.material=clay
    for name,angle in ref['VIEWS']:
        ref['shoot'](scene,target,span,out/'Views',name+'_Clay',angle)
    (out/'audit.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    render_edit()
