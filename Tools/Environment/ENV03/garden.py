"""Local detailing on A01 in UE-axis metres. Keep tall foliage outside the camera sweep."""
from a01 import np, raw
from mountains import strips,tau
rng=np.random.default_rng(2703)
sin,cos=np.sin,np.cos
def land(x,y):
    k=np.maximum(np.hypot(x,y)-6,0)
    return (-.14-np.minimum(k,11)*.085-np.maximum(k-11,0)*.32+
            np.minimum(1,k*.22)*(.24*sin(x*.42+y*.27)+.18*cos(y*.37-x*.18)))

def branch(add,points,radii,col,sides=7,key='Ancient'):
    v=np.asarray(points)
    t=np.gradient(v,axis=0)
    t/=np.linalg.norm(t,axis=1,keepdims=True)
    d=np.cross(t,[0,1,0] if abs(t[0,1])<.88 else [1,0,0])
    d/=np.linalg.norm(d,axis=1,keepdims=True)
    b=np.cross(t,d)
    a=np.linspace(0,tau,sides+1)[None,:,None]
    xy=d[:,None,:]*cos(a)+b[:,None,:]*sin(a)
    grid=v[:,None,:]+np.array(radii)[:,None,None]*xy*(1+.07*cos(a*4))
    uu,vv=np.meshgrid(a.ravel()/tau,np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))])
    uv=np.stack((uu,-vv*.54),2)
    p=strips(grid)
    tex=strips(uv)
    if key=='TrainingTarget':
        tex=tex*.44+.52
    add(key,p,col,tex)

def leaf(add,origin,direction,n,size,col,key='Crown'):
    # A cluster of folded lanceolate leaflets; tips taper and dip with distance.
    origin=np.broadcast_to(origin,(n,3))
    phi=rng.uniform(0,tau,(n,1))
    vec=np.concatenate([cos(phi),sin(phi),rng.uniform(-.57,.76,(n,1))],1)
    vec=(vec+direction)*size*rng.uniform(.44,1.,(n,1))
    side=np.cross(vec,[0,0,1])*.27
    mid=origin+.44*vec+[0,0,size*.16]
    tip=origin+vec
    p=np.stack([origin,mid-side,tip,tip,mid+side,origin],1).reshape(-1,3,3)
    color=(np.broadcast_to(col,(n,3))*rng.uniform(.65,1.4,(n,1)))
    c=np.repeat(color,2,axis=0)[:,None,:]*np.array([.93,1.16,.93])[None,:,None]
    add(key,p,c)

def shoulder(add):
    a=np.linspace(0,tau,321)[:,None]
    r=6+np.array([0,.04,.18,.52,.94,1.45])
    r=r+(sin(a*13)*.2+cos(a*41)*.12)*(r-6)
    x,y=r*cos(a),r*sin(a)
    z=land(x,y)*np.array([0,.06,.21,.56,.89,1.32])-.002
    grid=np.stack([x,y,z],2)
    c=np.broadcast_to(np.array([.093,.111,.128])[None,None,:],grid.shape)
    c=c*(.92+.23*sin(11*a)+.11*cos(32*a))[:,:,None]
    add('Hill',strips(grid),strips(c))
    for i in range(405):
        angle=rng.uniform(0,tau)
        rad=rng.uniform(6.21,7.92)
        x,y=rad*cos(angle),rad*sin(angle)
        z=max(land(x,y),-.19*(rad-6))-.028
        origin=[x,y,z]
        leaf(add,origin,[0,0,1.4],9,rng.uniform(.08,.25),[.052,.15,.107],'Verge')
        if i%6==0:
            for j in range(3):
                a=rng.uniform(0,tau)
                top=[x+.062*sin(a),y+.062*cos(a),z+rng.uniform(.16,.27)]
                branch(add,[origin,top],[.006,.003],[.05,.14,.07],3,'Verge')
                leaf(add,top,[0,0,.3],5,.044,[.31,.48,.66],'Verge')

def garden(add):
    # A curved extension from the real trunk socket and lower branch fork.
    for control,r in [
        ([[-10, -11,2.25],[-9.4,-11.2,3.11],[-8.5,-11.8,3.56],[-7.7,-12,3.85],[-6.95,-12.4,4.6],[-5.3,-12.6,4.8],[-4.5,-12.7,5.3]],
          [.38,.36,.285,.22,.168,.105,.034]),
        ([[-9.9,-11,2.1],[-9.35,-11.4,2.5],[-8.5,-11.8,2.74],[-7.95,-12,3.19],[-6.84,-12.15,3.24],[-6.2,-12.3,3.75]],
          [.25,.21,.15,.13,.08,.03])]:
        branch(add,control,r,[.17,.142,.125],13)
        for j in range(2,len(control)):
            for k in [-1,1]:
                start=np.array(control[j])
                end=start+[rng.uniform(.51,1.6),k*.52,rng.uniform(.05,.75)]
                mid=(start+end)*.5+[0,.13,.17]
                branch(add,[start,mid,end],[.092,.05,.011],[.126,.13,.11])
                for l in range(7):
                    dest=end+rng.normal(0,[.44,.32,.15])
                    branch(add,[end,dest],[.024,.006],[.06,.09,.07],4)
                    leaf(add,dest,[.35,0,.16],24,.36,[.065,.204,.199])
    # Grow leaflets at the exported canopy rims.
    crown=next(raw(6))[2]
    for v in crown[::11,0]:
        leaf(add,v,[.04,0,.03],7,.31,[.046,.13,.155])
    # Eroded foothill hummocks with intermittent tall bamboo and low brush.
    for j in range(127):
        a=rng.uniform(0,tau)
        r=rng.uniform(12.95,20)
        x,y=r*sin(a),-r*cos(a)
        if -1.18<a<.51:continue
        h=land(x,y)
        for q in range(3):
            base=[x+rng.uniform(-.26,.26),y+rng.uniform(-.26,.26),h-.23]
            top=np.array(base)+rng.uniform([-.48,-.39,1],[.48,.39,3.9])
            branch(add,[base,top],[.046,.024],[.048,.122,.08],5,'Verge')
            for k in range(5):
                v=top+(base-top)*(.1*k)
                leaf(add,v,[(-1)**k*.54,0,-.05],9,.48,[.05,.138,.143],'Verge')
    for j in range(440):
        a=rng.uniform(0,tau)
        r=rng.uniform(8.15,16.9)
        x,y=r*sin(a),-r*cos(a)
        if .21<a<.66 and r>11:continue
        z=land(x,y)-.08
        height=min(.6 if r<12.4 else 1.8,rng.uniform(.46,1.6))
        for k in range(4):
            d=rng.uniform(-.36,.36,2)
            o=np.array([x+d[0],y+d[1],z])
            top=o+[0,0,height*rng.uniform(.4,.83)]
            branch(add,[o,top],[.025,.007],[.033,.059,.066],3,'Verge')
            leaf(add,top,[0,0,.13],10,.41,[.059,.154,.158],'Verge')

def village(add):
    for i in range(11,39):
        p=next(raw(i))[2]
        c=next(raw(i))[3]
        for x,y,z,s,yaw in [(6.35,-13.65,0,1,0),(3.03,-17.1,-.23,.82,-.39),
                            (9.32,-18.38,.22,1.18,.14),(12.79,-16.3,-.45,.86,-.89),
                            (5.55,-21.4,.15,1.16,-.32)]:
            mat=np.array([[cos(yaw),sin(yaw),0],[-sin(yaw),cos(yaw),0],[0,0,1]])
            offset=[x,y,z-.95]
            q=(p-[6.35,-13.65,-.95])@mat*s+offset
            if i==37:
                q[q[:,:,2]<offset[2]-.13,2]-=2.5
            if i in [16,29]:add('Windows',q,[1,.42,.101])
            else:add('Village',q,c*[.84,.96,1.23])
            if i in range(16,23):
                for step in [-.73,.57]:
                    pane=q+np.array([step*.976,step*.218,0])@mat*s
                    if i==16:add('Windows',pane,[.68,.225,.061])
                    else:add('Village',pane,c)
