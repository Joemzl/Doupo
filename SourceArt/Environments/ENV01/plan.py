from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json,math
out=Path(__file__).resolve().parents[3]/'Handoff'/'ENV01'
data=json.loads((out/'scene.json').read_text())
ue=json.loads((out/'ue.json').read_text())
img=Image.new('RGB',(1440,1100),'#f4f2ea')
d=ImageDraw.Draw(img)
ink='#162f39'
teal='#14776f'
red='#ac481f'
def label(x,y,t,size=24,c=ink,a='lm'):
    d.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=c,anchor=a)
def pt(x,y):return (450+60*x,414+60*y)
def circle(x,y,r,c,line=None):
    d.ellipse((*pt(x-r,y-r),*pt(x+r,y+r)),fill=c,outline=line,width=3)
circle(0,0,6,'#ebdcc4',ink)
for i in range(-6,7):
    h=math.sqrt(36-i*i)
    d.line([pt(i,-h),pt(i,h)],'#d3c6b1')
    d.line([pt(-h,i),pt(h,i)],'#d3c6b1')
d.rectangle((*pt(-1.5,-2.5),*pt(1.5,4.5)),outline=teal,width=3)
def hull(ps):
    res=[]
    for p in ps:
        while len(res)>1:
            a,b=res[-2:]
            if (b[0]-a[0])*(p[1]-a[1])>(b[1]-a[1])*(p[0]-a[0]):break
            res.pop()
        res.append(p)
    return res[:-1]
for m in data['meshes']:
    lo,hi=m['bounds']
    bounds=[v*100 for v in [lo[0],-hi[1],lo[2],hi[0],-lo[1],hi[2]]]
    match=[a for a in ue['assets'] if a.get('tri')==m['tri'] and max(abs(u-v) for u,v in zip(bounds,a['min_cm']+a['max_cm']))<.01]
    assert len(match)==1
    if 'Stone' in m['name']:
        assert hi[1]>2.5 and lo[1]>2.5
        ps=sorted(set(pt(x,-y) for x,y in m['xy']))
        d.polygon(hull(ps)+hull(ps[::-1]),'#546875')
        label(*pt((lo[0]+hi[0])/2,-(lo[1]+hi[1])/2),m['name'][-1],22,'white','mm')
for view,(eye,aim,f) in data['views'].items():
    if view=='B':continue
    x,y=eye[0],-eye[1]
    a=math.atan2(-aim[1]-y,aim[0]-x)
    for theta in [a-math.radians(f/2),a+math.radians(f/2)]:
        d.line([pt(x,y),pt(x+1.3*math.cos(theta),y+1.3*math.sin(theta))],ink,3)
    circle(x,y,.13,ink)
    u,v=pt(x,y)
    label(u,v+28,'A / B' if view=='A' else view,22,ink,'mm')
d.line([pt(0,-2),pt(0,1.3)],red,4)
d.polygon([pt(-.16,.72),pt(0,1.03),pt(.16,.72)],red)
for y,r,n,c in [(-2,.26,'T',red),(1.3,.26,'T′',red),(3.5,.4,'P',teal)]:
    circle(0,y,r,c if y!=1.3 else None,c)
    label(487,414+60*y,n,23,c)
label(450,24,'−Y',20,ink,'mm')
label(830,414,'+X',20)
label(90,940,'1 m',20)
d.line([(90,970),(150,970)],ink,5)
label(920,90,'ENV–01    /    M1     •     GD–06   v0.1',21,teal)
label(920,165,'萧家后山   /   试摆',42)
for i,t in enumerate(['UE 厘米    ·    每格 100    ·    顶面 Z = 0','圆场 Ø 1200    /    首轮待测','P     出生         (0, 350)','T     靶初始      (0, −200)','T′    拉近后      (0, 130)','绿框    300 × 700 净空','L   C   R    原岩石俯投影','A / B    出生与拉近共用机位','C          眺望缺口','D          侧视检查','+Y 至 1000 留空给镜头','T 与 T′ 是同一木桩的两个位置']):
    label(920,250+i*64,t,22,teal if i in [2,5] else red if i in [3,4] else ink)
img.save(out/'Plan.png')
print('5/5 meshes match to 0.01 cm, rock bounds clear')
