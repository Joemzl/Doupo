"""Run against the source animation with Blender, using the same skinning code."""
import json
from pathlib import Path
import runpy
import sys

import bpy as b
from mathutils.bvhtree import BVHTree

api=runpy.run_path(str(Path(__file__).with_name("export.py")))
s=b.context.scene
rig=s.objects['Armature']
out=api['OUT']
mesh, info=api['assemble'](Path(sys.argv[sys.argv.index('--')+1]).resolve(),rig)
ref=json.loads((out/'reference.json').read_text())
parts=json.loads((out/'parts.json').read_text())
samples={}
def section(*names):
    ids={i for k,(_,a,z) in parts.items() if k.startswith(names) for i in range(a,z)}
    idx=sorted(ids)
    remap={v:i for i,v in enumerate(idx)}
    tris=[[remap[v] for v in t.vertices] for t in mesh.data.loop_triangles if t.vertices[0] in ids]
    assert tris,names
    def build(vs):
        return BVHTree.FromPolygons([vs[i].co.copy() for i in idx],tris,all_triangles=True)
    return build


comparisons={
    "collar_neck":(section('Collar'),section('Neck')),
    "collar_face":(section('Collar'),section('Face')),
    "lip_face":(section('CollarLip'),section('Face')),
    "lapel_neck":(section('Lapel'),section('Neck')),
    "lip_neck":(section('CollarLip'),section('Neck')),
    "tail_pants":(section('SashTail','SashChevron'),section('Trouser','Calf')),
    "ring_neck":(section('Ring'),section('Neck','Face')),
    "hem_pants":(section('Hem'),section('Trouser')),
    "cuffs_tunic":(section('Turnback'),section('Tunic')),
}
sole=[i for k,(_,a,z) in parts.items() if k.startswith('Sole') for i in range(a,z)]
for clip,spec in ref['clips'].items():
    ad=rig.animation_data
    action=b.data.actions[clip]
    ad.action=action
    ad.action_slot=action.slots[0]
    frames=spec["steps"]+1
    stats={k:[] for k in comparisons}
    floor=[]
    for i in range(frames):
        f=1+i*action["duration_s"]*60/(frames-1)
        s.frame_set(int(f),subframe=f%1)
        vs=mesh.evaluated_get(b.context.evaluated_depsgraph_get()).data.vertices
        for k,(a,c) in comparisons.items():
            if a(vs).overlap(c(vs)):
                stats[k].append(i)
        floor.append(min(vs[j].co.z for j in sole))
    print("QY",clip,frames,{k:len(v) for k,v in stats.items()},round(100*min(floor),3),flush=True)
    samples[clip]={"frames":frames,"intersecting_samples":stats,"lowest_cm":round(min(floor)*100,4)}
(out/"cloth.json").write_text(json.dumps(samples,separators=(',',':')),encoding='utf8')
