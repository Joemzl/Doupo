"""Side-by-side split-screen hand comparison, open, half and full. CPU Blender."""
import os,runpy,math
from pathlib import Path
import bpy
from mathutils import Vector
here = Path(__file__).resolve().parent
arc = runpy.run_path(str(here/"fit_hand_arc.py"))
d = arc["d"]
for label,file in (("linear",arc["hand"]["h2"]),("arc",arc["out"])):
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    for obj in sc.objects:
        if obj.type=="MESH" and not obj.name.startswith(("Digit_","QY_Palm","QY_Forearm","QY_Cuff")):
            obj.hide_render = True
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
    sc.render.resolution_x,sc.render.resolution_y = 420,420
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
        sc.render.filepath = str(d/(str(n).zfill(4)+".png"))
        bpy.ops.render.render(write_still=True)


    def ramp(x):
        return fit["ramp"](x,0,1)



    for i,(t,view) in enumerate(((0,(-1,-.85,-.3)),(.25,(-1,-.85,-.3)),(.5,(-1,-.85,-.3)),
                                  (.75,(-1,-.85,-.3)),(1,(-1,-.85,-.3)),(.5,(-1,.2,-.55)),(.5,(-.07,-1,-.04)))):
        arc["fit"]["set_face"](0,0,0,t,t)
        draw((.438,-.02,.838),view,.217,label+str(i))
print("TA10 HAND REVIEW DONE")
