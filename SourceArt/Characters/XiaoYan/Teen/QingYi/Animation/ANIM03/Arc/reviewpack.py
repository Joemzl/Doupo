from pathlib import Path
import subprocess
from PIL import Image,ImageDraw,ImageFont
tmp=Path('Saved/Anim03/Arc')
out=Path(__file__).resolve().parent
cases=[('DodgeBack',30,'Release'),('Jump',46,'Jump / land'),('wall',30,'210 cm static stop'),('hard',31,'133 ms surprise / pull'),('stationary',28,'No clearance'),('DodgePull',35,'280 ms pull')]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
def pair(k,n,label):
    page=Image.new('RGB',(1376,960),'#12202d')
    draw=ImageDraw.Draw(page)
    for j,ver in enumerate(['REF','C3']):
        page.paste(Image.open(tmp/f'{k}_{j}_{n:03}.png'),(0,480*j+32))
        draw.text((14,480*j+5),f'{ver}     {label}      /     Side',font=font,fill='#81eac8' if j else '#ecf5fa')
        draw.text((704,480*j+5),f'Player     /     +{1000*n/60:05.1f} ms',font=font,fill='#ecf5fa')
    return page
proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1376x960','-framerate','60','-i','-','-an','-vcodec','libx264','-threads','4','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'Review60.mp4')],stdin=subprocess.PIPE)
for k,count,label in cases:
    for j in range(2):
        for n in range(count):
            page=pair(k,n,label)
            if k=='DodgeBack' and n==10 and not j:page.save(out/'Peak.jpg',quality=93)
            proc.stdin.write(page.tobytes())
        for _ in range(9):proc.stdin.write(page.tobytes())
proc.stdin.close()
assert proc.wait()==0
