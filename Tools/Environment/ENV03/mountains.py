"""Wrap the A01 three-section ridges and five cloud profiles into a closed mountain basin."""
from a01 import raw, np
tau=np.pi*2

def strips(grid):
    a,b,c,d=grid[:-1,:-1],grid[1:,:-1],grid[:-1,1:],grid[1:,1:]
    return np.stack((a,b,c,b,d,c),2).reshape(-1,3,grid.shape[-1])

def profile(i):
    p=next(raw(i))[2]
    # Reconstruct the vertex grid from the portable triangles, not from a fresh noise field.
    if i==10:
        q=p.reshape(5,130,2,3,3)
        return np.concatenate((q[:,:,0,0],q[:,-1:,0,1]),1)
    q=p.reshape(165,4,3,3)
    return np.concatenate((np.stack((q[:,0,0],q[:,2,0],q[:,2,2]),1),
                           np.array([[q[-1,0,1],q[-1,2,1],q[-1,3,1]]])),0)

def basin(add):
    cloud=profile(10)
    layers={}
    for k in (2,1,0):
        q=profile(7+k)
        n=1728
        a=np.linspace(-np.pi,np.pi,n+1)
        r0=29+18*k
        # Fixed azimuth in a 360 degree texture. No horizontal warping at the skyline.
        uv=.5+a/tau
        front=np.clip((1.25-np.abs(a))/.42,0,1)
        x=r0*np.tan(np.clip(a,-1.15,1.15))
        x=x*front+(1-front)*75*np.sin(a*2+.7*k)
        def sample(row,j):
            return np.interp(x,row[:,0],row[:,j])
        def interp(j):
            return sample(q[:,j],2)
        # Closure uses the same portable samples on both sides.
        seam=np.clip((abs(a)-2.74)/.4,0,1)
        x=x*(1-seam)
        y=interp(0)
        depth=interp(0)-interp(1)
        cloud_z=sample(cloud[2*k],2)
        peak=np.exp(-((a-.56)/.12)**2)+.52*np.exp(-((a+.28)/.12)**2)
        fine=np.sin(a*134+3*k)+.49*np.sin(a*331)+.46*np.cos(a*578+k)
        top=(.25,.64,2.72)[k]+(.56,.72,.64)[k]*y+(.13,.09,.068)[k]*fine
        top+=peak*(.6,1.3,3.4)[k]+.3*cloud_z+.24*np.sin(a*31+k)
        top+=(1-front)*(.8+np.cos(a*7+k)*.8)
        rr=-sample(q[:,0],1)
        # Match the far crest to the painted mountain/sky boundary. The UV itself
        # stays a world angle. Preserve A01 undulation and cloud relief below it.
        if k==2:
            marks=np.array([[0,147],[46,135],[71,144],[109,131],[143,133],[165,144],
                [211,127],[234,130],[278,144],[312,139],[326,141],[376,123],[420,138],
                [466,153],[510,147],[558,156],[613,157],[645,149],[673,153],[710,137],
                [744,145],[760,121],[784,95],[798,97],[816,108],[839,126],[883,109],
                [907,118],[922,131],[952,118],[983,136],[1007,132],[1040,139]])
            # Match the texture's wrap join at both flanks.
            marks[0,1]=marks[-1,1]=143
            t=a/tau
            atlas_u=np.where(abs(t)<=1/6,.5+3*t,np.where(t>0,1.25-1.5*t,-.25-1.5*t))
            crest=np.interp(1040*atlas_u,marks[:,0],marks[:,1])/347
            top=2.8+rr*np.tan((.426-crest-.004)/1.62)+.12*fine+.09*y
            depth=np.clip(depth,.96,2.21)
            # The rear skyline uses Genesis elevations and its own wind-cut peaks.
            front_weight=np.clip((1.039-abs(a))/.268,0,1)
            unique=4.16+.74*y+.34*np.sin(7*a)+.11*fine+.17*np.cos(17*a)
            top=top*front_weight+unique*(1-front_weight)
            ceiling=2.8+(.68*(top-2.8))
            ceiling=np.minimum.reduce([np.roll(ceiling[:-1],s) for s in [-9,-5,0,5,9]])
            ceiling=np.r_[ceiling,ceiling[0]]-.98
        elif k==1:
            # Smooth lower envelope. Maintain leeway for independently moving layers.
            top=.5*(top+ceiling-np.hypot(top-ceiling,.46))+.027*fine
            middle=top
        else:
            limit=2.8+(middle-2.8)*.62-.62
            top=.5*(top+limit-np.hypot(top-limit,.42))+.035*fine
        levels=np.stack([top,top-.33,top-depth*.52,top-depth,interp(2),interp(2)-6],1)
        radius=rr[:,None]-np.array([0,.15,.71,1.30,4.7,5.1])
        radius+=np.sin(a*19)[:,None]*np.array([0,.03,.3,.5,.55,.55])
        # Independent angular projection at a fixed datum, in world space.
        # The ridge relief changes visibility, never the direction of the texture.
        alt=np.arctan2(levels-2.8,radius)
        v0=(.592,.485,.426)[k]-(1.24,1.41,1.62)[k]*alt
        v=np.minimum(v0,.943)+.04*np.tanh(np.maximum(v0-.943,0)*25)
        assert v.min()>.05 and v.max()<1
        # Separate strips avoid painting distant bright fog on foreground crests.
        v=(v*.5 if k==2 else .5+.25*k+.25*v)
        grid=np.stack((radius*np.sin(a[:,None]),-radius*np.cos(a[:,None]),levels),2)
        grid[-1]=grid[0]
        tex=np.stack((np.broadcast_to(uv[:,None],v.shape),v),2)
        shade=np.array([.87,.87,.88,.91,.65,.53])[None,:,None]*np.array([.87,.94,1.])
        col=np.broadcast_to(shade,grid.shape).copy()
        # Raise valley light according to the original banks, avoiding opaque strips at ridge height.
        for j in [0,1]:
            i=min(4,2*k+j)
            col[:,2+j]+=np.clip(.035+.06*(sample(cloud[i],2)+3.1-i*.64),0,.28)[:,None]
        col[-1]=col[0]
        assert abs(uv[-1]-uv[0]-1)<1e-6 and np.allclose(grid[0],grid[-1])
        layers[k]=(strips(grid),strips(col),strips(tex))
    for k in range(3):add('Ridges',*layers[k])
