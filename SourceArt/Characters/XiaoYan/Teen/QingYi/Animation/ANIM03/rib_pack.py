"""Top C and bottom C2. Release then Pull, two real-time passes and quarter speed."""
from PIL import Image
from pathlib import Path
import subprocess
tmp=Path('Saved/Anim03')
here=Path(__file__).resolve().parent
strip=Image.new('RGB',(4*448,2*336),'#142331')
with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1156x796','-r','60','-i','-','-an','-c:v','libx264','-threads','4','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Rib.mp4')],stdin=subprocess.PIPE) as p:
    for event in ('release','pull'):
        frames=[]
        for i in range(31):
            im=Image.new('RGB',(1156,796),'#142331')
            for row,tag in enumerate(('Prev','')):
                for col,view in enumerate(('side','player')):
                    source=event if i>=17 else 'release'
                    with Image.open(tmp/f'rib_{tag}_{source}_{view}_{i:02}.png') as pic:
                        im.paste(pic,(580*col,400*row))
                        if not col and event=='release' and 15<=i<=18:
                            strip.paste(pic.crop((65,48,509,380)),(448*(i-15),336*row))
            frames.append(im.tobytes())
        for speed in (1,1,4):
            for frame in [frames[0]]*18+[v for v in frames for _ in range(speed)]+[frames[-1]]*18:
                p.stdin.write(frame)
    p.stdin.close()
    assert p.wait()==0
strip.save(here/'Rib.jpg',quality=96)
