"""Isolated FitA sleeve and surface audit, use pinned animation sources."""
import os, runpy, json, bpy
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

here = Path(__file__).resolve().parent
os.environ["TA10_TAKE"] = "C2"
batch = runpy.run_path(str(here/"batch.py"))
test = runpy.run_path(str(here/"fit_test.py"))
fit = test["fit"]
dest = batch["WORK"]/"Surface"
dest.mkdir(exist_ok=True)
origin = runpy.run_path(str(here/"fit_mesh.py"))
assert batch["digest"](origin["FILE"])==origin["SHA"]
obj = bpy.data.objects


def setup():
    global sc,rig,obj
    bpy.ops.wm.open_mainfile(filepath=str(origin["FILE"]),load_ui=False,use_scripts=False)
    obj = bpy.data.objects
    sc = bpy.context.scene
    rig = obj["Armature"]
    for src,sha,labels in batch["sources"]:
        assert batch["digest"](src)==sha
        with bpy.data.libraries.load(str(src),link=False) as (_,lib):
            lib.actions = ["A_QY_"+k for k in labels.split()]


def pose(name,seconds):
    rig.animation_data_clear()
    test["pose"](knee=seconds if name=="knee" else 0)
    if name not in ("rest","knee"):
        a = bpy.data.actions["A_QY_"+name]
        ad = rig.animation_data_create()
        ad.action = a
        ad.action_slot = a.slots[0]
        f = 1+60*seconds
        sc.frame_set(int(f),subframe=f%1)
    return bpy.context.evaluated_depsgraph_get()


def arr(seq,key,n,dtype=np.float32):
    v = np.empty(len(seq)*n,dtype)
    seq.foreach_get(key,v)
    return v.reshape(-1,n)


def pos(k,dep=None):
    o = obj["QY_"+k]
    return arr((o.evaluated_get(dep) if dep else o).data.vertices,"co",3)


def matches(a,b):
    aa = {tuple(v):i for i,v in enumerate(pos(a))}
    return np.array([(aa[tuple(v)],j) for j,v in enumerate(pos(b)) if tuple(v) in aa],int).reshape(-1,2).T



def stats(data):
    return [round(float(v),5) for v in np.percentile(data,[0,50,95,100])]


def texture():
    images = {}
    out = {}
    for image in list(bpy.data.images):
        if not image.name.startswith("Color_"):
            continue
        w,h = image.size
        buf = np.empty(w*h*4,np.float32)
        image.pixels.foreach_get(buf)
        part = "Head" if "5def688b" in image.name else "Cloth"
        images[part] = buf.reshape(h,w,4)
        image.filepath_raw = str(dest/(part+".png"))
        image.file_format = "PNG"
        image.save()
        after = bpy.data.images.load(image.filepath_raw,check_existing=False)
        other = np.empty_like(buf)
        after.pixels.foreach_get(other)
        out[part] = dict(size=[w,h],color=after.colorspace_settings.name,
                         png_error=float(abs(other-buf).max()))
    for k in ("Belt","Tail_L","Sleeve_R","Tunic","Collar","Head_H35","BackFlap"):
        m = obj["QY_"+k].data
        im = images["Head" if k=="Head_H35" else "Cloth"]
        h,w,_ = im.shape
        uv = arr(m.uv_layers.active.data,"uv",2).reshape(-1,3,2)
        co = pos(k)[arr(m.loops,"vertex_index",1,np.int32).reshape(-1,3)]
        xyz = co.mean(1)
        normals = arr(m.polygons,"normal",3)
        custom = arr(m.corner_normals,"vector",3).reshape(-1,3,3).mean(1)
        u,v = (uv.mean(1)%1*[w,h]).astype(int).T
        rgb = im[v,u,:3]
        lum = rgb@[.2126,.7152,.0722]
        area = abs(np.linalg.det(uv[:,1:]-uv[:,:1]))*w*h/2
        mask = arr(m.polygons,"material_index",1,np.int32)[:,0]==0
        for side,cond in {"all":mask,"front":(normals[:,1]<-.4),
                          "back":(normals[:,1]>.4)}.items():
            ids = mask&cond
            if ids.any():
                out[k+"_"+side] = dict(tris=int(ids.sum()),uv_zero=int((area[ids]<1e-6).sum()),
                    opposite=int(((custom[ids]*normals[ids]).sum(1)<0).sum()),
                    lum=stats(lum[ids]),white=int((rgb[ids].min(1)>.55).sum()),
                    median_rgb=np.round(np.median(rgb[ids],0),4).tolist())
    out["detail_linear"] = {k:list(bpy.data.materials[k].diffuse_color[:3])
                            for k in ("QY_white","QY_Skin","QY_skin","QY_light")}
    return out


def set_weights(o,v,weights):
    groups = o.vertex_groups
    for g in list(v.groups):
        groups[g.group].remove([v.index])
    for k,w in weights.items():
        if w>0:
            (groups.get(k) or groups.new(name=k)).add([v.index],w,"REPLACE")


def yoke():
    obj = bpy.data.objects
    r = fit["ramp"]
    for k in ("Tunic","Sleeve_R","Sleeve_L","Collar"):
        o = obj["QY_"+k]
        for v in o.data.vertices:
            x,y,z = v.co*100
            a = abs(x)
            if k=="Collar" and a<4:
                continue
            e = (a-30.7)*.5-(z-113.8)*.866
            if k.startswith("Sleeve") and e>=-5:
                continue
            side = "_l" if x>0 else "_r"
            upper = r(a,10,22)*r(z,143,134)
            if k.startswith("Sleeve"):
                upper += (1-upper)*r(e,-9,-5)
            clav = r(a,5,14.5)*r(z,120,137)
            mid = r(z,131,114)
            set_weights(o,v,{"upperarm"+side:upper,"clavicle"+side:(1-upper)*clav,
                            "spine_02":(1-upper)*(1-clav)*(1-mid),"spine_01":(1-upper)*(1-clav)*mid})
        o.data.update()
    bpy.context.view_layer.update()


pairs = [("Tunic",k) for k in ("Sleeve_R","Sleeve_L","Collar")]

parts = [("Sleeve_R","Tunic"),("Head_H35","Collar"),("FrontFlap","Trouser_L"),("Tail_L","Trouser_L")]


def cases(mode):
    out = {}
    for name,t in [("rest",0),("DodgeRight",.13),("RunBack",.2),("DodgeBack",.166),("Run",.6),("knee",78)]:
        dep = pose(name,t)
        row = {}
        for (a,b),(i,j) in seams.items():
            gap = np.linalg.norm(pos(a,dep)[i]-pos(b,dep)[j],axis=1)*1000
            row[b] = dict(count=len(i),gap_mm=stats(gap),over_mm=int((gap>1).sum()))
        row["pairs"] = [len(BVHTree.FromObject(obj["QY_"+a],dep).overlap(BVHTree.FromObject(obj["QY_"+b],dep))) for a,b in parts]
        if name=="DodgeRight":
            target = pos("Tunic",dep)[seams["Tunic","Sleeve_R"][0]].mean(0)
            draw(target,(-.75,1,.12),.47,mode)
            draw(target,(-.9,-1,.12),.47,mode+2)
        print(name,mode,[row[b]["gap_mm"][-1] for _,b in pairs],row["pairs"],flush=True)
        out[name+"_"+str(t)] = row
    return out


folder = dest
if __name__=="__main__":
    setup()
    sc.render.engine = 'CYCLES'
    sc.cycles.device = "CPU"
    sc.cycles.samples = 5
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 2
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.render.resolution_percentage = 100
    sc.render.resolution_x,sc.render.resolution_y = 480,540
    sc.world = bpy.data.worlds.new("Study")
    sc.world.color = (.15,.18,.22)
    cam = bpy.data.objects.new("TA",bpy.data.cameras.new("TA"))
    sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    sc.camera = cam
    for i,(loc,power) in enumerate([((-2,-3,4),270),((3,-2,2.3),130),((1,1,3),155)]):
        o = bpy.data.objects.new(str(i),bpy.data.lights.new(str(i),'AREA'))
        sc.collection.objects.link(o)
        o.data.energy,o.data.size = power,2.2
        o.location = loc
        o.rotation_euler = (Vector((0,0,1.2))-o.location).to_track_quat('-Z','Y').to_euler()


def draw(target,view,width,n):
    cam.location = Vector(target)+Vector(view).normalized()*3
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = width
    sc.render.filepath = str(folder/(str(n).zfill(4)+".png"))
    bpy.ops.render.render(write_still=True)



if __name__=="__main__":
    seams = {(a,b):matches(a,b) for a,b in pairs}
    results = dict(texture=texture(),pairs=parts,before=cases(0))
    yoke()
    results["after"] = cases(1)
    assert all(row[k]["gap_mm"][-1]<.001 for row in results["after"].values() for a,k in pairs)
    (dest/"surface.json").write_text(json.dumps(results,indent=2))
