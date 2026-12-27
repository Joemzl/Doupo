"""TA-10 FitB offline continuous playback. Keep the study library immutable."""
from pathlib import Path
import bpy, math, runpy, json, sys
from mathutils import Vector
import numpy as np

here = Path(__file__).resolve().parent
b = runpy.run_path(str(here/"fit_b.py"))
batch,work,fit = [b[k] for k in ("batch","work","fit")]
source = b["h2"].with_name("QY_01_FitB_Study.blend")
assert batch["digest"](source)=="dc78973c67d5ada0c62b6cf5aec36d0f9d1029ed104d170d1486a42a0746b03e"
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
obj = bpy.data.objects
rig = obj["Armature"]
sc = bpy.context.scene
revised = "--c3" in sys.argv
folder = work/("FramesC3" if revised else "Frames")
film = "--film" in sys.argv
folder.mkdir(exist_ok=True)
arr = b["surface"]["arr"]
blend = b["arc"]["hand"]["blend"]
bones = rig.pose.bones
tracks = {}


def apply_surface():
    src = batch["BASE"].parent/"ART-29"/batch["Q"]/"Model/ART29/hem_preview_color.py"
    assert batch["digest"](src)=="5e1b7b053581cb2edf94beab9acfd52b3251a965e2c656f95a8e523ff20442aa"
    sync = runpy.run_path(str(src))["sync_materials"]
    assert sync()==5 and sync()==0
    shirt = obj["QY_Tunic"]
    co = {v.co[:]:v.index for v in shirt.data.vertices}
    for k,n in (("Belt",180),("Collar",174),("Sleeve_R",156),("Sleeve_L",162)):
        pairs[k] = [(co[v.co[:]],v.index) for v in obj["QY_"+k].data.vertices if v.co[:] in co]
        assert len(pairs[k])==n
    start = max(shirt.data.vertices[i].co.z for i,j in pairs["Belt"])
    end = min(1.175,min(shirt.data.vertices[i].co.z for k,p in pairs.items() if k!="Belt" for i,j in p)-.003)
    count = 0
    for v in shirt.data.vertices:
        if v.co.z>=end:
            continue
        t = fit["ramp"](v.co.z,start,end)
        w = {shirt.vertex_groups[g.group].name:g.weight*t for g in v.groups}
        w["pelvis"] = 1-t
        b["surface"]["set_weights"](shirt,v,w)
        count += 1
    assert count==3195
    shirt.data.update()
    rig.update_tag()
    bpy.context.view_layer.update()
    print("surface",count,start,end)


def assess():
    from mathutils.bvhtree import BVHTree
    dep = bpy.context.evaluated_depsgraph_get()
    def tree(n):
        return BVHTree.FromObject(obj[n],dep)
    def p(k):
        return arr(obj["QY_"+k].evaluated_get(dep).data.vertices,"co",3)
    shirt = p("Tunic")
    error = {}
    for name,ij in pairs.items():
        a,c = np.array(ij).T
        error[name] = float(np.linalg.norm(shirt[a]-p(name)[c],axis=1).max()*1000)
    assert max(error.values())<.001
    parts = ["QY_Palm_L"]+["Digit_"+s+"_L" for s in ("Index","Middle","Ring","Thumb","Pinky")]
    palm = [tree(n) for n in parts]
    other = {}
    for k in ("Trouser_L","Belt","Tunic","Lining_L"):
        shape = tree("QY_"+k)
        other[k] = sum(len(shape.overlap(a)) for a in palm)
    other["head_collar"] = len(tree("QY_Collar").overlap(tree("QY_Head_H35")))
    clearance = None
    if any(other[k] for k in ("Lining_L","Trouser_L","Belt")):
        # A diagnostic translation of the hand only. No rig, reach or action edit.
        obstacles = [tree("QY_"+k) for k in ("FrontFlap","Tail_L","Lining_L","Facing_L","Tunic","Belt","Trouser_L")]
        local = matrix("pelvis")[:3,0]
        hand = []
        for n in parts:
            m = obj[n].evaluated_get(dep).data
            hand.append((arr(m.vertices,"co",3),[f.vertices[:] for f in m.polygons]))
        for mm in range(5,161,5):
            moved = [BVHTree.FromPolygons((v+local*.001*mm).tolist(),f,all_triangles=True) for v,f in hand]
            if not any(a.overlap(c) for a in moved for c in obstacles):
                clearance = mm
                break
    return dict(error_mm=error,overlap=other,hand_shift_mm=clearance)


def c3_tracks():
    review = runpy.run_path(str(here/"fit_c3.py"))
    assert batch["digest"](review["src"])==review["sha"]
    with bpy.data.libraries.load(str(review["src"]),link=False) as (_,lib):
        lib.actions = ["A_QY_"+k for k in review["names"]]
    ad = rig.animation_data_create()
    for a in lib.actions:
        k,dur,n = review["names"][a.name[5:]]
        ad.action = a
        ad.action_slot = a.slots[0]
        samples = []
        for i in range(n+1):
            f = 1+60*i*dur/n
            sc.frame_set(int(f),subframe=f%1)
            samples.append({p.name:(p.rotation_quaternion.normalized(),p.location.copy()) for p in bones})
        tracks[k] = dur,samples
    ad.action = None


def sample_tracks():
    for path,h,names in batch["sources"]:
        assert batch["digest"](path)==h
        with bpy.data.libraries.load(str(path),link=False) as (_,lib):
            lib.actions = ["A_QY_"+k for k in names.split()]
        ad = rig.animation_data_create()
        for a in lib.actions:
            ad.action = a
            ad.action_slot = a.slots[0]
            spec = batch["plan"]["clips"][a.name]
            n,dur = spec["samples"]-1,spec["duration_s"]
            samples = []
            for i in range(n+1):
                f = 1+60*i*dur/n
                sc.frame_set(int(f),subframe=f%1)
                samples.append({p.name:(p.rotation_quaternion.normalized(),p.location.copy()) for p in bones})
            tracks[a.name[5:]] = (dur,samples)
        ad.action = None


def at(k,t):
    d,rows = tracks[k]
    f = min(1,max(0,t/d))*(len(rows)-1)
    i = min(int(f),len(rows)-2)
    return blend(rows[i],rows[i+1],f-i)


def move(k,t):
    for name in list(rig.keys()):
        if name.startswith("Test_"):
            rig[name] = 0.
    rig.update_tag()
    if k=="Knee":
        b["test"]["pose"](knee=78*math.sin(math.pi*t/1.5)**2)
        return
    if k in ("Run","RunBack"):
        pose = at(k+"Start",t) if t<.2 else at(k,(t+.1)%.6) if t<1.1 else at(k+"Stop",t-1.1)
        flex = .58*min(fit["ramp"](t,0,.08),fit["ramp"](t,1.3,1.18))
        hands = (flex,flex)
    else:
        pose = at(k,t)
        hands = (0.,0.) if k in ("Jump","Land") else (.12,.78)
    for name,(q,v) in pose.items():
        bones[name].rotation_quaternion = q
        bones[name].location = v
    fit["set_face"](0,0,0,*hands)


def ramp(a,b,x):
    f = np.clip((x-a)/(b-a),0,1)
    return f*f*(3-2*f)


def matrix(k):
    p = bones[k]
    return np.array(p.matrix@p.bone.matrix_local.inverted())


# Re-evaluate the d48f911 hip/panel study in pelvis space, including the cut-edge facing.
def update(turn_in=0):
    pelvis = matrix("pelvis")
    rel = np.linalg.inv(pelvis)
    left,right = [rel@matrix("thigh_"+s) for s in "lr"]
    direction = -left[:3,2]
    rx,ry,rz = -right[:3,2]
    angle = np.clip(np.arctan2(-direction[1],-direction[2]),0,np.radians(96))
    degree = np.degrees(angle)
    ar = np.arctan2(-ry,-rz)
    k = degree/78
    drift = direction[0]
    wx,wy,wz = (rel@np.array([*bones["hand_l"].head,1.]))[:3]*1000
    fold = ramp(1200,1080,wz)*ramp(-100,-176,wy)*ramp(-308,-260,wy)*ramp(275,176,wx)
    for name,(o,key,xyz,w) in base.items():
        x,y,z = xyz.T
        p = xyz.copy()
        if name=="Lining_L":
            t,ph = np.divmod(np.arange(len(p)),40)
            t,ph = t/12,ph*math.pi/20
            u,v = np.sin(ph),np.cos(ph)
            p[:,1] -= t*(127*np.sin(angle)+82*v*(np.cos(angle)-1))
            p[:,2] += t*(127*(1-np.cos(angle))+82*v*np.sin(angle))
        elif name.startswith("Trouser"):
            s = 1 if name.endswith("L") else -1
            a = ramp(735,823,z)
            p[:,:2] += (np.array([s*88,-28])-p[:,:2])*(a*(.158 if s>0 else .16))[:,None]
            p[:,2] -= 8*a
            if s>0:
                p[:,2] -= 14*ramp(796,854,z)*k**3
                p[:,1] += k**3*a*7+ramp(48,25,x)*ramp(-135,-165,y)*ramp(779,799,z)*16
                ids = z>675
                temp = p[ids]@left[:3,:3].T+1000*left[:3,3]
                delta = ramp(67,94,degree)*np.maximum(0,temp[:,2]-953)*.6*ramp(-245,-154,temp[:,1])
                p[ids] -= delta[:,None]*left[2,:3]
        elif name=="Tail_L":
            t = ramp(1045,964,z)
            th = angle*.29
            p[:,0] += (9+k*23)*t+6.5*ramp(1051,1033,z)+max(0,drift-.085)*ramp(1048,791,z)*400
            p[:,1] = -51+(y+51)*np.cos(th)-(1045-z)*np.sin(th)-4*t
            p[:,2] = 1045-(1045-z)*np.cos(th)-(y+51)*np.sin(th)
        elif name in ("BackFlap","FacingRear_L"):
            p[:,1] += k*ramp(-35,30,x)*ramp(986,872,z)*6
            if name=="BackFlap":
                p[:,0] -= 5*ramp(0,-100,x)*ramp(961,864,z)
                th = max(0,-ar)*ramp(36,-34,x)
                p[:,1] += 7*ramp(0,-80,x)*ramp(964,859,z)+(y-45)*(np.cos(th)-1)+(1043-z)*np.sin(th)
                p[:,2] += (1043-z)*(1-np.cos(th))+(y-45)*np.sin(th)
        else:
            th = angle*ramp(-70,35,x)*ramp(1050,990,z)*.99
            py = -121+38*ramp(60,132,x)
            dy = y-py-ramp(0,105,x)*ramp(-91,-30,y)*ramp(1043,955,z)*k*17
            p[:,0] += k*ramp(-10,130,x)*ramp(1046,935,z)*15+max(0,drift-.09)*ramp(46,136,x)*ramp(1045,834,z)*205
            p[:,1] = py+dy*np.cos(th)-(1043-z)*np.sin(th)+fold*ramp(10,79,x)*ramp(964,859,z)*(94+turn_in)
            p[:,2] = 1043-(1043-z)*np.cos(th)-dy*np.sin(th)+10*ramp(0,120,x)*k*ramp(1044,987,z)
            p[:,2] += ramp(78,94,degree)*ramp(1047,946,z)*ramp(-52,35,x)*18
            if name=="FrontFlap":
                th = max(0,ar)*ramp(45,-48,x)
                p[:,1] += (y+95)*(np.cos(th)-1)-(1043-z)*np.sin(th)
                p[:,2] += (1043-z)*(1-np.cos(th))-(y+95)*np.sin(th)
        if name in ("FrontFlap","BackFlap"):
            p[:,0] += min(0,rx-.04)*ramp(-42,-112,x)*ramp(1038,809,z)*175
        if w is not None:
            mat = (w@np.array([np.eye(4),left,right]).reshape(3,16)).reshape(-1,4,4)
            p = np.linalg.solve(mat[:,:3,:3],(p-1000*mat[:,:3,3])[:,:,None])[:,:,0]
        key.data.foreach_set("co",np.ascontiguousarray(p*.001,dtype=np.float32).ravel())
        o.data.update()
    bpy.context.view_layer.update()
    return [round(float(x),4) for x in (degree,drift,fold)]


def init():
    out = {}
    for name in b["pieces"]:
        o = obj[name]
        key = o.shape_key_add(name="Preview",from_mix=False)
        key.value = 1.
        p = arr(o.data.vertices,"co",3).astype(float)*1000
        w = None
        if name[3:] in ("Tail_L","FrontFlap","BackFlap"):
            w = np.zeros((len(p),3))
            for v in o.data.vertices:
                for g in v.groups:
                    w[v.index,("pelvis","thigh_l","thigh_r").index(o.vertex_groups[g.group].name)] = g.weight
            assert np.allclose(w.sum(1),1)
        out[name[3:]] = o,key,p,w
    return out


pairs = {}
if __name__=="__main__":
    sc.render.engine = 'CYCLES'
    sc.cycles.device = "CPU"
    sc.cycles.samples = 2
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 2
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.render.resolution_percentage = 100
    sc.render.resolution_x,sc.render.resolution_y = 448,448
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



    sample_tracks()
    pairs = {}
    if revised:
        apply_surface()
        c3_tracks()
    base = init()
    report = []
    poses = {}
    panels = {}
    export = "--pack" in sys.argv
    def capture(frame):
        poses[str(frame)] = dict(bones={k:[*bones[k].rotation_quaternion,*bones[k].location] for k in bones.keys()},
                                 controls={k:float(rig[k]) for k in ("Fist_L","Fist_R","Blink","Collar_L")},
                                 sample=report[-1])
        for k,(o,key,xyz,w) in base.items():
            panels[str(frame)+"_QY_"+k] = arr(key.data,"co",3)

    checks = ["Run","RunBack","DodgeBack","DodgeBackSettle","Knee"]
    if revised:
        checks.extend(["Jump","Land","DodgeRight"])
    for name,n in zip(checks,(32,32,7,5,37,14,4,7)):
        for i in range(n):
            t = (i/24 if name!="DodgeBackSettle" else (7+i)/24-.28)
            if name=="Land":
                t = (14+i)/24-.55
            move(name,t)
            params = update(float(sys.argv[-1]) if "--fold" in sys.argv else 0.)
            m = b["metrics"]()
            hits = {a+"/"+c:v for a,g in m.items() for c,v in g.items() if v and a!="QY_Lining_L"}
            report.append(dict(clip=name,frame=i,t=t,hip=params,hits=hits,detail=assess() if revised else None))
            if export and len(report)-1 in (4,5,13,14,15,16,17,18,19,20,27,28,29,30,31,58,59,60,68,94,115,134):
                capture(len(report)-1)
            if film:
                center = bones["pelvis"].head.copy()
                center.z -= .1
                draw(center,(.72,-1,.14),1.23,len(report)-1)
                if revised and len(report)-1 in (13,18,29,59,94,134):
                    draw(center,(.32,1,.19),1.23,1000+len(report)-1)
                if revised and len(report)==135:
                    draw(bones["neck"].head,(-.6,-1,.08),.42,2200)
                    draw(bones["neck"].head,(-.6,1,.08),.42,2201)
            print(name,i,params,hits,flush=True)
    (work/(("C3_" if revised else "")+("film.json" if film else "preview.json"))).write_text(json.dumps(report,indent=2))

    if export:
        assert revised
        np.savez_compressed(work/"panels.npz",**panels)
        doc = dict(source=batch["digest"](source),panels=batch["digest"](work/"panels.npz"),
                   basis="QY_01 Blender 5.3 pose WXYZ, location m; shape key absolute pre-skin m",fps=24,poses=poses)
        (work/"poses.json").write_text(json.dumps(doc,indent=1,allow_nan=False))
