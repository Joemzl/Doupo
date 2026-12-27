"""No title cards or labels. Top B, bottom C. Three identical real-time passes."""
from PIL import Image
from pathlib import Path
import subprocess
tmp=Path('Saved/Anim03')
here=Path(__file__).resolve().parent
frames=[]
for i in range(30):
    im=Image.new('RGB',(1156,796),'#142331')
    for row,tag in enumerate(('Orig','C')):
        for col,view in enumerate(('side','player')):
            with Image.open(tmp/f'guard_{tag}_{view}_{i:02}.png') as pic:
                im.paste(pic,(580*col,400*row))
    frames.append(im.tobytes())
    if i==8:im.save(here/'Guard.jpg',quality=96)
with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1156x796','-r','60','-i','-','-an','-c:v','libx264','-threads','4','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Guard.mp4')],stdin=subprocess.PIPE) as p:
    for _ in range(3):
        for frame in [frames[0]]*18+frames+[frames[-1]]*18:p.stdin.write(frame)
    p.stdin.close()
    assert p.wait()==0
