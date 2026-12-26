"""Read-only QY_01 assembly comparison, writes only to this worktree's Saved folder."""
import bpy as b,runpy,sys
from pathlib import Path
from mathutils import Vector as V
from math import *
D=Path(__file__).resolve().parent
export,actions=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:])
sys.dont_write_bytecode=True
api=runpy.run_path(str(export))
tmp=Path.cwd()/'Saved'/'Art26Check'
tmp.mkdir(exist_ok=True,parents=True)
assemble=api['assemble']
assemble.__globals__['OUT']=tmp
for version,model in [('02',D.parent/'XiaoYan_Teen_QingYi_v02.blend'),('03',D/'XiaoYan_Teen_QingYi_v03.blend')]:
 b.ops.wm.read_factory_settings(use_empty=True)
 rig=api['API']['build_rig']()
 obj,info=assemble(model,rig)
 mat=obj.data.materials[0];mat.use_nodes=True
 nodes=mat.node_tree.nodes
 attr=nodes.new('ShaderNodeVertexColor');attr.layer_name='Color'
 bs=nodes.get('Principled BSDF')
 mat.node_tree.links.new(attr.outputs[0],bs.inputs['Base Color'])
 bs.inputs['Roughness'].default_value=.76
 bs.inputs['Specular IOR Level'].default_value=.16
 s=b.context.scene
 s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=True
 s.cycles.max_bounces=2;s.view_settings.view_transform='Standard'
 s.world=b.data.worlds.new('Dusk');s.world.color=(.115,.16,.23)
 def aim(o,t):o.rotation_euler=(V(t)-o.location).to_track_quat('-Z','Y').to_euler()
 for p,e,col in [((2,3,4),195,(.78,.91,1)),((-2,-2,3),245,(.65,.81,1)),((1,-3,2),95,(1,.81,.65))]:
  b.ops.object.light_add(type='AREA',location=p)
  l=b.context.object;l.data.energy=e;l.data.color=col;l.data.size=2.5;aim(l,(0,0,1.2))
 b.ops.object.camera_add()
 cam=s.camera=b.context.object
 cam.data.type='ORTHO'
 s.render.resolution_percentage=100
 with b.data.libraries.load(str(actions),link=False) as (src,dst):dst.actions=['A_QY_Idle','A_QY_Punch1']
 rig.animation_data_create()
 for bone in rig.pose.bones:bone.rotation_mode='QUATERNION'
 for n,act,frame,lr,a,z,span,w,h in [('Rear',0,55,(.16,.23),164,1.303,1.05,600,720),('Strike',1,14.2,(1,.88),118,.89,2.04,600,720),('Shoes',0,55,(.16,.23),42,.155,.69,520,440),('Fist',1,14.2,(1,.88),45,1.38,.28,520,440),('Eyes',0,55,(.16,.23),-24,1.532,.49,520,520)]:
  rig.animation_data.action=dst.actions[act]
  rig.animation_data.action_slot=dst.actions[act].slots[0]
  s.frame_set(int(frame),subframe=frame%1)
  print('Blink after assembly',obj.data.shape_keys.key_blocks['Blink'].value)
  obj.data.shape_keys.key_blocks['Blink'].value=0
  for tag,v in zip(['Fist_L','Fist_R'],lr):obj.data.shape_keys.key_blocks[tag].value=v
  p=V((0,-.36 if act else 0,z))
  b.context.view_layer.update()
  if n=='Fist':p=rig.pose.bones['hand_l'].head.lerp(rig.pose.bones['hand_l'].tail,.58)
  if n=='Shoes':p.y=-.06
  cam.location=p+V((sin(radians(a)),-cos(radians(a)),.11))*4
  aim(cam,p);cam.data.ortho_scale=span
  s.render.resolution_x=w;s.render.resolution_y=h
  s.render.filepath=str(tmp/(n+version+'.png'))
  b.ops.render.render(write_still=True)
