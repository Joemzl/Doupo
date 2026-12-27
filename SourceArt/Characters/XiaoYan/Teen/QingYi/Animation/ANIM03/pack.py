"""Pack CPU review at 60 Hz with an unlabeled first pass. Requires Pillow, FFmpeg."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess
here=Path(__file__).resolve().parent
tmp=Path('Saved/Anim03')
font=lambda sz:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz)
title,small,mono=font(25),font(18),ImageFont.truetype('C:/Windows/Fonts/consola.ttf',20)
bg='#101b27'
cream='#f3efe2'
teal='#7fdfcf'
amber='#f0bd68'
def pic(k,view,i):
    with Image.open(tmp/f'{k}_{view}_{i:03}.png') as im:
        assert im.size==(704,486)
        return im.convert('RGB')
def page(k,i,name,rate,blind=False,reference=False):
    im=Image.new('RGB',(1412,620),bg)
    draw=ImageDraw.Draw(im)
    draw.text((25,16),'ANIM 03    /    '+name,font=title,fill=cream)
    draw.text((1384,20),f'{rate}    |    {i/60:.3f} s',font=mono,anchor='ra',fill=amber)
    for j,v in enumerate(('side','player')):
        x=j*708
        im.paste(pic('RefDodge' if j==0 and reference else k,'side' if reference else v,i),(x,66))
        label=('原型共用姿态' if not j else '独立后撤') if reference else ('侧视' if not j else '越肩')
        draw.text((x+25,572),label,font=small,fill=teal)
    draw.text((1384,572),'萧炎 · 少年期 · 青衣    /    TA10 v01    /    试验网格 v04',font=small,fill=cream,anchor='ra')
    if not blind and k.startswith('Dodge'):
        text='压低' if i<2 else '蹬离' if i<4 else '腾移' if i<14 else '落脚制动' if i<17 else '回稳'
        draw.text((235,572),text,font=small,fill=amber)
    return im
def video():
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1412x620','-r','60','-i','-','-an','-c:v','libx264','-threads','4','-crf','16','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Review.mp4')]
    n=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        def section(k,count,name,rate=1,blind=False,reference=False):
            nonlocal n
            print(n,name,k)
            for i in range(count):
                data=page(k,i,name,'1x' if rate==1 else '1/4x',blind,reference).tobytes()
                for _ in range(rate+int(i==0)*16+int(i==count-1)*15):
                    proc.stdin.write(data)
                    n+=1
        for j,k in enumerate(('DodgeLeft','DodgeBack','Dodge','DodgeRight')):
            section(k,24,'方向盲看    0'+str(j+1),blind=True)
        for rate in (1,4):
            section('DodgeBack',24,'后撤    /    同轨迹对照',rate,reference=True)
            section('DodgeBack',24,'后撤    /    4.50 m    ·    0.28 s',rate)
        for k,count,name in [('Jump',46,'原地起跳与承重'),('AirPunch1',51,'下降段直拳'),('AirPull',51,'空中吸掌'),('AirBurst',61,'空中八极崩'),('Sprint',43,'前跑起停')]:
            section(k,count,name)
            if k in ('Jump','AirPunch1','Sprint'):section(k,count,name,4)
        proc.stdin.close()
        assert proc.wait()==0
    print(n,'frames')
def sheet():
    im=Image.new('RGB',(1416,1126),bg)
    d=ImageDraw.Draw(im)
    d.text((16,15),'萧炎 · 少年期 · 青衣    /    ANIM 03     动作核帧',font=title,fill=cream)
    for j,(k,v,frames) in enumerate([('DodgeBack','side',[0,2,8,14,15]),('DodgeBack','player',[0,2,8,14,15]),('Jump','side',[0,5,16,33,36]),('AirPunch1','player',[16,21,26,30,34]),('Sprint','side',[0,4,12,30,36])]):
        for col,i in enumerate(frames):
            x=6+282*col
            y=63+j*212
            im.paste(pic(k,v,i).resize((277,191),Image.Resampling.LANCZOS),(x,y))
            d.text((x+5,y+1),f'{i/60:.3f}',font=mono,fill=cream)
    im.save(here/'Frames.jpg',quality=94)
if __name__=='__main__':
    sheet()
    video()
