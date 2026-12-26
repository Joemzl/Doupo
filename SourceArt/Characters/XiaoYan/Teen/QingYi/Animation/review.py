"""Use system Python and FFmpeg after Blender preview.py -- MODEL --video."""
import subprocess,sys,json,copy
from pathlib import Path
sys.dont_write_bytecode=True
from beats import spec
here=Path(__file__).resolve().parent
tmp=Path('Saved/anim')
skills=Path('.agents/skills/create-game-assets')
sheet=here/'XiaoYan_Teen_QingYi_Poses.png'
still=sorted(tmp.glob('*_A_QY_*.png'))
assert len(still)==8
def check(size,paths):
 subprocess.run([sys.executable,str(skills/'scripts/asset_report.py'),'--expect-size',size,'--json',*map(str,paths)],stdout=subprocess.DEVNULL,check=True)
check('512x560',still)
subprocess.run([sys.executable,str(skills/'scripts/build_preview_sheet.py'),'--columns','4','--cell-size','300','--padding','6','--out',str(sheet),*map(str,still)],check=True)
check('1248x672',[sheet])
manifest=json.loads((skills/'assets/asset-manifest.json').read_text('utf8'))
template=manifest['assets'].pop()
manifest['art_direction_brief']='docs/art/ART_DIRECTION.md'
frames=[]
vf='tile=2x1:nb_frames=2,setpts=N/(30*TB),pad=1024:660:0:63:color=0x102432'
def label(text,x,y,size,cond='1',color='white'):
 return f",drawtext=fontfile='C\\:/Windows/Fonts/msyh.ttc':text='{text}':fontcolor={color}:fontsize={size}:x={x}:y={y}:enable='{cond}'"
vf+=label('萧炎    /    少年期    /    青衣',24,19,21)+label('QY_01   ·   ANIM-02',800,21,18)
vf+=label('Blender    /    斜前方',20,633,15)+label('侧面    /    原地动作',850,633,15)
results=json.loads((here/'verification.json').read_text())
for (name,(d,h,r,a,turn)),title,repeat in zip(spec.items(),['自然待机','跑步','闪避','左直拳','右直拳','左斜上拳','吸掌','八极崩'],[1,4,3,2,2,2,2,2]):
 start=len(frames)
 n=round(d*30)
 for i in range(repeat):
  slow=i==repeat-1 and name not in ('Idle','Run')
  for j in range(n):
   frames.extend([f'{name}{j:03}']*(3 if slow else 1))
  if slow:vf+=label('1/3 速',465,632,18,f'between(n,{len(frames)-3*n},{len(frames)-1})','0xF5CD80')
  if h:
   peak=len(frames)-(n-round(h*n/d))*(3 if slow else 1)
   vf+=label(f'{h:.2f} s',465,576,22,f'between(n,{peak},{peak+2})','0x14232D')
 vf+=label(title+'    ·    '+str(d)+' s','(w-tw)/2',19,23,f'between(n,{start},{len(frames)-1})','0xF5CD80')
 m=copy.deepcopy(template)
 m.update(id='A_QY_'+name,role=title,path='XiaoYan_Teen_QingYi_ANIM02.blend',status='review')
 m['technical']=dict(fps=60,duration_s=d,anchor='root',contact_s=h,units='m',rig='QY_01')
 m['visual_locks']=['青衣 v01','-Y forward','Z up','feet on origin plane']
 m['source'].update(kind='authored',creator='ANIM-02',url_or_tool='Blender 5.3',created_at='2026-12-27',license='项目提供素材，仅供本项目制作与评审',attribution='TA-09 QY_01 / ART-26 v02',prompt_or_source_record='build_actions.py / beats.py')
 v=results[name]
 m['verification'].update(technical_checks_passed=v['foot_error']<.002 and v['seam']<.0001 and all(val[0]>=0 for val in v['clearance'].values()),native_scale_reviewed=False,in_engine_reviewed=False)
 assert m['verification']['technical_checks_passed']
 manifest['assets'].append(m)
(here/'asset-manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n','utf8')
movie=here/'XiaoYan_Teen_QingYi_Review.mp4'
cmd=['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','30','-vcodec','png','-i','-','-vf',vf,'-r','30','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(movie)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
 for key in frames:
  for suffix in 'ab':proc.stdin.write((tmp/(key+suffix+'.png')).read_bytes())
 proc.stdin.close()
 assert proc.wait()==0
print('PASS raster sizes, 8 actions, frames',len(frames))
