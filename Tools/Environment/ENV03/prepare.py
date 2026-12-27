"""A01 derivative. All input mesh positions are read from the approved portable."""
from a01 import OUT, INPUT, np, json, raw, normals, glb, uv_plane
from paint import paint

manifest={}
layout=json.loads((INPUT/'A01.request.json').read_text(encoding='utf-8'))
rocks=json.loads(layout['input']['layout'])['rock_proposals']
parts={}
stats={}

def add(group,p,c,uv=None):
    if uv is None:uv=uv_plane(p,.56)
    parts.setdefault(group,[]).append((p,np.broadcast_to(c,p.shape),uv))

def trim(p,rock):
    # Move only overshooting points. Offset toward the centre by 0.05 cm for export rounding.
    hull=np.asarray(rock['outline_xy'])*.01
    ctr=np.array(rock['center_xy'])*.01
    q=p[:,:,:2]
    scale=np.ones(q.shape[:2])
    for a,b in zip(hull,np.roll(hull,-1,axis=0)):
        v=b-a
        normal=np.array([v[1],-v[0]])/np.linalg.norm(v)
        bound=(a-ctr)@normal
        span=(q-ctr)@normal
        scale=np.minimum(scale,np.where(span>bound+1e-6,(bound-.0005)/np.maximum(span,.001),1))
    q[:]=ctr+(q-ctr)*scale[:,:,None]
    test(p,rock)
    return int((scale<1).sum())

def test(p,rock):
    hull=np.asarray(rock['outline_xy'])*.01
    for a,b in zip(hull,np.roll(hull,-1,axis=0)):
        v=b-a
        assert (((p[:,:,:2]-a)@np.array([v[1],-v[0]])/np.linalg.norm(v))<1e-5).all()
    assert abs(p[:,:,2].max()*100-rock['height'])<.001

def wrap(u):
    return np.where((np.ptp(u,axis=1)[:,None]>.5)&(u<.5),u+1,u)
def cyl(p):
    return wrap(np.arctan2(p[:,:,0],p[:,:,1])/(2*np.pi)+.5)

def post(j,k,p,c):
    if k==47:return # Micro-fibres are included in the helix texture.
    if k==46:
        # A01 TubeGeometry: keep the actual profile including the red-knot recess.
        strips=p.reshape(642,10,2,3,3)
        rings=np.concatenate([strips[:, :,0,0],strips[-1:,:,0,1]])[::3]
        a,b=rings[:-1],rings[1:]
        e,d=np.roll(a,-1,1),np.roll(b,-1,1)
        p=np.stack([a,b,e,b,d,e],2).reshape(-1,3,3)
        u,v=np.meshgrid(np.linspace(0,1,len(rings)),np.arange(11)/10,indexing='ij')
        basis=np.stack([u,v],2)
        a,b=basis[:-1,:-1],basis[1:,:-1]
        e,d=basis[:-1,1:],basis[1:,1:]
        uv=np.stack([a,b,e,b,d,e],2).reshape(-1,3,2)
        c=np.array([.72,.53,.27])
        slot=1
        stats['hemp']={'triangles':len(p),'z_cm':[round(100*p[:,:,2].min(),3),round(100*p[:,:,2].max(),3)],
                       'radius_cm':round(100*np.linalg.norm(p[:,:,:2],axis=2).max(),3)}
    elif k==43:
        uv=np.stack([cyl(p),1-(p[:,:,2]-.1)/1.5],2)
        cap=np.abs(normals(p)[:,2])>1e-7
        uv[cap]=p[cap,:,:2]/.42+.5
        # Separate the end-grain panel.
        uv[cap, :,0]=uv[cap,:,0]*.485+.51
        uv[cap, :,1]=uv[cap,:,1]*.48+.51
        c*=np.array([1.26,1.19,.99])
        uv[~cap]=uv[~cap]*.48+.01
        add("TrainingTarget",p,c,uv)
        return
    else:
        uv=uv_plane(p,1.85)+.5
        uv-=np.floor(uv.mean(axis=1,keepdims=True))
        uv=np.clip(uv,.01,.99)
        slot=2 if k not in (44,50) else 0
        if k==48:c[:]=[.82,.032,.022]
        if k==44:c*=1.37
    add("TrainingTarget",p,c,.01+uv*.48+np.array([slot%2,slot//2])*.5)

for i in range(44):
    for j,k,p,c in raw(i):
        if i==43:
            post(j,k,p,c)
        elif i==39:
            keep=p[:,:,2].min(1)<-.01
            stats['removed_upper_cap']=int((~keep).sum())
            add('Court',p[keep],c[keep]*.72)
        elif i==40:
            keep=np.linalg.norm(normals(p),axis=1)>1e-9
            assert int((~keep).sum())==220
            stats['removed_degenerate']=220
            p=p[keep];c=c[keep]
            p[:,:,:2]*=6/5.998
            rr=np.linalg.norm(p[:,:,:2],axis=2)
            c*=np.array([.72,.82,.98])*(1-.46*np.clip((rr-4.1)/1.91,0,1))[:,:,None]
            add('Court',p,c,p[:,:,:2]/12+.5)
        elif 1<=i<=3:
            rock=rocks[i-1]
            stats['trim_'+rock['id']]=trim(p,rock)
            h=np.clip(p[:,:,2:]/(rock['height']/100),0,1)
            c=c*.53+np.array([.042,.060,.096])
            c*=.57+.8*h
            add('Crags',p,c)
        elif i==0:add('Hill',p,c*[.78,.91,1.25])
        elif i==4:
            # Pull the inner verge off the collision-free jump cylinder, fading out by r=7.5.
            r=np.linalg.norm(p[:,:,:2],axis=2,keepdims=True)
            p[:,:,:2]*=1+.24*np.clip((7.5-r)/1.3,0,1)/r
            add('Verge',p,c*[.71,.99,1.18])
        elif i==5:add('Ancient',p,c*[1.36,1.43,1.64])
        elif i==6:add('Crown',p,c*[.82,.94,1.22])
        elif 7<=i<=10:
            c*=np.array([1.1,1.32,1.65])
            add('Ridges',p,c)
        elif 11<=i<=38:
            if i in (16,29):add('Windows',p,[1,.48,.13])
            else:add('Village',p,c*[.86,1.,1.28])
        elif i==41:
            u=wrap(np.arctan2(p[:,:,0],-p[:,:,1])/(2*np.pi)+.5)
            v=.5-np.arcsin(np.clip(p[:,:,2]/106,-1,1))/np.pi
            add('Stars',p,[1,1,1],np.stack([u,v],2))
        elif i==42:add('Crescent',p,[.74,.9,1.])

def finish():
    paint()
    for key,items in parts.items():
        p,c,uv=(np.concatenate(x) for x in zip(*items))
        good=np.linalg.norm(normals(p),axis=1)>1e-10
        p,c,uv=p[good],c[good],uv[good]
        # For almost point-like cap UVs fall back to the dominant projection.
        a=uv[:,1]-uv[:,0];b=uv[:,2]-uv[:,0]
        fix=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])<1e-12
        uv[fix]=uv_plane(p[fix])
        name='SM_'+key
        glb(name,p,c,uv)
        manifest[name]=dict(triangles=len(p),bounds=[x(p,axis=(0,1)).round(5).tolist() for x in [np.min,np.max]])
        print(key,len(p), 'culled',int((~good).sum()))
    (OUT/'manifest.json').write_text(json.dumps(dict(meshes=manifest,repairs=stats),indent=2)+'\n',encoding='utf8')
if __name__=='__main__':finish()
