"""Bevel and split the actual Genesis crag rings, preserving the approved six contact planes."""
from a01 import np,normals,uv_plane
from mountains import strips,tau
from garden import leaf

def weather(add,p,c,rock,i,trim):
    rng=np.random.default_rng(302+i)
    h=rock['height']*.01
    ctr=np.array(rock['center_xy'])*.01
    base=p[:12:2,0]
    pieces=p[12:-6].reshape(3,6,206,3,3)
    rows=np.stack([base,p[:12:2,1],*pieces[:,:,0,1]],0)
    assert np.allclose(rows[1,:,:2],np.asarray(rock['outline_xy'])*.01,atol=.001)
    # Cut corners along adjacent faces. Keep the mass asymmetric around the original peak.
    pre,post=np.roll(rows,1,axis=1),np.roll(rows,-1,axis=1)
    grid=np.stack((rows*.91+pre*.09,rows,rows*.89+post*.11,.5*(rows+post)),axis=2).reshape(5,24,3)
    grid[:,1::4]=rows*.95+.025*(pre+post)
    angle=np.arctan2(grid[:,:,1]-ctr[1],grid[:,:,0]-ctr[0])
    phase=[0,1.1,3.5,5.8][i]
    for j in range(2,5):
        a=angle[j]
        slope=np.cos(a+phase)
        fracture=np.sin(a*3+phase+j*.65)
        scale=1+.11*slope+.087*fracture+.024*rng.normal(size=len(a))
        grid[j,:,:2]=ctr+(grid[j,:,:2]-ctr)*scale[:,None]
        grid[j,:,0]+=[.0,-.062,-.14,.071][i]*(j-1)
        grid[j,:,1]+=[0,-.07,.044,-.04][i]*(j-1)*.6
        delta=(.1 if j<4 else .067)*slope+.052*fracture+.014*rng.normal(size=len(a))
        grid[j,:,2]=np.clip(grid[j,:,2]+delta*h,.2*h,[0,0,.59,.84,.988][j]*h)
    # Additional narrow shoulders with non-uniform fractured planes.
    def split(row,t):
        mid=grid[row]*(1-t)+grid[row+1]*t
        mid[:,:2]=ctr+(mid[:,:2]-ctr)*rng.uniform(.99,1.068,(len(mid),1))
        return mid
    stack=np.stack([grid[0],grid[1],split(1,.17),grid[2],split(2,.8),grid[3],split(3,.35),grid[4]])
    stack=np.concatenate((stack,stack[:,:1]),1)
    body=strips(stack)
    tip=p[-1,1].copy()
    tip[:2]+=np.array([-.079,-.016]) if i==2 else [.024,.02]
    cap=np.stack((grid[4],np.broadcast_to(tip,grid[4].shape),np.roll(grid[4],-1,axis=0)),1)
    body=np.concatenate((body,cap))
    trim(body,rock)
    source=c[:12:2].mean(1)
    colour=source[(np.arange(len(body))//8)%6,None,:]*.21+[.115,.144,.19]
    z=np.clip(body[:,:,2:]/h,0,1)
    n=normals(body)
    upward=np.clip(-n[:,2]/np.maximum(np.linalg.norm(n,axis=1),1e-9),0,1)
    tint=np.array([[1,1,1],[.88,.99,1],[.85,.9,.98],[1,.995,.93]])[i]
    colours=colour*(.51+.95*z)*(.87+.57*upward[:,None,None])*tint
    colours*=rng.uniform(.89,1.08,(len(body),1,1))
    uv=uv_plane(body,[0,.63,.435,.78][i]) + np.array([[0,0],[.15,.33],[.72,.07],[.25,.52]])[i]
    add('Crags',body,colours,uv)
    # Recessed low tufts remain inside each rock footprint. Keep the central jump lane clear.
    def tuft(group,t,c,uv=None):
        tri=np.concatenate((body[-1:],t))
        trim(tri,rock)
        add('Crags',tri[1:],c,uv)
    for j in range(35):
        edge=rng.integers(24)
        centre=grid[1,edge].copy()
        centre[:2]=ctr+.981*(centre[:2]-ctr)
        centre[2]=.008
        leaf(tuft,centre,[.04,.07,1.18],9,rng.uniform(.06,.155),[.065,.172,.094])
    return len(body)
