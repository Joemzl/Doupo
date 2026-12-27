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
    grid=v[:,None,:]+np.array(radii)[:,None,None]*xy*(1+(.044*cos(a*4+.27*v[:,None,2:3]) if key=='Ancient' else .07*cos(a*4)))
    uu,vv=np.meshgrid(a.ravel()/tau,np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))])
    uv=np.stack((uu+.038*sin(vv*2.75+uu*tau),-vv*.295),2)
    if key!='Ancient':uv[:,:,0]=uu+.025*sin(vv*5)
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
    c=np.broadcast_to(np.array([.087,.124,.156])[None,None,:],grid.shape)
    c=c*(.85+.12*sin(11*a)+.073*cos(32*a))[:,:,None]
    c=c*np.array([.77,.79,.825,.91,1,1])[None,:,None]
    add('Hill',strips(grid),strips(c))
    for i in range(405):
        angle=rng.uniform(0,tau)
        rad=6.235+1.76*rng.random()**1.7+.06*cos(angle*7)+.29*(1+sin(angle*8+.52))
        x,y=rad*cos(angle),rad*sin(angle)
        z=max(land(x,y),-.19*(rad-6))-.028
        origin=[x,y,z]
        leaf(add,origin,[0,0,1.4],9,rng.uniform(.075,.205),[.052,.15,.107],'Verge')
        if i%6==0:
            for j in range(3):
                a=rng.uniform(0,tau)
                top=[x+.062*sin(a),y+.062*cos(a),z+rng.uniform(.16,.27)]
                branch(add,[origin,top],[.006,.003],[.05,.14,.07],3,'Verge')
                leaf(add,top,[0,0,.3],5,.044,[.31,.48,.66],'Verge')

    # Discontinuous clusters break up the edge without adding any playable obstacle.
    brush=np.random.default_rng(431)
    state=rng.bit_generator.state
    for centre in brush.uniform(0,tau,38):
        for step in range(13):
            angle=centre+brush.normal(0,.056)
            radius=brush.uniform(6.135,6.46)+.32*(1+sin(angle*8+.52))
            base=np.array([radius*cos(angle),radius*sin(angle),-.15*(radius-6)-.025])
            leaf(add,base,[0,0,1.7],6,.137,[.048,.109,.073],'Verge')

    rng.bit_generator.state=state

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
    # Tie older branch joints together with a continuous bark sleeve and forked lateral shoots.
    trunk=np.array([[-9.8,-10.4,land(-9.8,-10.4)],[-9.5,-10.55,.6],[-10,-11,2.25],
                    [-9.3,-11.8,3.63],[-8.2,-12.8,4.35],[-7.2,-13.3,4.75]])
    path=np.array([v*(1-t)+w*t for v,w in zip(trunk,trunk[1:]) for t in [.0,.28,.67]]+[trunk[-1]])
    path[1:-1]=(path[:-2]+3*path[1:-1]+path[2:])*.2
    path[:,0]+=.098*sin(np.linspace(0,3*np.pi,len(path)))
    girth=np.linspace(.699,.239,len(path))+.18*np.exp(-np.arange(len(path))*.58)
    branch(add,path,girth,[.162,.149,.154],27)
    for a in np.linspace(-.2,3.46,8):
        d=np.array([cos(a),sin(a),0])
        end=trunk[0]+1.68*d
        end[2]=land(*end[:2])-.045
        branch(add,[trunk[0]+[0,0,1.03],trunk[0]+d*.57+[0,0,.39],end],
               [.28,.295,.015],[.12,.13,.096],9)
    old=next(raw(5))[2]
    tips=old[old[:,:,2].mean(1)>5.1,1]
    for end in tips[::12]:
        for shift in [[.17,0,.04],[-.21,.16,.23]]:
            dest=end+shift
            branch(add,[end,dest],[.036,.003],[.083,.069,.058],5)
            leaf(add,dest,[.46,.05,.02],25,.41,[.086,.196,.206])
    # Grow fork foliage in little groups, keeping negative sky space above the spar.
    state=rng.bit_generator.state
    tips=old[(old[:,:,2].mean(1)>2.9)&(old[:,:,2].mean(1)<4.2),1]
    for end in tips[::5]:
        for a in [0,.94,2.7]:
            dest=end+np.array([cos(a)*.46,sin(a)*.49,rng.uniform(-.3,.45)])
            branch(add,[end,dest],[.036,.005],[.105,.088,.073],5)
            leaf(add,dest,[.36,0,.09],18,.34,[.09,.21,.217])
    rng.bit_generator.state=state
    # Eroded foothill hummocks with intermittent tall bamboo and low brush.
    for j in range(94):
        a=rng.uniform(0,tau)
        r=rng.uniform(14.35,21)
        x,y=r*sin(a),-r*cos(a)
        if min(a,tau-a)<.58 or (a>tau-1.18):continue
        h=land(x,y)
        for q in range(3):
            base=[x+rng.uniform(-.26,.26),y+rng.uniform(-.26,.26),h-.23]
            top=np.array(base)+rng.uniform([-.48,-.39,1],[.48,.39,3.36])
            branch(add,[base,top],[.046,.024],[.048,.122,.08],5,'Verge')
            for k in range(5):
                v=top+(base-top)*(.1*k)
                leaf(add,v,[(-1)**k*.54,0,-.05],8,.42,[.044,.115,.13],'Verge')
    for j in range(373):
        a=rng.uniform(0,tau)
        r=rng.uniform(8.15,16.9)
        x,y=r*sin(a),-r*cos(a)
        if .21<a<.66 and r>11:continue
        z=land(x,y)-.08
        height=min(.45 if r<13.55 else 1.68,rng.uniform(.41,1.49))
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
            if i in [16,29]:add('Windows',q,np.array([1,.415,.111])*(.61+.35*sin(x*4+i)))
            else:add('Village',q,c*[.84,.96,1.23])
            if i in range(16,23) and x!=3.03:
                for step in ([-.73] if x>8 else [-.73,.57]):
                    pane=q+np.array([step*.976,step*.218,0])@mat*s
                    if i==16:add('Windows',pane,[.68,.225,.061])
                    else:add('Village',pane,c)
