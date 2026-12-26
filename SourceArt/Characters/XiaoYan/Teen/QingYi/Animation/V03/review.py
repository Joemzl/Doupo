"""Pack the side/rear A/B proof at 60 fps. Run from the worktree root."""
import subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
tmp=Path('Saved/anim/r9')
tools=Path('.agents/skills/create-game-assets/scripts')
def still(view,version,index):return tmp/f'{view}_v0{version}_{index:02}.png'
def report(files,wh):
 subprocess.run([sys.executable,str(tools/'asset_report.py'),'--expect-size',wh,'--json',*map(str,files)],check=True,stdout=subprocess.DEVNULL)
report([still(view,v,i) for view in ('side','rear') for v in (2,3) for i in range(18)],'540x540')
sheet=here/'Dodge.png'
subprocess.run([sys.executable,str(tools/'build_preview_sheet.py'),'--columns','4','--padding','3','--cell-size','300','--out',str(sheet),
 *[str(still('side',v,i)) for v in (2,3) for i in [3,6,9,13]]],check=True)
report([sheet],'1224x660')
def title(text,x,y,size,color='white',cond='1'):
 return f",drawtext=fontfile='C\\:/Windows/Fonts/msyh.ttc':text='{text}':fontcolor={color}:fontsize={size}:x={x}:y={y}:enable='{cond}'"
vf='tile=2x1:nb_frames=2,setpts=N/(60*TB),pad=1080:670:0:76:color=0x0E2130'
vf+=title('V02    /    原版',32,24,26)+title('V03    /    试版',574,24,26,'0xF4C976')
vf+=title('4.5 m    ·    0.28 s    ·    同轨迹后闪',32,634,18)
vf+=title('半米网格    /    Blender',844,634,18)
frames=[]
for view,caption in [('side','侧后'),('rear','后方')]:
 for rate in [1,1,8]:
  start=len(frames)
  sequence=[0]*10+[j for j in range(17) for _ in range(rate)]+[17]*16
  frames.extend((view,j) for j in sequence)
  vf+=title(caption+('   原速' if rate==1 else '   1/8 速'),455,634,18,'0xF4C976',f'between(n,{start},{len(frames)-1})')
cmd=['ffmpeg','-loglevel','error','-y','-f','image2pipe','-framerate','60','-vcodec','png','-i','-','-vf',vf,'-r','60','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(here/'Dodge.mp4')]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
 for view,i in frames:
  for version in [2,3]:proc.stdin.write(still(view,version,i).read_bytes())
 proc.stdin.close()
 assert proc.wait()==0
print('Preview checks passed',len(frames),'frames')
