"""Offline review only. Wear3 original vs the additive UE layer. No audio or uploads."""
from pathlib import Path
import argparse
import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[4]
out=root/'Handoff/VFX03/B4'
ap=argparse.ArgumentParser()
ap.add_argument('wear3', type=Path)
args=ap.parse_args()
ids={'Player':'0ed70bfcb6a044b587be92b45328d706','Flank':'118bc174c118476db92630ba06538e74'}
fonts=[ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size) for size in (28,21,17)]
reels={}
passes={}
for k,token in ids.items():
    reels[k]={}
    with av.open(str(args.wear3/('MotionMovie-30-'+token+'.mp4'))) as vid:
        for i,f in enumerate(vid.decode(video=0)):
            assert f.pts*f.time_base*30==i
            if 840<=i<900: reels[k][i]=f.to_image()
        assert i==959
    for j in range(3):
        layer=Image.open(out/'UE'/f'{k}_Layer{j}.png').convert('RGB')
        rgb=np.asarray(layer)
        # Any non-black pixel far from the wrist invalidates a black-only pass.
        yy,xx=np.nonzero(rgb.max(axis=2)>8)
        assert len(xx)>0 and xx.min()>515 and xx.max()<724 and yy.min()>290 and yy.max()<393
        passes[k,j+869]=rgb
        print(k,j,len(xx),xx.min(),xx.max(),yy.min(),yy.max())
def drawframe(i,caption,close):
    canvas=Image.new('RGB',(1280,720),'#0b1522')
    pen=ImageDraw.Draw(canvas)
    gold='#f8cf86'
    light='#eef4fa'
    pen.text((26,12),'八极崩   /   出力对照',font=fonts[0],fill=light)
    pen.text((1252,20),f'Wear3     ·     30 Hz     /     {caption}     /     f{i}',anchor='ra',font=fonts[1],fill=gold)
    pen.text((27,62),'A     原片',font=fonts[1],fill=light)
    pen.text((651,62),'B     UE 独立气痕叠加预览',font=fonts[1],fill=gold)
    for j,(k,title) in enumerate([('Player','越肩'),('Flank','侧视')]):
        img=reels[k][i]
        cx,cy=[(605,358),(669,336)][j] if close else [(579,382),(640,358)][j]
        w,h=(308,138) if close else (616,276)
        box=(cx-w//2,cy-h//2,cx+w//2,cy+h//2)
        a=img.crop(box)
        if (k,i) in passes:
            data=passes[k,i][box[1]:box[3],box[0]:box[2]]
            # Approximate screen blend for review. No replacement of scene lighting or depth.
            b=Image.fromarray(255-(((255.-np.asarray(a))*(255.-data)/255.).round()).astype(np.uint8))
        else:
            b=a
        for n,tile in enumerate([a,b]):
            x,y=20+n*624,101+j*283
            canvas.paste(tile.resize((616,276),Image.Resampling.LANCZOS),(x,y))
            pen.rectangle((x,y,x+64,y+30),fill='#142839')
            pen.text((x+12,y+3),title,font=fonts[2],fill=light)
    pen.text((24,678),'八极崩命中   f869     ·     新增气痕   f869–871     ·     爆点与地波沿用原片',font=fonts[2],fill=light)
    pen.text((1254,678),'独立合成分镜   /   待客户端同版实拍',anchor='ra',font=fonts[2],fill=gold)
    return canvas

with av.open(str(out/'B4.mp4'),'w') as mov:
    s=mov.add_stream('libx264',rate=30)
    s.width,s.height,s.pix_fmt=1280,720,'yuv420p'
    s.options={'crf':'14','preset':'fast'}
    for seq,repeat,title,close in [(range(840,900),1,'原速',False),(range(861,881),5,'1/5 速',False),
                                    (range(867,875),10,'1/10 速 · 局部',True),([869],45,'首帧 · 局部',True),
                                    (range(840,900),1,'原速',False)]:
        for i in seq:
            page=drawframe(i,title,close)
            if i==869 and title.startswith('首帧'): page.save(out/'Compare.png')
            for _ in range(repeat):
                for pkt in s.encode(av.VideoFrame.from_image(page)):mov.mux(pkt)
    for pkt in s.encode():mov.mux(pkt)
with av.open(str(out/'B4.mp4')) as v:
    assert sum(1 for f in v.decode(video=0))==345 and not v.streams.audio
