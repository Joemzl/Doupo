"""Create a FitB mesh with separable continuous pose correctives. Never rewrites the Study blend."""
from pathlib import Path
import bpy,runpy,math,json,shutil
from mathutils import Matrix
import numpy as np

here = Path(__file__).resolve().parent
env = runpy.run_path(str(here/"fit_b_movie.py"),run_name="wear")
fit,b,batch,rig,obj = [env[k] for k in ("fit","b","batch","rig","obj")]
work = batch["WORK"]/"BWear"
folder = work/"Wear/QYTest"
dest = "Doupo/Characters/XiaoYan/Teen/QingYi/Trials/FitB_v01"
assert work.resolve()==work and folder.resolve()==folder
folder.mkdir(exist_ok=True,parents=True)
arr = env["arr"]
r = env["ramp"]
env["apply_surface"]()
b["test"]["pose"]()



# Hem03 offsets are pelvis-space millimetres. The UE panels already follow pelvis only.
lib = work/"Hem03"
lib.mkdir(exist_ok=True)
source = here.parents[2].parent/"ART-29/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29"
for file,h in (("hem_b03.py","9e83c4bb40b566597478b6ddc603e8e914b750c0423513200de746256ed0c5b4"),
               ("Assembly/Hem03/index.json","ea801d0e0c942a82f9e56fb0419d694eabc32ca25f6a2863d213c7f1b075a29f"),
               ("Assembly/Hem03/Hem03.blend","5db1a46a6ede520985e50fddfbc15ee063dfec6331bf29561f40cc89e42d8765")):
    destfile = lib/Path(file).name
    assert batch["digest"](source/file)==h
    shutil.copyfile(source/file,destfile)
    assert batch["digest"](destfile)==h
parts = env["init"]()
delta = runpy.run_path(str(lib/"hem_b03.py"))["prepare"](parts,lib)

def shape(n,v,left=0,right=0,wide_l=0,wide_r=0,fold=0):
    x,y,z = v.T
    p = v.copy()
    la,ra = np.radians(max(0,left)),np.radians(max(0,right))
    s = max(0,left)/78.
    top = r(1044,900,z)
    # Extra clearance at the hidden trouser crown only. Leave the boot seam alone.
    if n.startswith("Trouser"):
        side = 1 if n.endswith("_L") else -1
        angle = max(0,left if side>0 else right)
        a = r(726,825,z)
        p[:,:2] += (np.array([side*88,-28])-p[:,:2])*(a*(.19+.09*r(45,86,angle)))[:,None]
        p[:,2] -= 10*a+24*r(790,850,z)*r(38,90,angle)
        p[:,1] += 10*r(3,32,side*x)*r(-116,-155,y)*a
    elif n=="Lining_L":
        t,ph = np.divmod(np.arange(len(p)),40)
        t,ph = t/12,ph*math.pi/20
        p[:,1] -= t*(127*np.sin(la)+82*np.cos(ph)*(np.cos(la)-1))
        p[:,2] += t*(127*(1-np.cos(la))+82*np.cos(ph)*np.sin(la))
        p[:,1] += 33*fold*r(1045,919,z)
    elif n=="Tail_L":
        th = la*.29
        t = r(1045,964,z)
        p[:,0] += (10+s*43)*t+7*r(1051,1033,z)+wide_l*r(1048,791,z)*172
        p[:,1] = -51+(y+51)*np.cos(th)-(1045-z)*np.sin(th)-5*t
        p[:,2] = 1045-(1045-z)*np.cos(th)-(y+51)*np.sin(th)
    elif n in ("FrontFlap","Facing_L"):
        a = la*r(-70,35,x)*r(1050,990,z)*.99
        py = -121+38*r(60,132,x)
        dy = y-py-r(0,105,x)*r(-91,-30,y)*r(1043,955,z)*s*17
        p[:,0] += s*r(-10,130,x)*r(1046,935,z)*15+wide_l*r(46,136,x)*r(1045,834,z)*80
        p[:,1] = py+dy*np.cos(a)-(1043-z)*np.sin(a)+fold*r(10,79,x)*r(964,859,z)*108
        p[:,2] = 1043-(1043-z)*np.cos(a)-dy*np.sin(a)+10*r(0,120,x)*s*r(1044,987,z)
        p[:,2] += r(78,94,left)*r(1047,946,z)*r(-52,35,x)*18
        p[:,1] -= 12*r(1040,880,z)
        p[:,1] -= r(0,85,x)*r(1010,863,z)*15*r(0,20,left)*r(50,25,left)
        if n=="FrontFlap":
            a = ra*r(45,-48,x)*r(1050,990,z)
            p[:,1] += (y+95)*(np.cos(a)-1)-(1043-z)*np.sin(a)
            p[:,2] += (1043-z)*(1-np.cos(a))-(y+95)*np.sin(a)
            edge = r(-10,-115,x)*r(1046,910,z)*r(20,70,right)
            p[:,2] += 44*edge
            p[:,0] -= 18*edge
    else:
        p[:,1] += s*r(-35,30,x)*r(986,872,z)*6
        p[:,1] += 15*r(1040,886,z)
        p[:,0] += wide_l*r(25,118,x)*top*55
        for angle,side in ((left,1),(right,-1)):
            a = np.radians(max(0,-angle))*r(-36,34,side*x)*r(1050,990,z)
            p[:,1] += (y-45)*(np.cos(a)-1)+(1043-z)*np.sin(a)
            p[:,2] += (1043-z)*(1-np.cos(a))+(y-45)*np.sin(a)
    if n in ("BackFlap","FrontFlap"):
        p[:,0] -= wide_r*r(-42,-112,x)*r(1038,809,z)*75
    return np.ascontiguousarray(p*.001,dtype=np.float32).ravel()


controls = {"Spread_L":{"wide_l":1},"Spread_R":{"wide_r":1},"Pass_L":{"fold":1}}
for side,arg in zip("LR",("left","right")):
    for a in (20,40,60,80,100,-25,-50):
        controls[("Lift" if a>0 else "Back")+str(abs(a))+"_"+side] = {arg:a}
for name in b["pieces"]:
    o = obj[name]
    o.shape_key_clear()
    xyz = arr(o.data.vertices,"co",3).astype(float)*1000
    label = name[3:]
    if "Trouser" not in label:
        o.vertex_groups.clear()
        o.vertex_groups.new(name="pelvis").add(list(range(len(xyz))),1.,"REPLACE")
    rest = shape(label,xyz)
    if label in ("Facing_L","Lining_L"):
        rest += np.asarray(delta[name]*.001,np.float32).ravel()
    o.data.vertices.foreach_set("co",rest)
    o.shape_key_add(name="Basis",from_mix=False)
    for key,params in controls.items():
        coords = shape(label,xyz,**params)
        if label in ("Facing_L","Lining_L"):
            coords += np.asarray(delta[name]*.001,np.float32).ravel()
        if np.max(abs(coords-rest))>1.e-6:
            o.shape_key_add(name=key,from_mix=False).data.foreach_set("co",coords)
    if label in ("FrontFlap","Lining_L"):
        d = delta[name]
        if label=="Lining_L":
            d = d*np.array([1.,-2.,0.])
        key = "HemDrop" if label=="FrontFlap" else "HemFold"
        o.shape_key_add(name=key,from_mix=False).data.foreach_set("co",rest+np.asarray(d*.001,np.float32).ravel())
    o.data.update()
# Hem02 seam IDs remain identical in Hem03. Neither the rest bias nor any dynamic
# key may pull the 50 marked points away from the belt.
seamfile = source/"Assembly/HemStudy02/map.json"
assert batch["digest"](seamfile)=="bd6f7b34a45ed38f8d9a2dac4e4b305e8085295b7e93b9897827f1e0a074b920"
pairs = json.loads(seamfile.read_bytes())["parts"]["QY_Tail_L"]["belt_exact"]
assert len(pairs)==50
tail,belt = obj["QY_Tail_L"],obj["QY_Belt"]
locks = {}
for key in tail.data.shape_keys.key_blocks:
    locks[key.name] = max((key.data[i].co-belt.data.vertices[j].co).length*1000 for i,j in pairs)
    for i,j in pairs:
        key.data[i].co = belt.data.vertices[j].co
for i,j in pairs:
    v = belt.data.vertices[j]
    assert np.linalg.norm(parts["Tail_L"][2][i]-np.array(v.co)*1000)<.01
    tail.data.vertices[i].co = v.co
    for g in tail.vertex_groups:
        g.remove([i])
    for g in v.groups:
        k = belt.vertex_groups[g.group].name
        group = tail.vertex_groups.get(k) or tail.vertex_groups.new(name=k)
        group.add([i],g.weight,"REPLACE")
tail.data.update()
print("BELT LOCK",locks,flush=True)
# Local neckline relief. Base edge fixed, keep the original high neck silhouette.
o = obj["QY_Collar"]
for label,y0 in (("CollarFront",-1),("CollarRear",1)):
    k = o.shape_key_add(name=label,from_mix=False)
    for v in k.data:
        x,y,z = v.co
        k0 = fit["ramp"](z,1.396,1.456)*fit["ramp"](y*y0,.009,.038)
        v.co.y += y0*.009*k0
        v.co.z -= .006*k0
        v.co.x += .1*x*k0

if __name__=="__main__":
    fitmesh = runpy.run_path(str(here/"fit_mesh.py"))
    rig,mesh,info = fitmesh["assemble"](folder,wear=True)
    info.update(destination=dest,source=batch["digest"](env["source"]),driver=list(controls),belt_before_mm=locks)
    assert set(controls).issubset(info["morphs"]) and not any(k.startswith("Test_") for k in info["morphs"])
    assert len(info["morphs"])==39,info["morphs"]
    turn = Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Scale(100,4)
    rig.data.transform(turn)
    mesh.data.transform(turn,shape_keys=True)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.unit_settings.scale_length = .01
    bpy.context.view_layer.update()
    save = batch["save"]
    save.__globals__["OUT"] = folder
    save(rig,"SK_QY_FitB",mesh)
    info["fbx"] = batch["digest"](folder/"SK_QY_FitB.fbx")
    (folder/"reference.json").write_text(json.dumps(info,indent=2))
    print("WEAR FBX",info)
