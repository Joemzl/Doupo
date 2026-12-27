"""A01 derivative. All input mesh positions are read from the approved portable."""
from a01 import OUT, INPUT, np, json, raw, normals, glb, uv_plane
from paint import paint
from foreground import plant
from crags import weather
from mountains import basin
from garden import garden, shoulder, village, branch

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
    if k==50:return # Replace dark vertical wire slivers by cedar grain.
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
        c*=np.array([1.63,1.52,1.24])
        uv[~cap]=uv[~cap]*.48+.01
        add("TrainingTarget",p,c,uv)
        return
    else:
        uv=uv_plane(p,1.85)+.5
        uv-=np.floor(uv.mean(axis=1,keepdims=True))
        uv=np.clip(uv,.01,.99)
        slot=2 if k not in (44,50) else 0
        if k==44:
            c*=2.20
            if j in (1,2):
                uv=np.stack([p[:,:,0]*1.72+.5,.5-p[:,:,1]*2.7],2)
                side=np.abs(normals(p)[:,0])>.000001
                uv[side,:,0]=p[side,:,2]*7+.1
        if k==48:
            if j in (9,10):p[:,:,2]=1.04+(p[:,:,2]-1.04)*1.18
            c[:]=[1,.033,.019]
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
            edge=rr+.184*np.sin(3.42*p[:,:,0]+1.25*p[:,:,1])+.18*np.cos(5.55*p[:,:,1])
            c*=np.array([1.68,1.62,1.75])*(1-.39*np.clip((edge-4.18)/1.69,0,1))[:,:,None]
            # A meandering seam of warmer weathered soil, with the actual moon still dynamic.
            x,y=p[:,:,0],p[:,:,1]
            t=.82*np.exp(-((x+.9*np.sin(y*1.14)-.47)/2.63)**2-((y-.22)/3.37)**2)
            t+=.22*np.exp(-((x+3.1)**2+(y-1.6)**2)/1.83)
            c*=1+t[:,:,None]*np.array([.71,.197,-.147])
            add('Court',p,c,p[:,:,:2]/12+.5)
        elif 1<=i<=3:
            rock=rocks[i-1]
            stats['trim_'+rock['id']]=trim(p,rock)
            stats['bevel_'+rock['id']]=weather(add,p,c,rock,i,trim)
        elif i==0:add('Hill',p,c*[.62,.71,.94])
        elif i==4:
            # Pull the inner verge off the collision-free jump cylinder, fading out by r=7.5.
            r=np.linalg.norm(p[:,:,:2],axis=2,keepdims=True)
            p[:,:,:2]*=1+.24*np.clip((7.5-r)/1.3,0,1)/r
            add('Verge',p,c*[.71,.99,1.18])
        elif i==5:add('Ancient',p,c*[3.25,3.31,3.37],np.stack([p[:,:,0]*.52+p[:,:,1]*.21,-p[:,:,2]*.305],2))
        elif i==6:add('Crown',p,c*[1.12,1.51,2.07])
        elif i==7:basin(add)
        elif i==11:village(add)
        elif i==41:
            u=wrap(np.arctan2(p[:,:,0],-p[:,:,1])/(2*np.pi)+.5)
            v=.5-np.arcsin(np.clip(p[:,:,2]/106,-1,1))/np.pi
            add('Stars',p,[1,1,1],np.stack([u,v],2))
        elif i==42:add('Crescent',p,[.74,.9,1.])

shoulder(add,parts['Court'][-1])
garden(add)
for x in [-.15,.15]:
    for y in [-.136,.136]:
        branch(add,[[x,y,.098],[x,y,.108],[x,y,.109]],[.014,.012,.0009],[.43,.25,.12],9,'TrainingTarget')

def finish():
    paint()
    for key,items in parts.items():
        p,c,uv=(np.concatenate(x) for x in zip(*items))
        if key=='Verge':
            plant(p,c)
            # Preserve low flowers at the outer limit of a +14 degree boom.
            radius=np.linalg.norm(p[:,:,:2],axis=2)
            # Tall clumps start at r=14.35. Only compress short infield foliage.
            w=np.clip((13.32-radius)/1.15,0,1)
            high=p[:,:,2]>0
            z=p[:,:,2]
            p[:,:,2]=np.where(high,z*(1-w)+.125*np.tanh(z*7.4)*w,z)
        if key in ['Ancient','Crown']:
            radius=np.linalg.norm(p[:,:,:2],axis=2,keepdims=True)
            p[:,:,:2]*=1+1.35*np.maximum(12.36-radius,0)/radius
        if key in ['Ancient','Crown']:
            # Sculpt a broken silver edge where foliage and bark face the source.
            norm=-normals(p)
            norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1e-10)
            facing=np.maximum(norm@np.array([.55,-.42,.73]),0)[:,None,None]
            glint=np.maximum(norm@np.array([.77,.54,.34]),0)[:,None,None]
            c*=1.19
            c+=(.55 if key=='Crown' else 1)*facing**3*[.092,.173,.21]+(.43 if key=="Crown" else 1)*glint**4*[.065,.11,.121]
            if key=='Crown':
                c*=np.array([.91,.90,.82])
                c+=np.array([.017,.033,.026])
            if key=='Ancient':
                h=p[:,:,2:]
                c+=np.maximum(1-h/1.23,0)*np.array([.025,.058,.023])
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
