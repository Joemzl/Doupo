"""Non-destructive Hem04 / face trial, same QY_01 and 39 morph interface."""
from pathlib import Path
import runpy,os,json,math,bpy
from mathutils import Matrix
import numpy as np
here=Path(__file__).resolve().parent
zone03=os.getenv("TA10_ZONE03")=="1"
body04=os.getenv("TA10_BODY04")=="1"
if body04:
    study,_=runpy.run_path(str(here/"body04.py"))["verify"](chin=os.getenv("TA10_CHIN")=="1",save=False)
else:
    study=runpy.run_path(str(here/"wear_p1.py"),run_name="trial")

state=study["state"]
batch,env,folder,rig,dest,controls,locks=[state[k] for k in ("batch","env","folder","rig","dest","controls","locks")]
r=state["r"]
name=os.environ["TA10_SKIN"]
assert name in ("SkinB","SkinD","FaceP1")
assert (os.getenv("TA10_PANTS")=="1") == (name=="FaceP1")
if name in ("SkinD","FaceP1"):
    if not body04:study["hem_release"]()
    dest=dest.replace("FitB_v01","FitB_v02")
    asset="SK_QY_FitB02"
    if name=="FaceP1":
        asset="SK_QY_FitB03"+study["revision"]()
        dest=dest.replace("FitB_v02","FitB_v03")
else:
    study["hem04"]()
    asset="SK_QY_"+name

bake=os.getenv("TA10_BAKE")=="1"
if body04:
    assert (not bake or zone03) and asset=="SK_QY_FitB03f"
    asset="SK_QY_ChinStudy" if os.getenv("TA10_CHIN")=="1" else "SK_QY_Body04Study"
if zone03:
    assert bake and asset in ("SK_QY_Body04Study","SK_QY_ChinStudy")
    asset="SK_QY_Zone03Study"
    if os.getenv("TA10_CHIN")=="1":asset="SK_QY_Zone03Jaw"
elif bake:
    assert asset=="SK_QY_FitB03f"
    asset="SK_QY_Zone02Study"
atlas=None
if os.getenv("TA10_ATLAS")=="1":
    assert asset=="SK_QY_Body04Study"
    asset="SK_QY_Atlas05UV" if os.getenv("TA10_UV05")=="1" else "SK_QY_Atlas04UV"
    if os.getenv("TA10_SURFACE")=="1":asset="SK_QY_Surface05"
    if os.getenv("TA10_BAKE05")=="1":
        assert asset=="SK_QY_Surface05"
        asset="SK_QY_Bake05"
    atlas=runpy.run_path(str(here/"uv04_skin.py"))["prepare"](study)
assert not (folder/"Content"/dest/(asset+".uasset")).exists()
# Only change the study's color encoding and custom normals, never a texture on disk.
def prep(o):
    m=o.data
    if o.name.startswith(("Lid","OrbitalWall")) or o.name=="QY_Head_H35" or (name=="SkinD" and any(mat and mat.name.lower().startswith("qy_skin") for mat in m.materials) and max(v.co.z for v in m.vertices)>1.30):
        n=[]
        for v in m.vertices:
            x,y,z=np.array(v.co)*1000
            normal=np.array(v.normal)
            face=np.array([x*.009,-.98,(z-1555)*.006])
            if o.name=="QY_Head_H35":
                a=r(45,10,abs(x))*r(1492,1521,z)*r(1565,1545,z)*r(-77,-97,y)
            else:
                a=.91 if o.name.startswith(("Lid","OrbitalWall")) else 0
            out=normal*(1-a)+face/np.linalg.norm(face)*a
            if name=="SkinD" and 1334<z<1462 and abs(x)<80:
                t=r(1334,1386,z)*r(1462,1432,z)*r(80,46,abs(x))
                direction=np.array([x,min(y-6,-28) if y<0 else y-6,12*r(1445,1365,z)])
                out=out*(1-t)+direction/(np.linalg.norm(direction) or 1)*t
            n.append(tuple(out/(np.linalg.norm(out) or 1)))
        m.normals_split_custom_set_from_vertices(n)
    if o.name in ("QY_Tunic","QY_Sleeve_L","QY_Sleeve_R"):
        # Reconstruct the shoulder strip only. Neighboring blue values from UE BaseColor.
        m.materials.append(bpy.data.materials.new("TA_Shoulder_"+o.name))
        for p in m.polygons:
            x,y,z=np.array(p.center)*1000
            if 112<abs(x)<215 and 1160<z<1410 and m.materials[p.material_index].name.startswith("tripo_"):
                p.material_index=len(m.materials)-1

def color(o,p,i,mat,attr):
    n=mat.name
    if n.lower().startswith("qy_skin"):
        attr.data[i].color_srgb=(1.,.651,.42,1.)
    elif n.startswith("TA_Shoulder"):
        x,y,z=np.array(o.data.vertices[o.data.loops[i].vertex_index].co)*1000
        a=.88+.45*r(1310,1390,z)
        rgb=np.array([.026,.106,.136])*a
        if name=="SkinD":
            hue=r(112,165,abs(x))*r(1220,1360,z)
            rgb=(np.array([6.,27.,33.])+np.array([2.,6.,9.])*hue)/255
        attr.data[i].color_srgb=(*rgb,1.)
    elif o.name.startswith(("Iris_","Sclera_","Limbus_","Pupil_","Glint_","Spark_")):
        a=attr.data[i].color[:]
        attr.data[i].color_srgb=(a[0],a[1],a[2],1.)

if name=="FaceP1":
    import shutil
    src=state["source"]/"face_wear.py"
    lib=study["work"]/"face_wear.py"
    shutil.copyfile(src,lib)
    assert batch["digest"](lib)=="d8abd6157c0a8b6edf298a0cb31b1b7e8e4292aa8e104df4f8ff7a6eb64a60ac"
    # Imported action libraries can leave duplicate packed images. Use the two
    # bound to the actual study meshes, as in the original portrait study.
    selected=set()
    for label in ("QY_Head_H35","QY_Tunic"):
        mat=study["obj"][label].data.materials[0]
        images={n.image for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image and n.image.name.startswith("Color_")}
        assert len(images)==1,(label,[i.name for i in images])
        selected.update(images)
    assert len(selected)==2
    for image in bpy.data.images:
        if image.name.startswith("Color_") and image not in selected:
            image.name="Unused_"+image.name
    print("FaceP1 images",[i.name for i in selected],flush=True)
    patch=runpy.run_path(str(lib))
    prep=(lambda o:None) if body04 else patch["prep"]
    if body04:patch["color"]=study["zone_color"]
    def color(o,p,i,mat,attr):
        if o.name.startswith(("Digit_","QY_Palm_","QY_Forearm_")) and mat.name.lower().startswith("qy_skin"):
            attr.data[i].color_srgb=(1.,.651,.418,1.)
        else:
            patch["color"](o,p,i,mat,attr)

if __name__=="__main__":
    fitmesh = runpy.run_path(str(here/"fit_mesh.py"))
    if os.getenv("TA10_BAKE05")=="1":
        local=here.parents[2]/"Saved/TA10/BWear/Bake05"
        assert batch["digest"](local/"FitColor.npz")==json.loads((local/"read.json").read_bytes())["sha"]["FitColor.npz"]
        rgba=dict(np.load(local/"FitColor.npz"))
        def color(o,p,i,mat,attr):
            attr.data[i].color_srgb=tuple(rgba[o.name][i]/255.)
    hooks=(prep,color)
    if bake:
        hooks=runpy.run_path(str(here/"wear_bake.py"))["prepare"](study,folder,color)
    rig,mesh,info = fitmesh["assemble"](folder,wear=True,study=hooks,body04=body04,atlas=atlas)
    if body04:assert info["triangles"]==300426
    if atlas is not None:
        m=mesh.data
        m.calc_loop_triangles()
        assert len(m.uv_layers)==1
        assert np.bincount([p.material_index for p in m.loop_triangles]).tolist()==[94321,151607,54498]
    if bake:hooks[3](mesh)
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
    save(rig,asset,mesh,tangents=bake or atlas is not None)
    info["fbx"] = batch["digest"](folder/(asset+".fbx"))
    (folder/(asset+".json")).write_text(json.dumps(info,indent=2))
    print("WEAR FBX",info)
