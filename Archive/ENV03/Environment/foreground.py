"""Material and planting studies in A01 coordinates, independent of gameplay collision."""
from a01 import np,raw
import cv2

def loam(data,x,y):
    # Artist's sandstone, with mineral warmth confined to the worn centre.
    X,Y=(x-.5)*12,(y-.5)*12
    r=np.hypot(X,Y)
    rng=np.random.default_rng(6521)
    def field(w,h):
        return cv2.resize(rng.normal(size=(h,w)).astype('f'),data.shape[:2],interpolation=cv2.INTER_CUBIC)
    cloud=field(7,10)
    wear=field(32,38)
    mid=np.clip((5.54-r+.29*cloud+.1*wear)/2.7,0,1)
    mid*=np.clip(.96+.13*cloud+.048*wear,.58,1.)
    data*=1+mid[:,:,None]*np.array([.115,.004,-.164])
    # Stippled indirect shade on the left rim derived from the A01 crown.
    # This is a baked colour study, not the cast shadow of the movable moon.
    canopy=np.zeros_like(X)
    n=len(x)
    points=next(raw(6))[2][::3,0]
    centers=(points[:,:2]+[8,13.55])*[.68,1.19]+[-4.7,-1.02]
    for a,b in centers:
        pt=tuple(np.rint((np.array([a,b])/12+.5)*n).astype(int))
        cv2.ellipse(canopy,pt,(int(rng.uniform(4,35)),int(rng.uniform(4,13))),float(rng.uniform(-80,35)),0,360,1.,-1)
    m=cv2.GaussianBlur(canopy,(0,0),5)
    spread=cv2.GaussianBlur(canopy,(0,0),18)
    fade=np.clip((-X-1.25)*.53,0,1)*np.clip((5.67-r)*1.85,0,1)
    data*=1-(fade*(.20*m+.12*spread))[:,:,None]*[1.,.86,.68]
    return data

def bark(data):
    n=len(data)
    y,x=np.mgrid[:n,:n].astype('f')/n
    rng=np.random.default_rng(740)
    def wind(w,h):
        return cv2.resize(rng.standard_normal((h,w)).astype('f'),(n,n),interpolation=cv2.INTER_CUBIC)
    f=x+.023*wind(6,3)+.009*wind(15,5)+.003*wind(43,13)
    vein=np.sin(2*np.pi*(13*f+wind(8,5)*.086))
    crack=np.clip((vein-.74)*6,0,1)*np.clip(.64+wind(20,7)*.43,.07,1)
    raised=np.roll(crack,6,axis=1)
    fiber=wind(91,7)*7+wind(230,29)*6
    trough=wind(26,6)*12-81*crack+26*raised+fiber
    data+=trough[:,:,None]
    # Large fissures divided into interrupted tracks with weathered edges.
    return data

def cedar(atlas,x,y):
    n=len(x)
    wood=atlas[:n,:n]
    wood*=[.889,.982,1.08]
    wood-=np.exp(-((y-.37)/.117)**8)[:,:,None]*[33,30,23]
    atlas[n:,n:]*=[.89,.97,1.07]
    # Read the actual twisting decagon at the 215 retained stations. Its
    # top/bottom contact quadrants drift as the helix winds around the post.
    tube=next(p for _,k,p,_ in raw(43) if k==46).reshape(642,10,2,3,3)
    rings=np.concatenate([tube[:,:,0,0],tube[-1:,:,0,1]])[::3]
    angle=np.arange(10)*2*np.pi/10
    dz=rings[:,:,2]-rings[:,:,2].mean(1,keepdims=True)
    phase=np.unwrap(np.arctan2(dz@np.sin(angle),dz@np.cos(angle)))
    t=(y-.02)/.96
    u=(x-.02)/.96
    phi=2*np.pi*t-np.interp(u[0],np.linspace(0,1,len(phase)),phase)[None,:]
    contact=np.exp(-8*np.sin(phi)**2)
    rng=np.random.default_rng(838)
    fleck=cv2.resize(rng.normal(size=(244,900)).astype('f'),(n,n))
    twist=2*np.pi*(186*u+4*t)+.28*fleck
    ply=218+16*np.cos(twist)+6*np.sin(3*twist-9*phi)+8*fleck
    fiber=np.sin(twist+np.sin(7*phi))**8
    tone=ply-14*fiber
    tone=(tone+.22*(atlas[:n,n:].mean(2)-218))*(1-.41*contact)
    atlas[:n,n:]=tone[:,:,None]*[.992,.972,.934]
    return atlas

def plant(p,c):
    x,y,z=p.transpose(2,0,1)
    r=np.hypot(x,y)
    a=np.arctan2(y,x)
    gaps=np.clip(.58+.55*np.sin(5*a+.13)+.43*np.cos(13*a-.9)+.38*np.sin(23*a),0,1)
    inner=np.clip((8.97-r)*.77,0,1)
    # Intermittent banks, low only. Let distant shrubs run down to the clearings.
    turn=(1.26*inner*gaps)/np.maximum(r,.01)
    x*=1+turn
    y*=1+turn
    z-=inner*gaps*(.145+.101*np.sin(9*a))
    leaf=.5+.26*np.sin(x*.81+y*2)+.24*np.cos(x*1.34-y*.39)
    c*=.77+.30*leaf[:,:,None]
    c[:,:,0]*=1+.35*leaf
    c[:,:,2]*=.90

def tree(add,path,girth,branch,leaf,garden_rng):
    # Buttress strips follow the actual bent sleeve, with a shallow taper on both ends.
    rng=np.random.default_rng(726)
    tau=2*np.pi
    for index in range(11):
        a=index*tau/11+.162*np.sin(7*index)
        t=np.linspace(0,1,len(path))
        theta=a+.48*np.sin(4*t+index*.87)+.54*t+.16*np.sin(12*t+a)
        axis=np.stack([np.cos(theta),np.sin(theta),np.zeros(len(t))],axis=1)
        guide=path+axis*girth[:,None]*(.875+.153*np.sin(t*8+a*3))[:,None]
        radii=(.138+.049*np.sin(a*3))*(1-.65*t)*(.81+.19*np.cos(13*t+2*a))
        radii[-1]=.008
        branch(add,guide,radii,[.155,.125,.093] if index%3 else [.083,.086,.074],7)
    # Split a few ridges into the surrounding roots, with uneven old limbs.
    for a,length in [(.65,1.9),(1.8,2.15),(2.64,1.43)]:
        d=np.array([np.cos(a),np.sin(a),0])
        bend=np.array([d[1],-d[0],0])
        root=path[0]
        controls=[path[4]+.38*d,path[2]+.65*d,root+.97*d+.18*bend+[0,0,.32],
                  root+length*d+.21*bend+[0,0,.08],root+(length+.19)*d+[0,0,-.19]]
        branch(add,controls,[.11,.22,.17,.083,.015],[.108,.124,.079],9)
    # Short side forks, differing sizes and tone in compact, overlapping leaf masses.
    state=garden_rng.bit_generator.state
    for i in range(18):
        start=path[rng.integers(9,15)]
        end=start+rng.uniform([-1.54,-.80,.78],[2.54,1.72,2.7])
        mid=start+.6*(end-start)+[.19,-.07,.29]
        branch(add,[start,mid,end],[.115,.068,.016],[.118,.115,.086],7)
        for j in range(6):
            base=end+rng.normal(0,[.34,.24,.14])
            branch(add,[end,base],[.022,.005],[.083,.091,.055],4)
            light=rng.uniform(.69,1.24)
            for _ in range(4):
                origin=base+rng.normal(0,[.107,.101,.057])
                leaf(add,origin,[.16,.07,.15],12,rng.uniform(.115,.25),light*np.array([.061,.171,.125]))
    garden_rng.bit_generator.state=state
