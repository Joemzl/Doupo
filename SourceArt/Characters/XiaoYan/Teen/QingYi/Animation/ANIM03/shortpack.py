"""Contact sheets retain pixel aspect. Default and optional close view cropped for legibility."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import json,subprocess,sys
tmp=Path('Saved/Anim03')
here=Path(__file__).resolve().parent
data=json.loads((here/'short.json').read_text())
def font(size):return ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
for v,title in [('side','STRIKING SIDE'),('player','GD-06  /  SHOULDER'),('near','CL-12  /  CLOSE VIEW')]:
    img=Image.new('RGB',(1592,1984),'#122333')
    pen=ImageDraw.Draw(img)
    pen.text((23,22),'QY_01    /    '+title+'    /    UE01',font=font(27),fill='#f9d394')
    for col,label in enumerate(['01    L     220 ms','02    R     200 ms','03    L     320 ms']):
        pen.text((25+col*524,75),label,font=font(24),fill='white')
    for row,d in enumerate((66,82,95,108,112)):
        for i in (1,2,3):
            x,y=16+524*(i-1),116+372*row
            r=next(a for a in data['cases'] if a['i']==i and a['d']==d)
            with Image.open(tmp/f'short_{i}_{d}_{v}.png') as pic:
                box={'side':(0,15,720,465),'player':(396,346,908,666),'near':(288,196,864,556)}[v]
                img.paste(pic.crop(box).resize((512,320),Image.Resampling.LANCZOS),(x,y))
            pen.text((x+4,y+326),f"{d} cm      gap {r['gap']:.2f} cm      elbow {r['stats'][0]:.1f}°",font=font(21),fill='#d7eaff')
    img.save(here/f'Short_{v}.jpg',quality=95)
if '--combo' in sys.argv:
    frames=[]
    for j in range(56):
        im=Image.new('RGB',(1248,480),'#122333')
        for x,v in [(0,'side'),(728,'near')]:
            with Image.open(tmp/f'short_combo{j}_{v}.png') as pic:
                im.paste(pic.crop((78,60,598,540)) if x else pic,(x,0))
        frames.append(im.tobytes())
    with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1248x480','-r','30','-i','-','-an','-c:v','libx264','-threads','4','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Short66.mp4')],stdin=subprocess.PIPE) as proc:
        for speed in (1,1,3):
            for frame in [frames[0]]*10+[b for b in frames for _ in range(speed)]+[frames[-1]]*10:proc.stdin.write(frame)
        proc.stdin.close()
        assert proc.wait()==0
