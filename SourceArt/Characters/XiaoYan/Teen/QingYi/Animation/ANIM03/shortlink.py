"""Validate the isolated source and the two live 85 ms combo handovers."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shorttest import *
with bpy.data.libraries.load(str(source)) as (src,dst):
    assert list(src.objects)==['Armature']
    dst.objects=['Armature']
ref=dst.objects[0]
assert len(ref.data.bones)==22
for bone in rig.data.bones:
    other=ref.data.bones[bone.name]
    assert (other.parent and other.parent.name)==(bone.parent and bone.parent.name)
    assert other.matrix_local==bone.matrix_local and other.tail_local==bone.tail_local
manifest=dict(source=source.name,sha256=sha(source),ground_sha256=sha(ground),rig=s['ANIM03_rig'],mask='spine_01+',nodes_cm=nodes,blend_s=.085,clips={})
maxCM=maxDeg=0
for i in range(1,4):
    for d in nodes:
        k=name(i,d)
        a=A[k]
        base='Punch'+str(i)
        for p,orig in zip(baked[k],baked[base]):
            for n in set(P.keys())-upper:
                maxCM=max(maxCM,100*(p[n][1]-orig[n][1]).length)
                deg=math.degrees(p[n][0].rotation_difference(orig[n][0]).angle)
                maxDeg=max(maxDeg,min(deg,360-deg))
        manifest['clips'][a.name]=dict(base='A_QY_'+base,d_cm=d,duration_s=a['duration_s'],hit_s=a['contact_s'],recover_s=a['recover_s'],samples=len(baked[k]),wind_s=a['wind_s'],out_s=a['out_s'])
assert len(manifest['clips'])==15
print('raw unused lower tracks',maxCM,maxDeg)
manifest['unusedLowerMaxCmDeg']=[maxCM,maxDeg]
def join(i,t,d0,d1):
    cut=.48 if i==1 else .47
    w=ease(t/.085)
    p=blend(mix(i,d0,cut),mix(i+1,d1,t),w)
    weights=[x+(y-x)*w for x,y in zip(hands('Punch'+str(i),cut),hands('Punch'+str(i+1),t))]
    return pose(p,weights)
tris=[list(f.vertices) for f in mesh.data.loop_triangles]
def tree(vs,d):
    coords=np.empty((len(vs),3),dtype=np.float32)
    vs.foreach_get('co',coords.ravel())
    coords[:,1]+=d*.01
    return BVHTree.FromPolygons(coords.tolist(),tris,all_triangles=True)
# From the camera, how many rays toward samples on the attacking fist reach that hand first?
def visible(i,d):
    vs=show(i,d,A['Punch'+str(i)]['contact_s'])
    body=tree(vs,d)
    result=[]
    idx=set(fingers(i))
    for yaw,pitch,arm,offset,up in [(0,14,4.8,.45,1.7),(60,11,3.2,1,1.19)]:
        r=math.radians(pitch)
        loc=Matrix.Rotation(math.radians(yaw),3,'Z')@Vec((-offset,arm*math.cos(r),up+arm*math.sin(r)))
        loc.y+=d*.01
        visible=0
        for j in idx:
            v=vs[j].co.copy()
            v.y+=d*.01
            ray=(v-loc).normalized()
            a=body.ray_cast(loc,ray)
            b=post.ray_cast(loc,ray)
            if a[0]!=None and tris[a[2]][0] in idx and (b[0]==None or a[3]<b[3]):visible+=1
        result.append(round(visible/len(idx),3))
    return result
manifest['visibility']=[[i,d,*visible(i,d)] for d in nodes for i in range(1,4)]
print(manifest['visibility'],flush=True)
joins=[]
for ds in ((66,66,66),(108,82,66),(108,108,108),(95,69,66)):
    for i in (1,2):
        a,b=ds[i-1:i+1]
        bad=[]
        for j in range(12):
            t=min(.085,j/120)
            vs=join(i,t,a,b)
            if tree(vs,a).overlap(post):bad.append(t)
        joins.append([i,a,b,bad])
manifest['handoverHits']=joins
print(joins,flush=True)
(here/'shorttakes.json').write_text(json.dumps(manifest,indent=2)+'\n')
