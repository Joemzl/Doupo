"""Post-hem_release right rear hem. No new weights, drivers, or front changes."""
import numpy as np,bpy
def ramp(a,b,z):
    x=np.clip((z-a)/(b-a),0,1)
    return x*x*(3-2*x)
def change4(name,q):
    x,y,z=q.T
    off=np.zeros_like(q)
    if name=='BackFlap':
        # Drop the inner hem transition towards the intact outer lower arc.
        bottom=ramp(942,861,z)*ramp(-42,-94,x)
        corner=ramp(-34,23,y)*ramp(108,55,y)
        off[:,2]=-bottom*(corner*16+4)
        shoulder=ramp(-15,10,y)*ramp(80,32,y)*ramp(-108,-145,x)
        off[:,2]-=shoulder*ramp(950,885,z)*np.clip((z-856)*.42,-2,8)
        off[:,1]=-ramp(-143,-160,x)*ramp(940,866,z)*ramp(48,-10,y)*7
    return off
def apply(obs):
    o=obs['QY_BackFlap']
    assert not o.get('ART29_Seam04') and obs['QY_Trouser_R'].data.shape_keys.key_blocks.get('Spread_R')
    m=o.data
    assert len(m.vertices)==5128 and len(m.polygons)==9792
    f=np.array([p.vertices[:] for p in m.polygons])
    q=np.array([v.co[:] for v in m.vertices])*1000
    delta=change4('BackFlap',q)
    ids=np.flatnonzero(np.linalg.norm(delta,axis=1)>0)
    affected=np.flatnonzero(np.any(np.isin(f,ids),1))
    dots={}
    for k in m.shape_keys.key_blocks:
        v=np.array([v.co[:] for v in k.data])*1000
        a=v[f];b=(v+delta)[f]
        def unit(a):
            n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
            return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-12)
        c=(unit(a)*unit(b)).sum(1)
        dots[k.name]=float(c.min())
        assert c.min()>.75
        k.data.foreach_set('co',((v+delta)*.001).astype('f').ravel())
    m.vertices.foreach_set('co',((q+delta)*.001).astype('f').ravel())
    o['ART29_Seam04']=True
    m.update()
    bpy.context.view_layer.update()
    return dict(vertices=ids,faces=affected,delta_mm=delta[ids]),dots
