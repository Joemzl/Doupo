"""All construction in UE metres, +Y toward viewer. GLB stores (x,z,y)."""
from textures import out,np,math
import json,struct,random
from math import sin,cos,pi,tau
from pathlib import Path
R=random.Random(1227)
U=R.uniform
V=lambda *p:np.array(p,dtype=float)
def unit(v):return v/max(1e-9,np.linalg.norm(v))
Z=V(0,0,1)
def axes(v):
    a=unit(np.cross(v,Z if abs(unit(v)[2])<.95 else V(0,1,0)))
    return a,unit(np.cross(v,a))
def ring(p,r,n=16,axis=Z,phase=0):
    a,b=axes(axis)
    return [p+r*(a*cos(t)+b*sin(t)) for t in (phase+i*tau/n for i in range(n))]
def tint(c,s): return np.clip(np.array(c)*s,0,255)
class Mesh:
    def __init__(self,name,kind='Plain'):
        self.name='SM_'+name
        self.kind=kind
        self.pts=[];self.uv=[];self.col=[];self.ids=[]
    def face(self,p,c,uv=None):
        i=len(self.pts)
        self.pts.extend(p)
        self.uv.extend(uv or [(0,0),(1,0),(1,1),(0,1)][:len(p)])
        self.col.extend([c]*len(p))
        for j in range(2,len(p)):self.ids.extend([i,i+j-1,i+j])
    def tube(self,p,q,r,s,c,n=10,cap=True):
        p,q=np.array(p),np.array(q)
        self.bridge(ring(p,r,n,q-p),ring(q,s,n,q-p),c)
        if cap:
            for x,rad,sign in [(q,s,1),(p,r,-1)]:
                edge=ring(x,rad,n,q-p)
                for j in range(n):self.face([edge[j],edge[(j+sign)%n],x],tint(c,1.12))
    def bridge(self,a,b,c,v=0,w=1,rough=.12):
        n=len(a)
        for i in range(n):
            k=(i+1)%n
            self.face([a[i],a[k],b[k],b[i]],tint(c,U(1-rough,1+rough)),[(i/n,v),(k/n if k else 1,v),((i+1)/n,w),(i/n,w)])
    def box(self,x,y,z,a,b,h,c):
        p=[V(x+i*a/2,y+j*b/2,z-h/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        q=[v+h*Z for v in p]
        self.bridge(p,q,c)
        self.face(q,tint(c,1.1));self.face(p[::-1],c)
    def write(self):
        xyz=np.array(self.pts,'<f4')[:,[0,2,1]]
        tris=np.array(self.ids,'<u4').reshape(-1,3)[:,::-1].copy()
        normals=np.zeros_like(xyz)
        a,b,c=xyz[tris].transpose(1,0,2)
        f=np.cross(b-a,c-a)
        for j in range(3):normals[tris[:,j]]=f
        normals/=np.maximum(1e-9,np.linalg.norm(normals,axis=1,keepdims=True))
        assert np.isfinite(normals).all() and np.linalg.norm(normals,axis=1).min()>.99,self.name
        colors=np.column_stack((np.array(self.col)/255,np.ones(len(xyz)))).astype('<f4')
        data=b''; acc=[]; views=[]
        for arr,ty in zip([xyz,normals,np.array(self.uv,'<f4'),colors,tris.ravel()],['VEC3','VEC3','VEC2','VEC4','SCALAR']):
            acc.append(dict(bufferView=len(views),componentType=5125 if ty=='SCALAR' else 5126,count=len(arr),type=ty))
            views.append(dict(buffer=0,byteOffset=len(data),byteLength=arr.nbytes))
            data+=arr.tobytes()
        acc[0].update(min=xyz.min(0).tolist(),max=xyz.max(0).tolist())
        js=dict(asset={'version':'2.0'},scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=self.name)],meshes=[dict(name=self.name,primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2,COLOR_0=3),indices=4)])],buffers=[dict(byteLength=len(data))],accessors=acc,bufferViews=views)
        j=json.dumps(js).encode()
        j+=b' '*(-len(j)%4)
        (out/(self.name+'.glb')).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(data),len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\0')+data)
        manifest[self.name]=dict(surface=self.kind,triangles=len(tris),bounds=[a[:,[0,2,1]].tolist()[0] for a in (xyz.min(0,keepdims=True),xyz.max(0,keepdims=True))])
        print(self.name,len(tris))
manifest={}
white=(255,255,255)
def sky():
    m=Mesh('Overlook','Overlook')
    for i in range(256):
        def point(k,z):
            t=(k/256-.5)*tau
            return V(240*sin(t),-240*cos(t),z*240*pi/4)
        u=i/256; v=(i+1)/256
        m.face([point(i,1),point(i+1,1),point(i+1,-1),point(i,-1)],white,[(u,0),(v,0),(v,1),(u,1)])
        for z in [1,-1]:
            y=.005 if z==1 else .995
            m.face([point(i,z),point(i+1,z),Z*z*190],white,[(u,y),(v,y),(.5,y+.001)])
    m.write()
def floor():
    m=Mesh('Court','Loam')
    p=ring(V(0,0,0),6,128)
    for i in range(128):
        a,b=p[i-1],p[i]
        m.face([a,b,Z*0],white,[(.5+v[0]/12,.5+v[1]/12) for v in [a,b,Z*0]])
        m.face([a-Z*.24,b-Z*.24,b,a],(90,96,101))
    m.write()
def target():
    m=Mesh('TrainingTarget','Grain')
    wood=(151,111,94); dark=(74,46,36); iron=(85,91,105)
    m.tube((0,0,0),(0,0,.025),.26,.254,iron,48)
    m.box(0,0,.069,.41,.24,.112,wood)
    for i in [-1,1]:
        x=i*.157
        m.box(x,0,.073,.096,.318,.146,(149,99,67))
        for j in [-1,1]:
            m.tube((x,j*.156,.075),(x,j*.167,.075),.021,.016,iron,8)
            m.box(x,j*.107,.149,.097,.028,.009,iron)
    m.tube((0,0,.125),(0,0,1.6),.193,.182,wood,48)
    for j in range(50):
        t=U(0,tau); h=U(.18,1.53)
        def bark(a,z):
            return V(sin(a),cos(a),0)*(.195-.0074*(z-.12))+Z*z
        m.face([bark(t,h),bark(t+.025,h+.015),bark(t+.04,min(h+.23,1.595))],dark)
    for j in range(10):
        z=.86+j*.036
        for k in range(96):
            a=k*tau/96;b=(k+1)*tau/96
            def cord(t):return V(.205*sin(t),.205*cos(t),z+.006*sin(t*2+j*.5)+.002*sin(26*t))
            m.tube(cord(a),cord(b),.021,.021,tint((255,209,145),.96+.21*sin(k*pi/2)),6,False)
    red=(255,73,40)
    for k in [-1,1]:
        a=V(.075,.229,.98)
        for j in range(8):
            t=(j+1)/8
            b=V(.075+k*.088*t,.229-.026*t+.006*sin(t*7),.98-.34*t+.05*k*t)
            m.face([a-V(.022,0,0),a+V(.022,0,0),b+V(.024,0,0),b-V(.024,0,0)],tint(red,U(.81,1.05)))
            a=b
    m.tube((.075,.201,.992),(.075,.237,.992),.038,.033,red,12)
    m.tube((0,0,.132),(0,0,.18),.198,.198,iron,40)
    m.write()
def landscape():
    m=Mesh('Crags','Crag')
    # Genesis glTF root and children, read original positions; keep exact extents after faceting.
    data=(Path(__file__).resolve().parents[2]/'ART10'/'HillCourt.glb').read_bytes()
    ln=struct.unpack_from('<I',data,12)[0]
    d=json.loads(data[20:20+ln])
    def read(i):
        a=d['accessors'][i];view=d['bufferViews'][a['bufferView']]
        return np.frombuffer(data,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*(3 if a['type']=='VEC3' else 1),28+ln+view.get('byteOffset',0)+a.get('byteOffset',0))
    for j in range(2,5):
        mat=np.array(d['nodes'][1+3*j]['matrix']).reshape(4,4)
        p=d['meshes'][j]['primitives'][0]
        x=read(p['attributes']['POSITION']).reshape(-1,3)
        x=(x@mat[:3,:3]+mat[3,:3])[:,[0,2,1]]
        low=x.min(0); high=x.max(0); center=(high+low)/2
        faces=x[read(p['indices']).reshape(-1,3)]
        for iteration in range(3):
            sub=[]
            def mid(a,b):
                v=(a+b)*.5
                return center+(v-center)*(1+.22/(2**iteration)+.089*cos(v@V(17,21,27))/(iteration+1))
            for a,b,c in faces:
                u,v,w=mid(a,b),mid(b,c),mid(c,a)
                sub.extend([[a,u,w],[u,b,v],[w,v,c],[u,v,w]])
            faces=np.array(sub)
        faces=low+(faces-faces.min((0,1)))/np.ptp(faces,axis=(0,1))*(high-low)
        for f in faces:
            a,b,c=f
            n=unit(np.cross(b-a,c-a))
            if n@(a-center)<0:n=-n;f=f[::-1]
            k=max(0,n@unit(V(.5,-.45,1)))
            col=(97,122,94) if n[2]>.34 and sin(a[0]*6+a[1]*5)+U(0,1)>.97 else (117,140,178)
            m.face(f,tint(col,.78+.53*k+U(-.041,.041)),[tuple(v[[0,1]]+V(.28,.72)*v[2]) for v in f])
    for j in range(390):
        t=U(0,tau); r=U(5.74,7.7)
        s=U(.02,.24)*(1 if r>6 else .21)
        center=V(r*cos(t),r*sin(t),-.04 if r>6 else -.003)
        m.tube(center-.22*Z,center+s*.61*Z,s,s*.56,(104,133,161),6)
    p=ring(-Z*.12,6.8,112)
    q=ring(-Z*3.9,7.9,112)
    for j in range(112):
        m.face([p[j-1],p[j],-Z*.12],(71,93,96))
        m.face([q[j-1],q[j],p[j],p[j-1]],(53,70,82))
    m.write()
def flora():
    m=Mesh('Camphor','Grain')
    l=Mesh('Canopy')
    grass=Mesh('Verge')
    def leaves(p,s,n,shade):
        for _ in range(n):
            pos=p+V(U(-.84,.84),U(-.84,.84),U(-.53,.53))*s
            t=U(0,tau); a=V(cos(t),sin(t),U(-.55,.55))*s
            b=V(-a[1],a[0],U(.12,.42)*s)
            col=tint(R.choice([(42,85,102),(58,104,115),(86,140,162),(37,72,98)]),shade)
            l.face([pos,pos+a*.24+b*.104,pos+a*.47-Z*.044,pos+a*.23-b*.101],col)
    def limb(p,q,r,s,depth):
        v=q-p; a,b=axes(v); last=None
        for i in range(5):
            t=i/4
            center=p+v*t+(a*sin(t*tau)+b*sin(t*pi))*r*.21
            edge=[center+((1-t)*r+s*t)*(1+sin(j*13+t)*.13)*(a*cos(j*tau/12)+b*sin(j*tau/12)) for j in range(12)]
            if last:m.bridge(last,edge,(95,87,98),(i-1)/4,t,.15)
            last=edge
        for i in range(12):
            m.face([edge[i-1],edge[i],q],(77,75,78))
        if depth:
            for i in range(3):
                w=unit(unit(v)+V(U(-1.45,1.45),U(-1.45,1.45),U(-.67,1.08)))
                end=q+w*min(2.7,np.linalg.norm(v))*U(.51,.85)
                if p[2]>2.6 and end[2]<2.68:end[2]=2.68+.1*i
                limb(q,end,s*1.15,s*.49,depth-1)
        elif q[2]>2.5: leaves(q,.72,54,1)
    root=V(-5.87,-3.54,-.34)
    for i in range(11):
        t=i*tau/11
        limb(root+.91*Z,root+V(cos(t)*1.39,sin(t)*1.39,.09),.4,.08,0)
    # Continuous bent trunk, ridges in the bark spiral gradually into the crown.
    last=None
    for i in range(26):
        t=i/25
        p=root+V(1.65*t*t-.09*sin(t*tau),.42*t,4.22*t)
        radius=.44+.43*(1-t)+.36*math.exp(-t*14)
        edge=[]
        for k in range(36):
            ang=k*tau/36+.62*t+.044*sin(t*12+k*.1)
            r=radius*(1+.076*sin(k*1.1+t*3)+.056*cos(k*2.94))
            edge.append(p+V(r*cos(ang),r*sin(ang),.033*sin(ang*4)))
        if last:
            for k in range(36):
                n=(k+1)%36
                bark=(91,86,96) if i>5 or sin(k*2+i*.53)<.55 else (85,101,69)
                m.face([last[k],last[n],edge[n],edge[k]],tint(bark,.84+.21*cos(k*1.58)+.1*sin(i*.51)),[(k/36,(i-1)/25),((k+1)/36,(i-1)/25),((k+1)/36,t),(k/36,t)])
        last=edge
    for xyz in [(-1.95,-3.8,4.06),(-3,-1.1,5.17),(-6.8,-3,5.6),(-4.6,-5.9,4.3),(-4.1,-3.4,6.4)]:
        limb(p,V(*xyz),.41,.19,3)
    limb(V(-5.4,-3.17,2.52),V(-3.52,-4.8,3.27),.26,.11,2)
    for i in range(22):
        leaves(V(U(-5.65,-1.7),U(-6.1,-3.7),U(3.55,4.6)),U(.4,.87),108,U(.79,1.14))
    for j in range(34):
        t=j*tau/34
        if sin(t)<-.48 or abs(cos(t))<.27:continue
        r=U(12,18)
        p=V(cos(t)*r,sin(t)*r,-4)
        limb(p,p+Z*U(6,8),.56,.21,2)
    # Keep distant limbs and leaf islands away from the camera orbit.
    for j in range(54):
        t=j*tau/54
        r=U(9.1,11)
        a=V(cos(t)*r,sin(t)*r,U(-1.9,-.91))
        for k in range(4):
            b=a+V(U(-.85,.85),U(-.85,.85),U(.5,1.5))
            if sin(t)<-.4:b[2]-=.39 if cos(t)>.39 else .16
            m.tube(a-Z,b,.098,.031,(54,68,83),6,False)
            leaves(b,U(.53,.93),42,U(.42,.86))
    for i in range(820):
        t=U(0,tau);r=U(5.44,6.9)
        p=V(cos(t)*r,sin(t)*r,-.009 if r<6 else -.13)
        s=U(.046,.23) if r<6 else U(.17,.46)
        for j in range(13):
            a=U(0,tau)
            v=V(cos(a),sin(a),0)*s*U(.35,.99)
            w=V(-v[1],v[0],0)*.11
            q=p+v*.4+Z*s*.7
            col=tint(R.choice([(86,132,87),(48,109,95),(101,145,127)]),U(.59,1.22))
            grass.face([p-w,p+w,q+w,q-w],tint(col,.69))
            grass.face([q-w,q+w,p+v+Z*s*U(.53,1.37)],col)
        if i%7==0:
            q=p+Z*s*1.45
            grass.tube(p,q,.006,.004,(75,118,80),4)
            for j in range(5):
                v=V(cos(j*tau/5),sin(j*tau/5),.41)*.044
                w=V(-v[1],v[0],0)*.36
                grass.face([q,q+v*.61+w,q+v,q+v*.61-w],(234,240,245))
    for j in range(138):
        t=U(0,tau); r=U(4.87,5.98)
        p=V(cos(t)*r,sin(t)*r,-.003)
        if abs(p[0])<1.56: continue
        for i in range(R.randint(5,13)):
            h=U(.036,.132)
            a=U(0,tau)
            v=V(cos(a),sin(a),0)*h
            w=V(-v[1],v[0],0)
            q=p+v*.71+Z*h
            grass.face([p,q+w*.18,q+v*.9-Z*.27*h,q-w*.18],(94,142,92))
        if j%3:continue
        for k in range(4):
            a=U(0,tau)
            q=p+V(cos(a)*.09,sin(a)*.09,U(.115,.225))
            grass.tube(p,q,.004,.003,(57,99,81),4,False)
            for i in range(6):
                v=V(cos(i*tau/6),sin(i*tau/6),.46)*.033
                w=V(-v[1],v[0],0)*.33
                grass.face([q,q+v*.65-w,q+v,q+v*.65+w],(218,232,255))
            grass.tube(q,q+Z*.014,.008,.008,(255,198,69),5)
    # Shoots with denser leaf fans. Keep their silhouette clear of the crescent.
    for q in [V(-3.48,-4.81,3.27),V(-2.97,-4.92,3.16),V(-3.8,-5.13,3.39)]:
        for j in range(4):
            v=q+V(U(-.42,.31),U(-.4,.2),U(-.42,.31))
            m.tube(q,v,.034,.012,(78,74,81),6)
            leaves(v,.36,70,U(.86,1.31))
    # Buttress roots blend with the outer grass bank.
    for j in range(7):
        a=j*.35-.52
        tip=root+V(1.58*cos(a),1.32*sin(a),.27)
        lower=root+Z*.98
        mid=(lower+tip)*.5-Z*.18
        m.tube(lower,mid,.25,.17,(100,97,95),9)
        m.tube(mid,tip,.17,.041,(97,100,86),9)
    for part in [m,l,grass]:part.write()
def village():
    m=Mesh('Courtyard')
    g=Mesh('Lanterns','Glow')
    for x,y,z,n in [(14,-21,-5,2),(19,-23,-4,2),(12,-18,-6,1),(17,-17,-5.4,1),(24,-24,-5,3),(-15,-24,-6,1)]:
        x=x*1.3-.94
        y=y*1.42-2.5
        z-=2.92
        m.box(x,y,z-4,7,6,8,(19,43,69))
        for j in range(n):
            h=z+2*j; w=5-j*.6
            m.box(x,y,h+.95,w,3.6,1.9,(55,75,94))
            for i in range(9):
                a=x+(i-4)*w*.1
                m.box(a-w*.05,y+1.84,h+.98,.067,.1,1.94,(61,48,49))
                if R.random()<.79:
                    for k in [-1,1]:g.box(a+k*.094,y+1.85,h+1,.14,.025,.59,tint((255,156,60),U(.45,.9)))
            for h1 in [.53,1.47,1.68]:
                m.box(x,y+1.916,h+h1,w+.18,.12,.084,(75,65,65))
            for h1 in [.9,1.2]:
                m.box(x,y+1.883,h+h1,w,.035,.027,(47,52,68))
            for sign in [-1,1]:
                def roof(u,v):
                    return V(x+u*(w*.5+.82*v),y+sign*v*2.64,h+3.09-1.52*v+.38*v*v+.64*abs(u)**5*v)
                for i in range(32):
                    u=i/16-1
                    for k in range(4):
                        v=k/4
                        m.face([roof(u,v),roof(u+.0625,v),roof(u+.0625,v+.25),roof(u,v+.25)],(43,79,119) if i%2 else (33,63,108))
                    for k in range(4):
                        m.tube(roof(u,k*.25)+Z*.023,roof(u,(k+1)*.25)+Z*.023,.025,.025,(62,98,131),4,False)
                    m.tube(roof(u,1),roof(u+.0625,1),.069,.069,(91,137,175),5,False)
                m.tube(roof(sign,0),roof(sign*1.16,0)+Z*.28,.083,.047,(100,139,167),6)
    # A continuous tree-covered hillside hides the house plinths from high or side views.
    def hillside(u,v):
        return V(19+u*15,-32+v*12,-10.4-4.7*(u*u+v*v)+.47*cos(u*11)+.36*cos(v*12))
    for j in range(24):
        for k in range(20):
            m.face([hillside((j+a)/12-1,(k+b)/10-1) for a,b in [(0,0),(1,0),(1,1),(0,1)]],(26,60,86))
    for j in range(270):
        u,v=U(-1,1),U(.52,1)
        a=hillside(u,v)
        h=U(2.6,5.7)
        for k in range(3):
            m.tube(a+Z*(h*(.35+k*.21)),a+Z*h*(.74+k*.19),(.28-.052*k)*h,.013,tint((35,76,104),U(.59,1.02)),6,False)
    for j in range(270):
        t=U(0,tau); r=U(35,66)
        a=V(cos(t)*r,sin(t)*r,U(-14,-8))
        g.box(*a,U(.05,.26),.14,.17,tint((255,161,66),U(.32,.88)))
    m.write();g.write()
if __name__=='__main__':
    sky();floor();target();landscape();flora();village()
    (out/'meshes.json').write_text(json.dumps(manifest,indent=2))

