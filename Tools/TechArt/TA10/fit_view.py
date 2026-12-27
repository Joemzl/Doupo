"""FitA skinning diagnostic. Fixed cameras, CPU, no automatic playback scripts."""
import bpy, math, runpy, os
os.environ["TA10_TAKE"] = "C2"
from mathutils import Vector
from pathlib import Path

here = Path(__file__).resolve().parent
test = runpy.run_path(str(here/"fit_test.py"))
fit = test["fit"]
d = fit["DIR"]
folder = d/"Frames"
folder.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(fit["OUT"]),load_ui=False,use_scripts=False)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = "CPU"
sc.cycles.samples = 3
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


def ramp(x):
    return fit["ramp"](x,0,1)


rig = bpy.data.objects["Armature"]
shots = [(0,39),(39,66),(66,94),(94,111),(111,128),(128,147)]
batch = runpy.run_path(str(here/"batch.py"))
for source,digest,labels in batch["sources"]:
    if source.name!="Ground_JumpB.blend":
        continue
    assert batch["digest"](source)==digest
    with bpy.data.libraries.load(str(source),link=False) as (_,lib):
        lib.actions = ["A_QY_Punch1","A_QY_Run","A_QY_Jump"]
for i in range(147):
    if i<39:
        t = i/38
        k = ramp(t*3)*ramp((1-t)*3)
        b = max(0,1-abs(i-14)/3)
        test["pose"](yaw=45*k,down=20*math.sin(t*math.pi*2),shrug=12*k,blink=b,look=15*k)
        draw((0,-.03,1.486),(1,-1,.06),.53,i)
    elif i<66:
        f = ramp((i-39)/11)*ramp((66-i)/10)
        test["pose"](fist=f)
        draw((.44,-.025,.85),(-1,-.62,-.34),.256,i)
    elif i<94:
        test["pose"](knee=78*math.sin((i-66)/27*math.pi),fist=1)
        draw((0,-.13,.805),(1,-.45,.05),1.22,i)
    else:
        name,first = ("Punch1",94) if i<111 else ("Run",111) if i<128 else ("Jump",128)
        a = bpy.data.actions["A_QY_"+name]
        ad = rig.animation_data_create()
        ad.action = a
        ad.action_slot = a.slots[0]
        sec = min((i-first)/30,a["duration_s"])
        frame = 1+sec*60
        sc.frame_set(int(frame),subframe=frame%1)
        fit["set_face"](0,0,0,1 if name=="Punch1" else .35,.5)
        draw((0,-.05,.91),(.7,-1,.1) if i<111 else (.36,1,.22),2.15,i)
print("TA10 MOVIE DONE")
