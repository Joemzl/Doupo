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
    for k in range(3):
        q=profile(7+k)
        n=1728
        a=np.linspace(-np.pi,np.pi,n+1)
        r0=29+18*k
        # Front 120 degrees use ART27 directly. Beyond it, change sampling density and phase.
        uv=.5+3*a/tau
        fade=np.clip((abs(a)-.7)/.6,0,1)
        uv+=fade*(.095*np.sin(4*a)+.045*np.sin(9*a))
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
        levels=np.stack([top,top-.33,top-depth*.52,top-depth,interp(2),interp(2)-6],1)
        radius=rr[:,None]-np.array([0,.15,.71,1.30,4.7,5.1])
        radius+=np.sin(a*19)[:,None]*np.array([0,.03,.3,.5,.55,.55])
        # Far layer isolates snow peaks, mid layer gets foggy saddles, foreground uses dark forest.
        v=(.72,.55,.417)[k]-(.034,.026,.019)[k]*top
        v=np.clip(v,(.62,.46,.28)[k],(.8,.61,.443)[k])
        v=v[:,None]+np.array([0,.014,.046,.103,.24,.27])[None,:]*(1-.14*k)
        v=np.minimum(v,.985)
        grid=np.stack((radius*np.sin(a[:,None]),-radius*np.cos(a[:,None]),levels),2)
        grid[-1]=grid[0]
        tex=np.stack((np.broadcast_to(uv[:,None],v.shape),v),2)
        shade=np.array([.91,.76,.74,.85,.52,.45])[None,:,None]*np.array([.91,.97,1.])
        col=np.broadcast_to(shade,grid.shape).copy()
        # Raise valley light according to the original banks, avoiding opaque strips at ridge height.
        for j in [0,1]:
            i=min(4,2*k+j)
            col[:,2+j]+=np.clip(.14+.12*(sample(cloud[i],2)+3.1-i*.64),0,.28)[:,None]
        col[-1]=col[0]
        assert abs(uv[-1]-uv[0]-3)<1e-6 and np.allclose(grid[0],grid[-1])
        add('Ridges',strips(grid),strips(col),strips(tex))
