"""FitA evidence only. Every numbered file is one source frame at 24 Hz."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import csv,json,subprocess,math
tmp=Path('Saved/Anim03/FitA')
here=Path(__file__).resolve().parent
font=lambda size:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size)
single=['Punch1','Punch2','Punch3','Pull','Burst']
air=['Air'+k for k in single]
meta=json.loads((here.parent/'take.json').read_text())['clips']
clips={'Idle':3.6,**{k:1.3 for k in ('Run','RunBack','RunLeft','RunRight')},'Jump':.75,**{k:.5 for k in ('Dodge','DodgeBack','DodgeLeft','DodgeRight')},**{k:meta['A_QY_'+k]['duration_s'] for k in single},**{k:.28+meta['A_QY_'+k]['duration_s'] for k in air},'Combo':1.83,'PullBurst':1.283125,'DodgePull':1.013125,'BlockPull':1.013125,'ReleasePull':1.133125,'Close66':1.83}
def encode():
    with (here/'cuts.csv').open('w',newline='') as f,subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1200x552','-r','24','-i','-','-an','-c:v','libx264','-threads','4','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'FitA.mp4')],stdin=subprocess.PIPE) as p:
        write=csv.writer(f,lineterminator='\n').writerow
        write(['clip','pass','first_zero_based','frames','start_s','source_duration_s'])
        num=0
        for k,d in clips.items():
            total=math.ceil(24*d)
            for repeat in range(2 if k.startswith('Dodge') or k in ['BlockPull','ReleasePull'] else 1):
                write([k,repeat+1,num,total,round(num/24,5),d])
                for i in range(total):
                    im=Image.new('RGB',(1200,552),'#101e2e')
                    with Image.open(tmp/f'{k}_{i:03}.png') as fr:im.paste(fr)
                    pen=ImageDraw.Draw(im)
                    pen.line((599,0,599,503),fill='#142334',width=2)
                    pen.text((18,514),f'FIT A     /     {k}     {i/24:.3f} s',font=font(23),fill='#f2ca86')
                    pen.text((654,515),f'QY_01     /     24 fps     /     1x         F{num:04}',font=font(21),fill='#e8f0f7')
                    p.stdin.write(im.tobytes())
                    num+=1
        p.stdin.close()
        assert p.wait()==0
def sheet(file,items):
    img=Image.new('RGB',(1812,1792),'#122333')
    pen=ImageDraw.Draw(img)
    for j,(pic,label) in enumerate(items):
        x,y=(j%3)*604,(j//3)*448
        with Image.open(tmp/(pic+'.png')) as f:img.paste(f.resize((600,400),Image.Resampling.LANCZOS),(x,y))
        pen.text((x+10,y+409),label,font=font(23),fill='#f2ca86')
    img.save(here/file,quality=96)
def stills():
    sheet('Issues.jpg',[(f'issue{j}',label) for j,label in enumerate(['01    DodgeRight   130 ms','02    DodgeBack   400 ms','03    Run   600 ms','04    RunBack   200 ms','05    DodgePull   166 ms','06    Dodge   237.5 ms','07    Punch1   220 ms','08    Punch2   200 ms','09    Pull   180 ms','10    Jump   575 ms','11    BlockPull   166 ms','12    DodgeBack   54.17 ms'])])
    rows=json.loads((here/'contact.json').read_text())['normal']
    items=[]
    for j,d in enumerate((108,66,108,112)):
        for i in (1,2,3):
            k='close' if j else 'original'
            g=next(r[k][0] for r in rows if r['i']==i and r['d']==d)
            items.append((f'post{i}_{j}',f'{k}   /   P{i}     {d} cm     gap {g:+.2f} cm'))
    sheet('UE03.jpg',items)
if __name__=='__main__':encode();stills()
