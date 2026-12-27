"""Lossless frame input, no key labels. Preserve first random order on reruns."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from random import SystemRandom
import json,subprocess
here=Path(__file__).resolve().parent
tmp=Path('Saved/Anim03')
answer=here/'Order.json'
def randomize():
    seq=['B','DodgeBack']
    ref=['Dodge','DodgeLeft','DodgeRight']
    for x in (seq,ref):SystemRandom().shuffle(x)
    return seq+ref
order=json.loads(answer.read_text()) if answer.exists() else randomize()
answer.write_text(json.dumps(order)+'\n')
def frame(name,i,tag):
    im=Image.new('RGB',(1152,804),'#122031')
    for view,x,y in [('world',0,45),('player',0,408),('close',576,408)]:
        with Image.open(tmp/f'blind_{name}_{view}_{i:02}.png') as f:im.paste(f,(x,y))
    ImageDraw.Draw(im).text((16,6),'QY    /    '+tag,fill='#f8d694',font=font)
    return im
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',26)
with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1152x804','-r','60','-i','-','-an','-c:v','libx264','-threads','4','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Blind.mp4')],stdin=subprocess.PIPE) as p:
    for rate,sequence in [(1,[0,1,0,1,2,3,4]),(4,[0,1])]:
        for j in sequence:
            for i in range(30):
                data=frame(order[j],i,f'{j+1:02}    /    '+('1x' if rate==1 else '0.25x')).tobytes()
                for _ in range(rate+int(i==0)*21+int(i==29)*21):p.stdin.write(data)
    p.stdin.close()
    assert p.wait()==0
sheet=Image.new('RGB',(1432,1600),'#122031')
for y,tag in enumerate(('DodgeBack','B')):
    for x,i in enumerate((2,8,12,14,16,20,24,28)):
        p=Image.open(tmp/f'blind_{tag}_close_{i:02}.png')
        cell=p.crop((116,0,470,396)).resize((354,396))
        ImageDraw.Draw(cell).text((6,4),('A' if y==0 else 'B')+f'  {i/60:.3f}',font=font,fill='white')
        sheet.paste(cell,((x%4)*358,(x//4)*400+y*800))
sheet.save(here/'AB.jpg',quality=93)
