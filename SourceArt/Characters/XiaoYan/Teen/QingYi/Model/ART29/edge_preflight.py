"""Read-only FitB and Hem03 study. Run from a private copy, no saved mesh."""
from pathlib import Path
import sys,hashlib,time,json,runpy,csv,math
import numpy as np
import bpy

root=Path(__file__).resolve().parent
obs=bpy.data.objects
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e'
cuts=dict(Sleeve_R=(7614,3947), Sleeve_L=(7338,3807), Cuff_R=(4766,2519),
          Cuff_L=(4764,2518), Collar=(5788,3114), Tail_L=(7555,3873),
          FrontFlap=(12470,6557), BackFlap=(8860,4662))

def pairs(m,f0,v0):
    xyz=np.array([v.co[:] for v in m.vertices])*1000
    def norm(v):return np.linalg.norm(v)
    # The two triangles of a quad need not be consecutive in Blender.
    neighbors={}
    both={}
    for i in range(f0,len(m.polygons)):
        p=m.polygons[i]
        a=[v for v in p.vertices if v<v0]
        b=[v for v in p.vertices if v>=v0]
        assert len(a)+len(b)==3 and len(a) and len(b)
        both[i]=a,b
        for v in b:
            neighbors.setdefault(v,set()).update(a)
    peer={v:min(ids,key=lambda j:abs(norm(xyz[v]-xyz[j])-1.7)) for v,ids in neighbors.items()}
    grouped={}
    for i,(a,b) in both.items():
        k=tuple(sorted(set(a+[peer[v] for v in b])))
        grouped.setdefault(k,[]).append(i)
    assert len(peer)==len(set(peer.values()))==len(xyz)-v0
    assert max(abs(norm(xyz[v]-xyz[j])-1.7) for v,j in peer.items())<.0001
    assert all(len(e)==2 and len(ids)==2 for e,ids in grouped.items())
    return peer,grouped

def routes(edges):
    # Follow boundary segments. Never stitch across a branch (the sash has one).
    at={}
    for u,v in edges:
        at.setdefault(u,set()).add(v)
        at.setdefault(v,set()).add(u)
    todo=set(edges)
    while todo:
        tips=[x for e in sorted(todo) for x in e if len(at[x])!=2]
        x=min(tips) if tips else min(todo)[0]
        route=[]
        while True:
            choices=[y for y in sorted(at[x]) if tuple(sorted((x,y))) in todo]
            if not choices:break
            y=choices[0]
            todo.remove(tuple(sorted((x,y))))
            route.append((x,y))
            x=y
            if len(at[x])!=2:break
        yield route


def areas(uv):
    d=uv[:,1]-uv[:,0]
    e=uv[:,2]-uv[:,0]
    return (d[:,0]*e[:,1]-e[:,0]*d[:,1])*.5


def slot(mat):
    if not mat.name.startswith("tripo_"):return "Detail"
    return "Head" if "5def688b" in mat.name else "Cloth"


def run(out):
    start=time.perf_counter()
    out.mkdir(exist_ok=False)
    im,=[i for i in bpy.data.images if i.name.startswith('Color_ff53806d')]
    assert list(im.size)==[2048,2048]
    buf=np.empty(2048*2048*4,np.float32)
    im.pixels.foreach_get(buf)
    assert im.colorspace_settings.name=='sRGB' and not im.is_float
    img=buf.reshape(2048,2048,4)
    # Byte images expose sRGB codes in this Blender build; use linear values for float buffers.
    rgb=img[:,:,:3]
    rgb[:]=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    target=np.zeros_like(img)
    totals=dict(Head=0,Cloth=0,Detail=0)
    mapping={}
    report={}
    plan=[]
    for o in sorted(bpy.context.scene.objects,key=lambda x:x.name):
        if o.type!='MESH':continue
        m=o.data
        bins=[slot(mat) for mat in m.materials]
        mapping[o.name]=dict(slots=bins,triangles=len(m.loop_triangles),has_uv=bool(m.uv_layers))
        for tri in m.loop_triangles:totals[bins[tri.material_index]]+=1
    assert sum(totals.values())==303066
    rows=[]
    for name,(f0,v0) in cuts.items():
        m=obs['QY_'+name].data
        peer,groups=pairs(m,f0,v0)
        xyz=np.array([v.co[:] for v in m.vertices])*1000
        uv=m.uv_layers.active
        data=np.array([v.uv[:] for v in uv.data])*2048
        assert len(data)==3*len(m.polygons)
        before=abs(areas(data.reshape(-1,3,2)))
        assert np.all(before[f0:]<1.e-6)
        neighbors={}
        for f in list(m.polygons)[:f0]:
            for e in f.edge_keys:
                if e in groups:
                    assert e not in neighbors
                    neighbors[e]=f
        assert len(neighbors)==len(groups)
        routes0=list(routes(groups))
        report[name]=dict(first_face=f0,near_zero=len(before)-f0,routes=len(routes0),
                          total_mm=round(sum(np.linalg.norm(xyz[u]-xyz[v]) for u,v in groups),3))
        new=data.copy()
        for path in routes0:
            width=0
            batch=[]
            for u,v in path:
                length=max(3,math.ceil(np.linalg.norm(xyz[u]-xyz[v])*1.1))
                if width+length>2016:
                    plan.append((width,batch))
                    batch=[]
                    width=0
                edge=tuple(sorted((u,v)))
                face=neighbors[edge]
                idx=list(face.vertices)
                source=data[list(face.loop_indices)]
                t=(np.arange(length)+.5)/length
                q=source[idx.index(u)]+t[:,None]*(source[idx.index(v)]-source[idx.index(u)])
                # Sample one texel inward on the source triangle and pin to the correct side of the seam.
                off=source.mean(axis=0)-q
                q+=off/np.maximum(1,np.linalg.norm(off,axis=1,keepdims=True))
                x,y=np.clip(q.astype(int),0,2047).T
                color=img[y,x].copy()
                mat=m.materials[face.material_index]
                if slot(mat)=='Detail':color[:]=mat.diffuse_color[:]
                batch.append((name,u,v,groups[edge],face.index,peer,m,new,length,color))
                width+=length
            plan.append((width,batch))
        rows.append((name,m,f0,data,new))
    shelves=[]
    packed=[]
    for width,batch in sorted(plan,key=lambda a:-a[0]):
        row=next((i for i,x in enumerate(shelves) if x+width+16<=2048),len(shelves))
        if row==len(shelves):shelves.append(0)
        x=shelves[row]+8
        y=20*row+8
        assert y+12<=2048
        packed.append(dict(piece=batch[0][0],x=x,y=y,width=width))
        startx=x
        for name,u,v,faces,src,peer,m,new,length,color in batch:
            for j in faces:
                f=m.polygons[j]
                for l,k in zip(f.loop_indices,f.vertices):
                    new[l]=[x+int(peer.get(k,k)==v)*length,y+int(k in peer)*4]
            indices=np.array(faces)
            local=new.reshape(-1,3,2)[indices]
            winding=areas(local)
            assert np.all(winding>0) or np.all(winding<0)
            if np.all(winding<0):
                local[:,:,1]=2*y+4-local[:,:,1]
                new.reshape(-1,3,2)[indices]=local
            target[y-8:y+12,x:x+length]=color
            x+=length
        target[y-8:y+12,startx-8:startx]=target[y-8:y+12,startx:startx+1]
        target[y-8:y+12,x:x+8]=target[y-8:y+12,x-1:x]
        shelves[row]=x+8
    flat={}
    for name,m,f0,old,new in rows:
        # A throw-away per-loop layer on a private mesh, outside any production atlas.
        probe=m.uv_layers.new(name='ART29_TestOnly',do_init=False)
        probe.data.foreach_set('uv',np.ascontiguousarray(new/2048,np.float32).ravel())
        read=np.array([v.uv[:] for v in probe.data])*2048
        assert np.array_equal(old[:3*f0],read[:3*f0])
        a=areas(read.reshape(-1,3,2))[f0:]
        assert min(a)>=6
        report[name].update(min_px2=float(min(abs(a))),negative_winding=int(sum(a<0)),
                            remaining=int(sum(abs(a)<1.e-6)))
        flat[name]=read[3*f0:].reshape(-1,3,2).astype(np.uint16)
        m.uv_layers.remove(probe)
    assert sum(v['near_zero'] for v in report.values())==5694
    np.savez_compressed(out/'corners.npz',**flat)
    trial=bpy.data.images.new('EdgeTrial',width=2048,height=2048,alpha=True,float_buffer=True)
    trial.colorspace_settings.name='Linear Rec.709'
    trial.pixels.foreach_set(target.ravel())
    scene=bpy.context.scene
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.image_settings.color_depth='8'
    trial.save_render(str(out/'EdgeTrial.png'),scene=scene)
    readback=bpy.data.images.load(str(out/'EdgeTrial.png'),check_existing=False)
    buf2=np.empty_like(buf)
    readback.pixels.foreach_get(buf2)
    sampled=buf2.reshape(target.shape)
    rgb=sampled[:,:,:3]
    rgb[:]=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    peak=float(np.max(np.abs(target-sampled)))
    assert peak<.015,peak
    result=dict(max_roundtrip=peak,slots=totals,source_map=mapping,pieces=report,rectangles=packed,
                shelf_height=20*len(shelves),reserved_px=sum(shelves)*20,
                seconds=round(time.perf_counter()-start,3))
    (out/'uv.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(totals,len(plan),len(shelves),result['seconds'])


if __name__=='__main__':run(Path(sys.argv[-1]).resolve())
