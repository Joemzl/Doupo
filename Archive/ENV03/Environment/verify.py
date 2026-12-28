"""Independent checks on the exported GLBs, before Unreal. Run from this directory with python -B."""
import struct,sys
from a01 import INPUT, OUT, ROOT, np, json, normals
sys.path.insert(0,str(INPUT))
from space import distance,box,measure
q=json.loads((INPUT/'A01.request.json').read_text(encoding='utf8'))
measure(q,40)
layout=json.loads(q['input']['layout'])
def mesh(key):
    b=(OUT/('SM_'+key+'.glb')).read_bytes()
    size=struct.unpack_from('<I',b,12)[0]
    data=json.loads(b[20:20+size])
    p=np.frombuffer(b,dtype='<f4',offset=28+size,count=data['accessors'][0]['count']*3)
    p=p.reshape(-1,3,3)[:,:,[0,2,1]].astype(float)*100
    assert np.isfinite(p).all() and np.all(np.linalg.norm(normals(p),axis=1)>1e-6)
    return p
for path in sorted(OUT.glob('SM_*.glb')):
    name=path.stem[3:]
    p=mesh(name)
    if name=='TrainingTarget':
        assert abs(np.linalg.norm(p[:,:,:2],axis=2).max()-26)<.01
        assert abs(p[:,:,2].min())<.001 and abs(p[:,:,2].max()-160)<.001
    elif name=='Court':
        top=np.abs(p[:,:,2]).max(axis=1)<.001
        assert top.sum()==30580 and p[:,:,2].max()<.001
        area=np.abs(normals(p[top])[:,2]).sum()/2
        assert .999<area/(np.pi*600**2)<1.001
        print('single surface top area cm2',round(area,2))
    elif name=='Crags':
        for rock in layout['rock_proposals']:
            x,y=rock['center_xy']
            group=p[np.abs(p[:,:,0].mean(1)-x)<112]
            hull=np.asarray(rock['outline_xy'])
            outer=0
            for a,b in zip(hull,np.roll(hull,-1,axis=0)):
                v=b-a
                outer=max(outer,float(((group[:,:,:2]-a)@np.array([v[1],-v[0]])/np.linalg.norm(v)).max()))
            margin=546-40-np.linalg.norm(group[:,:,:2],axis=2).max()
            peak=group[:,:,2].max()
            print(rock['id'],'peak',round(peak,3),'excess cm',round(outer,6),'R546 margin',round(margin,3))
            assert outer<.001 and abs(peak-rock['height'])<.001 and margin>13.5
            assert distance(hull.tolist(),box(-150,-250,150,450))>40
    elif name!='Stars':
        lo=p.min(1);hi=p.max(1)
        overlap=(lo[:,2]<=270)&(hi[:,2]>.001)
        near=np.linalg.norm(np.maximum(np.maximum(lo[:,:2],-hi[:,:2]),0),axis=1)
        assert not np.any(overlap & (near<600)),(name,near[overlap].min())
        if name in ('Verge','Ancient','Crown','Village'):
            inner=near<1182
            print(name,'R1182 triangles over 13 cm',int((inner&(hi[:,2]>13)).sum()))
            assert not np.any(inner&(hi[:,2]>13))
print('ENV03 geometry PASS')
