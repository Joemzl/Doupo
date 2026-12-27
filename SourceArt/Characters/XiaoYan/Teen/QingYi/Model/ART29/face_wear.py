"""ART-29 trial for Wear B. Apply once on a fresh, disposable copy only.
Pass study=(prep, color) to TA-10 fit_mesh.assemble. Do not stack with SkinB.
"""
import bpy
import numpy as np

stats={}
tints={}
cloth=None
ocular=('Lid','OrbitalWall','Rim','Sclera_','Limbus_','Iris_','Pupil_','Glint_','Spark_')

def coords(v):
    a=np.empty((len(v),3),np.float32)
    v.foreach_get('co',a.ravel())
    return 1000*a.astype(float)

def ramp(a,b,x):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)

def unit(a):
    return a/np.maximum(1e-10,np.linalg.norm(a,axis=1,keepdims=True))

def loops(m):
    ids=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ids)
    return ids
def uv(m):
    data=m.uv_layers.active.data
    a=np.empty((len(data),2),'f');data.foreach_get('uv',a.ravel())
    return a*2048
def tex(tag):
    im,=[i for i in bpy.data.images if i.name.startswith('Color_') and ('5def688b' in i.name)==(tag=='Head')]
    a=np.empty((2048,2048,4),'f');im.pixels.foreach_get(a.ravel())
    return im,a
def norm(m):
    a=np.empty((len(m.loops),3),'f');m.corner_normals.foreach_get('vector',a.ravel())
    return a

def move(o,v,change):
    m=o.data
    keys=list(m.shape_keys.key_blocks) if m.shape_keys else []
    # Snapshot all keys first, including Basis. Keep every relative delta.
    data=[(k,coords(k.data)) for k in keys]
    def put(block,a):
        block.foreach_set('co',np.ascontiguousarray((a+change)*.001,'f').ravel())
    put(m.vertices,v)
    for k,a in data:put(k.data,a)
    m.update()
    err=max([float(np.max(np.abs(coords(k.data)-coords(keys[0].data)-(a-data[0][1])))) for k,a in data] or [0.])
    assert err<.0003
    return err

def prep(o):
    global cloth
    n=o.name
    if not n.startswith(ocular) and n not in ('QY_Head_H35','QY_Neck','QY_Tunic','QY_Collar','QY_Sleeve_L','QY_Sleeve_R'):return
    assert n not in stats and not o.get('ART29_FaceP1'), 'Apply on a fresh copy only'
    if n in ('QY_Head_H35','QY_Tunic','QY_Neck','QY_Sleeve_L'):
        expected={'QY_Head_H35':39883,'QY_Tunic':9569,'QY_Neck':1894,'QY_Sleeve_L':4083}
        assert len(o.data.vertices)==expected[n],n
    o['ART29_FaceP1']=True
    m=o.data
    li=loops(m)
    v=coords(m.vertices)
    x,y,z=v.T
    a=abs(x)
    normal=norm(m)
    st=stats[n]={}
    delta=np.zeros_like(v)
    if n.startswith(ocular):
        delta[:,1]=1.65
    elif n=='QY_Head_H35':
        delta[:,1]=3.4*np.exp(-(x/9)**2-((z-1537)/8.5)**2)*ramp(-100,-111,y)*ramp(1549,1544,z)
        # Soften the submental ridge while keeping the front chin and mouth.
        delta[:,2]=(1.5*np.exp(-((y+86)/7.5)**2)-3.18*np.exp(-((y+55)/16)**2))*np.exp(-(a/19)**2)*ramp(1487,1471,z)*ramp(1454,1466,z)
    elif n=='QY_Tunic':
        # Relax the collapsed relief of the original painted ring. Pin every open edge.
        f=np.array([p.vertices[:] for p in m.polygons])
        edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
        e,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
        inside=(a<37)&(z>1325)&(z<1392)&(y<-33)
        inside[e[count!=2].ravel()]=False
        pairs=e[inside[e].any(1)]
        r,c=np.vstack([pairs,pairs[:,::-1]]).T
        deg=np.maximum(1,np.bincount(r,minlength=len(v)))[:,None]
        q=v.copy()
        mask=inside[f].all(1)
        def folded(points):
            t=points[f[mask]]
            return int((np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1]>=0).sum())
        st['inward_before']=folded(v)
        t=v[f]
        signs=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,1]
        # Give folded inner layers clearance behind the outer chest surface.
        s=np.bincount(f.ravel(),weights=np.repeat(signs,3),minlength=len(v))
        q[:,1]+=np.where(inside,2.5*np.sign(s),0.)
        for _ in range(4):
            w=np.zeros_like(v)
            np.add.at(w,r,q[c])
            q[inside]+=.72*(w[inside]/deg[inside]-q[inside])
        delta=q-v
        delta[:,0]=delta[:,2]=0
        delta[:,1]*=ramp(36,31,a)*ramp(1326,1333,z)*ramp(1391,1388,z)
        st['inward_after']=folded(v+delta)
        st['changed_vertices']=int((np.abs(delta[:,1])>1e-6).sum())
    if delta.any():
        st['max_mm']=float(np.linalg.norm(delta,axis=1).max())
        st['key_error_mm']=move(o,v,delta)
    if n.startswith(('Lid','OrbitalWall','QY_Head','QY_Neck','QY_Tunic','QY_Collar')):
        if n=='QY_Head_H35':
            # The dark strip at +16 degrees is painted into the original submental triangles.
            ids=np.array([p.vertices[:] for p in m.polygons])
            px,py,pz=v[ids].mean(1).T
            sub=(abs(px)<60)&(pz<1487)&(py<-9)&(py>-101)
            sub|=(abs(px)<54)&(pz<1506)&(py>-41)&(py<19)&(pz>1455)
            ix,iy=np.clip(uv(m).astype(int),0,2047).T
            pigment=tex('Head')[1][iy,ix,:3].reshape(-1,3,3).mean(1)
            skin_hue=pigment[:,0]>pigment[:,2]*1.08
            sub&=skin_hue
            st['submental_faces']=int(sub.sum())
            for i in np.where(sub)[0]:m.polygons[int(i)].material_index=1
        # Shared tangent field over the orbit. Taper on the cheeks, retain hair normals.
        face=unit(np.stack([x*.0104,-np.ones(len(x)),(z-1551)*.004],1))
        nose=np.exp(-(x/8.8)**2-((z-1538)/8)**2)
        face[:,0]+=.19*x/6*nose
        face[:,2]+=.29*(z-1538)/6*nose
        face=unit(face)
        neck=unit(np.stack([x*.016,-np.ones(len(x)),.12+.54*ramp(1410,1360,z)],1))
        w=np.zeros(len(x))
        if n.startswith(('Lid','OrbitalWall')):
            w[:]=1
        elif n=='QY_Head_H35':
            w=ramp(76,61,a)*ramp(1497,1532,z)*ramp(1595,1570,z)*ramp(-36,-62,y)*(1-ramp(1545,1552,z)*ramp(-99,-108,y))
            jaw=ramp(1506,1488,z)*ramp(1444,1459,z)*ramp(69,41,a)*ramp(-15,-40,y)
            w=np.maximum(w,jaw*.94)
            face[:,2]-=.22*jaw*ramp(-95,-63,y)
            face=unit(face)
        skin=np.array([m.materials[p.material_index].name.lower()=='qy_skin' for p in m.polygons])
        skin=np.repeat(skin,[p.loop_total for p in m.polygons])
        q=ramp(1454,1484,z)[:,None]
        target=unit(q*face+(1-q)*neck)
        if n=='QY_Head_H35':
            lateral=ramp(27,39,a)*ramp(-52,-21,y)*ramp(28,8,y)*ramp(1516,1490,z)*ramp(1442,1478,z)
            side=unit(np.stack([x,y-6,-.13*a],1))
            target=unit(target*(1-lateral[:,None])+side*lateral[:,None])
            w=np.maximum(w,lateral*np.bincount(ids.ravel(),weights=np.repeat(skin_hue,3),minlength=len(v)).clip(0,1))
        weight=np.where(skin,np.maximum(w[li],ramp(19,-8,y[li])),w[li])[:,None]
        m.normals_split_custom_set(unit((1-weight)*normal+weight*target[li]).tolist())
        # Linear base values, encoded explicitly for the Wear test import.
        tone=np.ones(len(x))
        if n=='QY_Head_H35':
            tone-=.075*ramp(1489,1468,z)*ramp(-93,-58,y)*ramp(1422,1458,z)
        if n.startswith(('Lid','OrbitalWall')):
            tone-=.055*np.exp(-((a-38)/19)**2-((z-1570)/8)**2)
        else:
            tone-=.13*np.exp(-((z-1444)/26)**2)*ramp(12,-23,y)
            tone-=.086*np.exp(-((z-1377-.29*a)/4.2)**2)*ramp(2,19,a)
            tone-=.052*ramp(24,56,a)*ramp(1475,1442,z)
        tints[n]=np.outer(tone,[1.,.651,.418])[li]
        st['skin_corners']=int(skin.sum())
    if n.startswith(('QY_Sleeve','QY_Tunic')):
        if cloth is None:cloth=tex('Cloth')[1]
        u=uv(m)
        xx,yy=np.clip(u.astype(int),0,2047).T
        src=cloth[yy,xx,:3].astype(float)
        rgb=np.where(src<.04045,src/12.92,((src+.055)/1.055)**2.4)
        # Rebuild only the shoulder seam valley. Keep original UV, highlights and cloth weave elsewhere.
        band=ramp(126,151,a)*ramp(207,183,a)*ramp(1165,1220,z)
        gain=.94+.4*ramp(1340,1390,z)
        ref=np.outer(gain,[.026,.108,.139])[li]
        dark=ramp(.112,.025,rgb[:,1])
        mix=(dark*band[li])[:,None]
        fill=rgb*(1-mix)+ref*mix
        patch=bpy.data.materials.new('ART29_Study_'+n)
        m.materials.append(patch)
        j=len(m.materials)-1
        hit=[0,0]
        if n not in tints:tints[n]=fill.copy()
        for p in m.polygons:
            if p.material_index!=0:continue
            ix=list(p.loop_indices)
            X,Y,Z=v[li[ix]].mean(0)
            if 126<abs(X)<210 and Z>1165 and src[ix,1].mean()<.63:
                p.material_index=j
                tints[n][ix]=fill[ix]
                hit[0]+=1
            elif n=='QY_Tunic' and abs(X)<37 and Y<-37 and 1325<Z<1404:
                c=src[ix].mean(0)
                if c[0]>c[2]+.048 or abs(X)<30:
                    p.material_index=j
                    hit[1]+=1
        st['shoulder_chest_faces']=hit
    m.update()

def color(o,p,i,mat,attr):
    n=o.name
    if n in tints and (mat.name.lower()=='qy_skin' or mat.name.startswith('ART29_Study_')):
        attr.data[i].color_srgb=(*tints[n][i],1.)
    elif n.startswith(('Brow_','RimUpper_','Pupil_','Limbus_')):
        attr.data[i].color_srgb=(*[v**1.52 for v in attr.data[i].color_srgb[:3]],1.)
    elif n.startswith('Iris_'):
        c=np.array(attr.data[i].color[:3])
        attr.data[i].color_srgb=(*np.clip(c*[.95,.72,.98]+[0,.009,.018],0,1),1.)
