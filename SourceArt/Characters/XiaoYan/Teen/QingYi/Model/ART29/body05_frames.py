"""Body04 UV release library. Retain original UVMap and exact vertex/key IDs."""
from pathlib import Path
import bpy,sys,hashlib,json,numpy as np
root=Path(__file__).resolve().parent
if not (root/'Assembly').is_dir():root=Path('SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29').resolve()
folder=Path(sys.argv[-1]).resolve()
file=root/'Assembly/Body04/Body04.blend'
assert hashlib.sha256(file.read_bytes()).hexdigest()=='17e1a36fb5314c9fff77035bc5afd2b71ecdde19e16d0af4663a37db2016efbf'
with bpy.data.libraries.load(str(file)) as (src,dst):dst.collections=['ART29_Body04']
group=dst.collections[0]
import runpy
ta=root.parents[6].parent/'TA-10/Tools/TechArt/TA10'
patch_file=ta/'jaw03.py'
json_file=ta/'jaw03.json'
assert hashlib.sha256(patch_file.read_bytes()).hexdigest()=='882b664c37a945efc5a484f3226d7a8ec8c4ee7f651290f52c9cbe2f667ab7fd'
assert hashlib.sha256(json_file.read_bytes()).hexdigest()=='a41db90f5b00dfd6cb94357e12593b1341bafdd9ac95e39b435e59c00314b7a2'.lower()
jaw=runpy.run_path(str(patch_file))
m=group.objects['QY_Head_H35'].data
ids,drift=jaw['patch'](m)
print('Jaw03',len(ids),drift)
(folder/'Jaw.json').write_text(json.dumps(dict(loops=len(ids),other_max=drift,source='TA-10 bd6a0ea'),indent=2)+'\n')

group.name='ART29_UV05'
scene=bpy.data.scenes.new('UV05')
scene.view_settings.view_transform='Standard'
scene.collection.children.link(group)
layout=np.load(folder/'Layout.npz')
parts=json.loads((root/'Assembly/Body04/Parts.json').read_bytes())['parts']
stats={};streams={}
from collections import defaultdict
for o in group.objects:
    m=o.data
    name=o.name
    data=layout[name]
    assert len(data)==len(m.loops)
    assert hashlib.sha256(np.array([v.co[:] for v in m.vertices],'f').tobytes()).hexdigest()==parts[name]['point_sha256']
    old=m.uv_layers.active
    uv=m.uv_layers.new(name='Atlas05',do_init=False)
    uv.data.foreach_set('uv',(data/2048).astype('f').ravel())
    m.uv_layers.active=uv
    if old:old.active_render=True
    m.update()
    assert np.array_equal(np.array([l.uv[:] for l in uv.data])*2048,data)
    m.calc_loop_triangles()
    assert np.array_equal(np.array([t.loops[:] for t in m.loop_triangles]),layout[name+'_loops'])
    m.calc_tangents(uvmap='Atlas05')
    def extract(group,key,k):
        a=np.empty((len(group),k),'f')
        group.foreach_get(key,a.ravel())
        return a
    t=extract(m.loops,'tangent',3)
    signs=extract(m.loops,'bitangent_sign',1)
    normals=extract(m.corner_normals,'vector',3)
    bad=np.flatnonzero(abs(np.linalg.norm(t,axis=1)-1)>.001)
    fixed=set()
    init=normals.copy()
    adjust=init.copy()
    rng=np.random.default_rng(447)
    for attempt in range(180):
        if not len(bad):break
        m.free_tangents()
        for i in bad:
            fixed.add(int(i))
            aim=np.array(m.polygons[int(i)//3].normal[:])
            jitter=rng.normal(size=3)
            radius=min(.32,.015+.004*attempt)
            new=init[i]+(jitter/np.linalg.norm(jitter))*radius
            if attempt==0:new=init[i]*.82+aim*.18
            adjust[i]=new/np.linalg.norm(new)
        m.normals_split_custom_set(adjust.tolist())
        m.update()
        m.calc_tangents(uvmap='Atlas05')
        t=extract(m.loops,'tangent',3)
        signs=extract(m.loops,'bitangent_sign',1)
        normals=extract(m.corner_normals,'vector',3)
        bad=np.flatnonzero(abs(np.linalg.norm(t,axis=1)-1)>.001)
    fixed=sorted(fixed)
    if fixed:print(name,attempt,fixed,'remaining',bad,flush=True)
    assert not len(bad),(name,bad)
    angle=np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i',normals,init),-1,1)))
    stats[name]=dict(max_adjust_deg=float(angle.max()),repaired_loops=fixed,bad=len(bad),sharp=sum(e.use_edge_sharp for e in m.edges),split=m.has_custom_normals)
    streams[name+'_normal']=normals
    streams[name+'_tangent']=np.hstack((t,signs))
    streams[name+'_sharp']=np.array([list(e.vertices) for e in m.edges if e.use_edge_sharp],'i').reshape(-1,2)
    edges=defaultdict(list)
    for p in m.polygons:
        for j in range(len(p.vertices)):
            i=p.loop_start+j;k=p.loop_start+(j+1)%len(p.vertices)
            a,b=m.loops[i].vertex_index,m.loops[k].vertex_index
            if a>b:i,k=k,i
            edges[min(a,b),max(a,b)].append((i,k))
    pairs=[]
    for items in edges.values():
        if len(items)==2 and not np.array_equal(data[list(items[0])],data[list(items[1])]):pairs.append([*items[0],*items[1]])
    streams[name+'_seam']=np.array(pairs,'i').reshape(-1,4)
    stats[name]['seams']=len(pairs)
    m.free_tangents()
print('issue count',sum(v['bad'] for v in stats.values()))
np.savez_compressed(folder/'Frames.npz',**streams)
(folder/'frames.json').write_text(json.dumps(stats,indent=1)+'\n')
bpy.data.libraries.write(str(folder/'UV05.blend'),{scene},fake_user=True,compress=True)
