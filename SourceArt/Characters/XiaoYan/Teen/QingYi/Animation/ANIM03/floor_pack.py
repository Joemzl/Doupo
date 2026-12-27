from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess
tmp=Path('Saved/Anim03')
here=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
pairs=[('JumpA','JumpB',46,'起跳初稿','蹬伸修订'),('Run','RunBack',40,'前跑','后退'),('RunLeft','RunRight',40,'左移','右移'),('Punch','Pair',48,'三拳','吸掌接崩')]
def frame(k,i):
    return Image.open(tmp/f'floor_{k}_{i:02}.png').convert('RGB')
def page(a,b,i,first,second,rate):
    img=Image.new('RGB',(1204,570),'#10202d')
    draw=ImageDraw.Draw(img)
    for j,(name,label) in enumerate(((a,first),(b,second))):
        if name=='JumpA' and i>=8:name='JumpB'
        img.paste(frame(name,min(39,i) if name=='Pair' else i),(602*j,66))
        draw.text((24+j*602,16),label+'     /     '+('原速' if rate==1 else '四分之一速'),font=font,fill='#f3daa9')
    return img
with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1204x570','-r','60','-i','-','-an','-c:v','libx264','-threads','4','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Ground.mp4')],stdin=subprocess.PIPE) as p:
    for a,b,count,first,second in pairs:
        for rate in ([1,4] if a=='JumpA' else [1]):
            for i in range(count):
                data=page(a,b,i,first,second,rate).tobytes()
                for _ in range(rate*(1 if a=='JumpA' else 2)+18*int(i==0)+12*int(i==count-1)):p.stdin.write(data)
    p.stdin.close()
    assert p.wait()==0
sheet=Image.new('RGB',(1440,612),'#122031')
for j,k in enumerate(('JumpA','JumpB')):
    for col,i in enumerate((0,1,2,3,5,7)):
        im=frame(k,i).crop((125,90,485,495)).resize((238,269))
        sheet.paste(im,(240*col,j*306+36))
        ImageDraw.Draw(sheet).text((240*col+7,j*306),k+f'   {i/60:.3f} s',font=font,fill='#f3daa9')
sheet.save(here/'Impulse.jpg',quality=95)
