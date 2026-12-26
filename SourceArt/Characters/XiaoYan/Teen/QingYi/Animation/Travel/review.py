"""Pack synchronized Blender review, using FFmpeg and create-game-assets."""
from pathlib import Path
import json,sys,subprocess,copy,shutil
here=Path(__file__).resolve().parent
tmp=here/'_work'
tools=Path('.agents/skills/create-game-assets/scripts')
names=['Left','Right','Back']
def inputs(direction,i):
 return [tmp/f'{direction}_{clip}_{i:02}.png' for clip in ('Forward',direction)]
def report(files,size):
 subprocess.run([sys.executable,str(tools/'asset_report.py'),'--expect-size',size,'--json',*map(str,files)],check=True,stdout=subprocess.DEVNULL)
for name in names:report([p for i in range(36) for p in inputs(name,i)],'540x540')
sheet=here/'Travel.png'
proof=[]
for row,name in enumerate(names):
 for col,clip in enumerate(('Forward',name)):
  for i in ([0,18] if name=='Back' else [9,27]):
   path=tmp/f'{row+1}_{name}_{col}_{clip}_F{i+1:02}.png'
   shutil.copyfile(tmp/f'{name}_{clip}_{i:02}.png',path)
   proof.append(path)
subprocess.run([sys.executable,str(tools/'build_preview_sheet.py'),'--columns','4','--padding','3','--cell-size','274','--out',str(sheet),
 *map(str,proof)],check=True)
report([sheet],'1120x912')
def title(text,x,y,size,color='white',cond='1'):
 return f",drawtext=fontfile='C\\:/Windows/Fonts/msyh.ttc':text='{text}':fontcolor={color}:fontsize={size}:x={x}:y={y}:enable='{cond}'"
vf='tile=2x1:nb_frames=2,setpts=N/(60*TB),pad=1080:670:0:76:color=0x0E2130'
vf+=title('直跑复用    /    Run',32,24,26)
vf+=title('同轨迹    ·    6 m/s    ·    0.60 s',32,634,18)
vf+=title('0.6 m 网格    /    Blender',832,634,18)
frames=[]
for name,caption in zip(names,('A    左移','D    右移','S    后退')):
 start=len(frames)
 seq=list(range(36))*3+[i for i in range(36) for _ in range(4)]
 frames.extend((name,i) for i in seq)
 vf+=title(caption+'    /    Run'+name,574,24,26,'0xF4C976',f'between(n,{start},{len(frames)-1})')
 vf+=title('原速',490,634,18,'0xF4C976',f'between(n,{start},{start+107})')
 vf+=title('1/4 速',490,634,18,'0xF4C976',f'between(n,{start+108},{len(frames)-1})')
cmd=['ffmpeg','-loglevel','error','-y','-f','image2pipe','-framerate','60','-vcodec','png','-i','-','-vf',vf,'-r','60','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Travel.mp4')]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
 for name,i in frames:
  for p in inputs(name,i):proc.stdin.write(p.read_bytes())
 proc.stdin.close()
 assert proc.wait()==0
manifest=json.loads((here.parent/'asset-manifest.json').read_text('utf8'))
run=next(a for a in manifest['assets'] if a['id']=='A_QY_Run')
manifest['assets']=[]
stats=json.loads((here/'checks.json').read_text())
for name,title in zip(names,('锁定左移','锁定右移','锁定后退')):
 a=copy.deepcopy(run)
 a.update(id='A_QY_Run'+name,role=title,path='XiaoYan_Teen_QingYi_Travel.blend')
 a['source'].update(attribution='TA-09 QY_01 / ART-26 v04',prompt_or_source_record='travel.py / validate.py')
 a['technical'].update(samples=37)
 a['verification']['technical_checks_passed']=stats[name]['slide_cm']<.2 and not any(stats[name]['hits'].values())
 assert a['verification']['technical_checks_passed']
 manifest['assets'].append(a)
(here/'asset-manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n','utf8')
print('PASS three actions, 216 images, frames',len(frames))
