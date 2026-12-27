"""Read local CL-12 Wear2 only. Extract zero-based, native resolution hip crops."""
import re,sys,math,hashlib,csv
from pathlib import Path
import cv2,numpy as np
movie,log,out=map(Path,sys.argv[-3:])
assert hashlib.sha256(movie.read_bytes()).hexdigest()=='30e9e708205f9d5f3236d516568e5f509dce0febc5419c9f7d59e9608c14c3b0'
assert hashlib.sha256(log.read_bytes()).hexdigest()=='594d74ad4e8bdc36e96bcf738eceefe4aa928dbc3c5ad6a68f94b18284735fc3'
out.mkdir(exist_ok=False)
text=log.read_text(encoding='utf-8-sig',errors='replace')
def table(name):
    return {int(i):s for i,s in re.findall('M1'+name+r' frame=(\d+) (.*)',text)}
samples,bones,projections=map(table,['Sample','Bones','Projection'])
assert len(samples)==len(bones)==len(projections)==960
def field(s,k):
    return re.search(r'\b'+k+'=(\\S+)',s)[1]
def point(s,k):
    q=re.search(r'\b'+k+r'=\((.*?)\)',s)[1]
    return np.array(list(map(float,re.findall(r'-?\d+(?:\.\d+)?',q))))
def project(s,p,b):
    yaw,pitch=np.radians([float(field(s,k)) for k in ('yaw','pitch')])
    x,y=math.cos(yaw),math.sin(yaw)
    a,h=math.cos(pitch),math.sin(pitch)
    d=b-point(s,'eye')
    z=d@[a*x,a*y,h]
    f=640/math.tan(math.radians(float(field(p,'horizontal'))/2))
    return round(640+f*(d@[-y,x,0])/z),round(360-f*(d@[-h*x,-h*y,a])/z)
cap=cv2.VideoCapture(str(movie))
assert cap.get(cv2.CAP_PROP_FPS)==30
rows=[]
tiles=[]
def grid(path,imgs,n):
    assert len(imgs)%n==0
    cv2.imwrite(str(path),np.vstack([np.hstack(imgs[i:i+n]) for i in range(0,len(imgs),n)]))
for i in range(960):
    ok,im=cap.read()
    assert ok and im.shape==(720,1280,3)
    s,b,p=samples[i],bones[i],projections[i]
    x,y=project(s,p,point(b,'hip'))
    assert int(field(s,'round'))==i//60+1
    rows.append([i,i//60+1,field(s,'action'),field(s,'air'),field(s,'input'),x,y,point(s,'axis').tolist()])
    tile=im[y-138:y+142,x-146:x+146].copy()
    assert tile.shape==(280,292,3),(i,x,y)
    tiles.append(tile)
assert not cap.read()[0]
with (out/'frames.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['frame','round','action','air','input','x','y','axis'])
    w.writerows(rows)
def sheet(name,ids,n,scale=1):
    imgs=[]
    for i in ids:
        a=tiles[i].copy()
        if scale!=1:a=cv2.resize(a,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
        cv2.putText(a,str(i),(2,14),0,.45,(255,255,255),1,16)
        imgs.append(a)
    grid(out/name,imgs,n)
for j in range(4):sheet('Index%d.jpg'%j,[k*60+i for k in range(4*j,4*j+4) for i in range(6,30,2)],6,.60)

for name,ids,n in [
    ('Run',list(range(65,85)),4),
    ('RunStop',list(range(84,96)),4),
    ('Side',list(range(11,31)),4),
    ('Dodge',list(range(492,504)),4),
    ('Moves',[136,137,138,139,194,195,196,197,315,375,436,558,615,677,678,679,740,792,804,815,817,825,849,874,879,882,916,920],4)
]:
    sheet(name+'.png',ids,n)

sheet('Slit.png',range(673,685),4)
sheet('Late.png',[*range(810,834,2),*range(864,888,2),*range(918,942,2)],6,.75)
sheet('Priority.png',[26,27,28,29,71,72,73,74,79,80,81,82,676,677,678,679,496,497,498,499],4)
