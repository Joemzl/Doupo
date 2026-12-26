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
        # Convex chisel cuts in normalized coordinates. Broad slate planes and a sloped cap.
        # The two western slabs are cut on opposing sides of the x-y diagonal.
        from scipy.spatial import HalfspaceIntersection
        radius=(high-low)*.5
        lean=[-.27,.29,-.17][j-2]
        cuts=[(1,0,.25,1),(-1,0,.19,1),(0,1,.31,1),(0,-1,.06,1),
              (lean,-.24,1,1),(0,0,-1,1),(.81,.53,.31,1.095),
              (-.78,.66,.34,1.08),(-.57,-.83,.05,1.06),(.68,-.75,.22,1.12),
              (-.54,.12,.83,1.01),(.79,-.09,.59,.91),(.02,.81,.69,.97),
              (-.03,-.82,.46,1.08),(.23,.59,.09,1.14),(-.34,.76,.46,.98),(.58,-.42,.63,.95),(.52,.32,.78,.91)]
        if j==2:cuts.append((1,-.63,0,.92))
        if j==3:cuts.append((-1,.77,.04,.89))
        planes=np.array([(a,b,c,-d) for a,b,c,d in cuts])
        points=HalfspaceIntersection(planes,np.zeros(3)).intersections
        raw=low+(points-points.min(0))/np.ptp(points,axis=0)*(high-low)
        if j==2:assert np.max(raw[:,0]-raw[:,1])<2.10
        if j==3:assert np.min(raw[:,0]-raw[:,1])>2.15
        for plane in planes:
            polygon=raw[np.abs(points@plane[:3]+plane[3])<1e-6]
            if len(polygon)<3:continue
            normal=unit(plane[:3]/radius)
            a,b=axes(normal)
            cen=polygon.mean(0)
            order=np.argsort(np.arctan2((polygon-cen)@b,(polygon-cen)@a))
            polygon=polygon[order]
            sun=normal@unit(V(.42,-.25,1))
            base=V(91,115,147)+V(55,51,48)*sun
            def draw(poly,col):
                m.face(poly,col,[(v@a*.47,v@b*.47) for v in poly])
            draw(polygon,base)
            m.col[-len(polygon):]=[tint(base,.72+.35*min(1,max(v[2],0)/high[2])) for v in polygon]
            # Fine mineral bands and rim fragments only on large faces.
            if np.ptp(polygon,axis=0).max()<.35:continue
            if normal[2]>.2:
                for k in range(len(polygon)):
                    u,v=polygon[k-1],polygon[k]
                    if np.linalg.norm(u-v)<.2:continue
                    lift=normal*.003
                    draw([u+lift,v+lift,v*.962+cen*.038+lift,u*.935+cen*.065+lift],tint(base,1.114))
            if .2<normal[2]<.93:
                # Edge moss grows in sheltered bands; never repeat a pattern per triangle.
                for k in range(len(polygon)):
                    u,v=polygon[k-1],polygon[k]
                    if sin(k*3+cen[0]*11)<.32 or np.linalg.norm(u-v)<.43:continue
                    for i in range(7):
                        s=i*.094+.05
                        a1=u*(1-s)+v*s
                        a2=u*(1-s-.102)+v*(s+.102)
                        lift=normal*.005
                        width=.065+.046*sin(13*s+cen[1])
                        end=.067+.046*sin(13*s+1.1+cen[1])
                        m.face([a1+lift,a2+lift,a2*(1-end)+cen*end+lift,a1*(1-width)+cen*width+lift],tint((77,101,86),.99+.09*sin(i)))
            if abs(normal[2])<.95:
                lift=normal*.003
                p=polygon[0]*.93+cen*.07
                q=cen*.76+polygon[1]*.24
                r=polygon[len(polygon)//2]*.88+cen*.12
                if np.linalg.norm(q-p)>.19:
                    mid=p*.37+q*.43+cen*.2
                    strip=[p,p*.55+mid*.45,mid,q*.66+mid*.34,q]
                    for i in range(4):
                        side=unit(np.cross(normal,strip[i+1]-strip[i]))
                        draw([strip[i]+lift,strip[i+1]+lift,strip[i+1]+side*.006+lift,strip[i]+side*.004+lift],tint(base,.81))
        # Small clustered shards at the foot, inside the existing rock bounds.
        for k in range(12):
            t=U(.18,pi-.18)
            s=U(.055,.137)
            ctr=center+V((radius[0]-s)*cos(t),(radius[1]-s)*sin(t),-center[2])
            if abs(ctr[0]-ctr[1]-2.1)<.24:continue
            m.tube(ctr-Z*.024,ctr+Z*s*.68,s,s*.6,(90,113,135),6)
    # Pebble trails thin out along the travel line. Height stays below two centimetres.
    for k in range(78):
        theta=U(0,tau)
        r=U(3.65,5.83)
        if abs(r*cos(theta))<1.69:continue
        for _ in range(R.randint(2,8)):
            ctr=V(r*cos(theta)+U(-.18,.18),r*sin(theta)+U(-.16,.16),-.002)
            s=U(.006,.044)
            m.tube(ctr,ctr+Z*s*.45,s,s*.51,R.choice([(116,133,141),(127,139,149),(111,119,134)]),5)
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
    m=Mesh('Camphor','Bark')
    l=Mesh('Canopy','Crown')
    grass=Mesh('Verge')
    sprays=Mesh('LeafSprays','Spray')
    foliage=random.Random(7781)
    # Paint the crown from lower shadow to silver-blue upper edge. No backface flashes.
    def leaves(p,s,n,shade):
        shade=min(shade,1.14)
        base=V(28,64,91)*(.84+.16*shade)
        if p[2]<1.1:base=V(23,54,70)
        def tuft(q,r,hue):
            # Three irregular horizontal rings form one soft, flattened branch end.
            count=7
            start=U(-pi,pi)
            shape=[U(.74,1.17) for _ in range(count)]
            rows=[]
            for z,width in [(-.43,.61),(-.08,1),(.28,.58)]:
                row=[]
                for k in range(count):
                    a=start+tau*k/count+.23*z
                    v=V(cos(a)*width*shape[k],sin(a)*width*shape[k],z+U(-.085,.085))
                    row.append(q+v*r)
                rows.append(row)
            for k in range(count):
                a=rows[0][k-1]; b=rows[0][k]
                l.face([a,q-Z*.52*r,b],tint(hue,.68))
                for i in (0,1):
                    a,b,c,d=rows[i][k-1],rows[i][k],rows[i+1][k],rows[i+1][k-1]
                    factor=1+.105*sin(k*tau/count+start)
                    l.face([a,b,c,d],tint(hue,(.82+i*.25)*factor))
                    l.col[-4:]=[tint(hue,t*factor) for t in [.69+i*.25,.69+i*.25,.94+i*.25,.94+i*.25]]
                a,b=rows[2][k-1],rows[2][k]
                l.face([a,b,q+Z*.45*r],tint(hue,1.26))
            for _ in range(7):
                # Small pointed leaves lie across the contour instead of floating off the bough.
                a=U(-pi,pi); h=U(-.18,.32)
                v=V(cos(a),sin(a),U(-.49,.25))
                start=q+r*V(.68*cos(a),.68*sin(a),h)
                d=v*r*U(.39,.65)
                w=V(-d[1],d[0],r*.14)*.19
                l.face([start,start+d*.5+w,start+d,start+d*.48-w],tint(hue,1.18+h+U(-.14,.14)))
        # Sprays share a painted cutout. Tilt in different planes, never track the camera.
        for k in range(8):
            a=k*tau/8+foliage.uniform(-.17,.17)
            v=V(cos(a),sin(a),foliage.uniform(-.31,.62))
            w=V(-v[1],v[0],foliage.uniform(-.72,.72))
            q=p+v*s*.19+Z*s*foliage.uniform(-.16,.19)
            tip=q+v*s*foliage.uniform(.66,1.03)
            wing=w*.49*s
            sprays.face([q-wing,q+wing,tip+wing,tip-wing],tint(white,foliage.uniform(.66,.98)),[(0,1),(1,1),(1,0),(0,0)])
        tuft(p,s*.85,base*U(.83,1.04))
        for k in range(2 if n<60 else 3):
            angle=U(-pi,pi)
            off=V(cos(angle)*.57,sin(angle)*.57,U(-.23,.34))
            tuft(p+off*s,s*U(.39,.63),base*U(.96,1.28))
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
    for i in range(20):
        leaves(V(U(-5.65,-1.7),U(-6.1,-3.7),U(3.55,4.6)),U(.4,.87),108,U(.79,1.14))
    # The west grove sits behind the R2 punching silhouette. Offset depths and
    # stagger the lower forks so the horizon is never framed by a pole fence.
    def grove(p,scale,phase):
        def stem(nodes,radii,faces=8):
            last=None
            for j,(v,r) in enumerate(zip(nodes,radii)):
                edge=ring(v,r,faces,Z,phase+j*.07)
                if last:m.bridge(last,edge,(72,78,97),j*.21,(j+1)*.21,.07)
                last=edge
        a=V(cos(phase),sin(phase),0)
        b=V(-a[1],a[0],0)
        chain=[p+scale*(Z*z+a*x+b*y) for x,y,z in [(0,0,-2),(.13,.08,-.4),(.44,-.13,.85),(.62,.1,1.63),(.34,.05,2.24),(.46,-.06,2.9),(.84,-.11,3.82)]]
        stem(chain,[scale*k for k in [.87,.67,.53,.48,.39,.29,.134]])
        leaves(chain[-1],1.46*scale,51,.91)
        for k in range(6):
            u=phase+2.4*k
            direction=V(cos(u),sin(u),0)
            q=chain[2+k//2]
            start=q+scale*(direction*.63+Z*.56)
            fork=q+scale*(direction*1.61+Z*U(.7,1.3))
            end=fork+scale*(direction*U(.34,.9)+Z*U(.3,.85))
            for h,(v,w) in enumerate(zip([q,start,fork],[start,fork,end])):
                m.tube(v,w,scale*(.24-.062*h),scale*(.19-.068*h),(77,80,97),7,True)
            leaves(end,scale*U(.88,1.53),48,.83)
            side=V(-direction[1],direction[0],0)
            tip=fork+scale*(.65*side+.67*Z+.36*direction)
            m.tube(fork,tip,.086*scale,.047*scale,(78,82,98),6)
            leaves(tip,.85*scale,49,.96)
    for j in range(18):
        t=j*tau/18+.087*sin(j*5)
        if sin(t)<-.49 or abs(cos(t))<.26:continue
        r=U(13.7,19)
        grove(V(cos(t)*r,sin(t)*r,U(-1.4,-.34)),U(.95,1.39),t+U(.31,1.5))
    for x,y,z,size,rot in [(-11.9,-3.13,-.58,1.16,2.4),(-14.8,-7.54,-1.1,1.37,1.04),(-15.31,3.11,-.36,1.27,-.37)]:
        grove(V(x,y,z),size,rot)
    # Keep distant limbs and leaf islands away from the camera orbit.
    for j in range(47):
        t=j*tau/47
        r=U(9.1,11)
        a=V(cos(t)*r,sin(t)*r,U(-1.9,-.91))
        for k in range(3):
            b=a+V(U(-.85,.85),U(-.85,.85),U(.5,1.5))
            if sin(t)<-.4:b[2]-=.39 if cos(t)>.39 else .16
            m.tube(a-Z,b,.098,.031,(54,68,83),6,False)
            leaves(b,U(.52,.85),42,U(.42,.86))
    for i in range(728):
        t=U(0,tau);r=U(5.44,6.9)
        p=V(cos(t)*r,sin(t)*r,-.009 if r<6 else -.13)
        s=U(.046,.23) if r<6 else U(.17,.46)
        for j in range(13):
            a=U(0,tau)
            v=V(cos(a),sin(a),0)*s*U(.35,.99)
            w=V(-v[1],v[0],0)*.11
            q=p+v*.4+Z*s*.7
            col=tint(R.choice([(72,104,83),(53,93,95),(82,116,108)]),U(.78,1.15))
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
    # Grass clumps along rock footings; retain GD-06 walking and pull lane.
    for cx,cy,rx,ry in [(-2.65,-3.30,.93,.69),(-.60,-4.30,1.12,.87),(2.45,-3.8,1.01,.95)]:
        for _ in range(54):
            t=U(0,pi)
            pos=V(cx+rx*cos(t)+U(-.19,.19),cy+ry*sin(t)+U(-.15,.18),-.015)
            if pos[1]>-2.53:continue
            for j in range(9):
                a=j*tau/9
                v=V(cos(a),sin(a),0)*U(.052,.196)
                w=V(-v[1],v[0],0)*.094
                q=pos+v*.25+Z*U(.054,.147)
                grass.face([pos-w,pos+w,q+w,q-w],(54,82,68))
                grass.face([q-w,q+w,q+v+Z*U(-.02,.07)],(112,142,95))
    for k in range(157):
        t=U(0,tau)
        rad=U(3.4,5.83)
        center=V(rad*cos(t),rad*sin(t),.002)
        if abs(center[0])<1.67:continue
        d=V(cos(k),sin(k),.04)*U(.024,.055)
        w=V(-d[1],d[0],.006)*.38
        grass.face([center-d,center+w,center+d,center-w],tint((134,133,78),U(.8,1.08)))
    # Keep branches, crown and fringe welded through the rear camera sweep.
    # The upper silhouette, trunk foot and distant groves stay in place.
    for part in (m,l,sprays):
        xyz=np.array(part.pts)
        x,y,z=xyz.T
        def ramp(t):
            t=np.clip(t,0,1)
            return t*t*(3-2*t)
        weight=ramp((x+5.3)/1.5)*ramp((-y-2.35)/1.45+(x+3.8)/1.6)*ramp((2.6-x)/1.4)*ramp((-y-.25)/1.2)*ramp((y+7.4)/1.6)
        z+=weight*np.interp(z,[1.35,2.15,3.5,4.6,5.25],[0,2.01,1.02,.28,0])
        part.pts=list(xyz)
    # Choose a non-degenerate UV plane per face.
    for tri in np.array(l.ids).reshape(-1,3):
        pts=np.array([l.pts[i] for i in tri])
        k=np.abs(np.cross(pts[1]-pts[0],pts[2]-pts[0])).argmax()
        for i in tri:l.uv[i]=(l.pts[i][(k+1)%3]*.55,-l.pts[i][(k+2)%3]*.55)
    for part in [m,l,grass,sprays]:part.write()
    # Eight dim olive leaves beside the two tree lines. WPO amplitude is in cm.
    wind=Mesh('Breeze','Breeze')
    for i,(x,y,z) in enumerate([(-5.1,-5.6,2.1),(-6.6,-1.3,1.68),(-6.8,.73,2.32),
                                 (-6.88,-2.6,1.02),(-7.1,3.36,1.44),(6.94,-2.1,1.13),
                                 (6.83,2.2,2.24),(7.82,-.7,1.93)]):
        q=V(x,y,z)
        d=V(.055*cos(i*1.51),.055*sin(i*1.51),.027*sin(i*3+1))
        v=V(-d[1]*.31,d[0]*.31,.012)
        wind.face([q-d,q+v,q+d,q-v],(85,115,91),[(i*.137,0)]*4)
    wind.write()
def village():
    m=Mesh('Courtyard')
    g=Mesh('Lanterns','Glow')
    for x,y,z,n in [(14,-21,-5,2),(19,-23,-4,2),(12,-18,-6,1),(17,-17,-5.4,1),(24,-24,-5,3),(-15,-24,-6,1)]:
        x=x*1.3-.94
        y=y*1.42-2.5
        z-=2.69
        x-=2.22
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
        return V(16.78+u*15,-32+v*12,-10.4-4.7*(u*u+v*v)+.47*cos(u*11)+.36*cos(v*12))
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
