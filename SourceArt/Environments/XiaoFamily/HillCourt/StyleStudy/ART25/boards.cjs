// Run with Node 24 + sharp at the ART-25 tree root. No network or UE dependencies.
const sharp=require('sharp'), fs=require('node:fs'), crypto=require('node:crypto')
const C='SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART25', E='SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/ART25'
const source=C+'/../XiaoYan_Teen_QingYi_Concept_v01.png', moon=E+'/../Concept/HillCourt_C_v01.png'
const ink='#15283c', aqua='#70ddce', gold='#ffcc70', paper='#e3dfdc', light='#edf3fc', muted='#a8bdd5'
const text=(x,y,t,n=22,c=light,a='start',w=400)=>`<text x="${x}" y="${y}" font-size="${n}" fill="${c}" text-anchor="${a}" font-weight="${w}">${t}</text>`
const path=(d,f='none',s='none',w=2)=>`<path d="${d}" fill="${f}" stroke="${s}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"/>`
const rect=(x,y,w,h,c,r=0)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}"/>`
const dot=(x,y,r,c,s='none',w=2)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" stroke="${s}" stroke-width="${w}"/>`
const line=(x,y,X,Y,s,w=2)=>path('M'+x+' '+y+'L'+X+' '+Y,'none',s,w)
const group=(tr,content)=>'<g transform="'+tr+'">'+content+'</g>'
const svg=(content,w=1920,h=1200)=>Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${w}" height="${h}" font-family="Microsoft YaHei">${content}</svg>`)
function title(k,t,h){return rect(0,0,1920,1200,'#101f34')+text(52,54,'ART 25    /    M1     +     '+k,19,aqua)+text(52,108,t,38,light,'start',700)+text(1865,98,h,23,muted,'end')}
function profile(left){
 // Local profile coordinates: crown y=22, sole y=908. Two distinct haircuts, one asymmetric sash.
 const p=(d,f,s='#101e30')=>path(d,f,s,2.2), skin='#ffdbb7', white='#f6f3f9', blue='#1d3851',teal='#295463',shadow='#193948'
 let b=p('M-36 420L42 430L41 535L27 612L33 636L22 661L31 676L25 740L14 790L-30 789L-39 744L-39 686L-48 627L-40 563Z','#283944')
 b+=path('M41 474L12 570L-32 614L19 590L-33 648L22 626L-7 664L21 649L-16 732L8 782L24 701L30 675L22 659L33 636L26 607Z','#17242f')
 b+=p('M-30 760L25 760L22 845Q31 883 20 904L-85 905Q-100 889 -68 878L-32 852Z','#252a36')+p('M-90 897L-47 898L-13 888L24 890L23 907L-9 907L-13 901L-39 908L-90 908Z','#716962')
 b+=p('M-43 752Q0 768 36 749L28 803L-37 803Z','#b2a9a4')+path('M-36 758L-8 785L16 776L0 797L-34 794Z','#ddd4cd')
 b+=p('M-20 116L23 114L28 199L-29 216Z',skin)
 b+=p('M-45 201L-32 177L-37 154L43 148L39 185Q57 234 33 321L39 350L31 365L55 467L-7 478L-67 465L-43 359Q-55 295 -60 254Z',teal)
 b+=path('M29 197L44 205L34 310L15 333L36 325L32 351L-31 347L4 307Z M28 371L49 449L-10 463L-53 419L0 446Z',shadow)
 b+=p('M-37 154L43 148L42 155L-31 162L-26 182L-45 229L-51 271L-56 269L-52 218L-32 177Z',white)
 b+=p('M-64 451L-7 464L52 452L56 466L-6 479L-67 465Z',white)
 b+=p('M-45 351Q-4 359 39 349L40 368Q-2 376 -46 368Z','#ffb71a')
 const tail=p('M16 356Q32 347 34 369L62 594L44 641L23 606Z','#f6a815')+path('M23 585L42 605L59 574L60 590L43 622L24 600Z',white)+path('M29 368L39 543L24 412Z','#be6712')
 if(left)b+=tail
 else b=group('translate(-12 0)',tail)+b
 b+=p('M-24 305L20 305L14 395L9 440L19 470L16 503L1 513L-13 508L-16 470L-25 492L-30 485L-26 456L-18 440L-25 379Z',skin)
 b+=path('M-24 355L15 351L-17 371L-11 429L-19 441Z M6 450L15 479L11 502L0 508L7 484Z','#e5a177')
 b+=path('M-11 485L-7 505M-3 482L0 510M5 481L7 506','none','#a6694e',1.6)
 b+=p('M-26 219Q-5 181 17 212Q32 234 24 285L33 310L22 342L-29 342L-34 313L-23 292Z','#366171')
 b+=path('M21 235L17 280L-14 303L15 295L-24 324L25 322L32 310L23 289Z',shadow)
 b+=p('M-36 316L17 311L32 319L37 353L-27 358L-37 351Z',white)+path('M-31 324L-11 346L13 337L31 351L-24 355Z','#c6c3d2')
 b+=p('M-49 73Q-56 94 -51 111L-61 126L-54 129L-51 147Q-52 161 -40 160L-16 154L11 133L28 104L6 65Z',skin)
 b+=path('M-52 100L-23 111L-11 126L7 112L6 134L22 147L33 99L-46 70Z','#e49a73')
 b+=p('M-50 110L-29 115L-47 121Z',white)+dot(-45,115,4.6,'#148ca5',ink,1)+dot(-46,114,1.5,white)
 b+=path('M-51 107L-29 114L-52 111Z M-49 103L-27 100L-42 104Z',ink)+line(-53,139,-44,138,'#7a4239',1.6)
 b+=p('M-63 65L-25 40L-28 29L-12 34L17 22L12 35Q44 31 72 64L52 57L84 93L57 85L74 116L46 109L59 137L34 126L32 148L15 132L5 147L2 113L-19 90L-35 130L-37 86L-69 108L-58 75L-79 84Z',blue)
 b+=path('M-48 56L-4 36L-22 51L22 42L1 52L47 66L7 63L34 79L-21 59L-65 83Z','#467594')
 b+=path('M38 84L66 111L35 101L46 123L15 107L29 131L11 124L-10 94L20 102L-13 65Z','#0f253c')
 b+=p('M-9 114Q7 95 9 113Q6 129 -6 130Z',skin)+path('M-5 118Q4 104 4 114L-1 122','none','#b07553',1.5)
 b+=left?p('M-52 79L-65 129L-38 87L-16 139L-12 98L-2 107L-31 58Z',blue):p('M-59 75L-72 112L-43 86L-22 117L-10 127L-17 82L-36 67Z',blue)
 b+=path(left?'M-46 81L-31 65L-18 99L-32 82L-39 86Z':'M-44 79L-31 76L-18 105Z','#5481a7')
 return group('scale('+(left?1:-1)+' 1)',b)
}
async function turn(){
 let s=title('01    /    CHARACTER','萧炎    少年期 · 青衣     /     等比结构四视图','第一章  1-3      后山修炼      •      v01     /     造型对位')
 const xs=[350,772,1194,1616], top=166
 const data='data:image/png;base64,'+fs.readFileSync(source).toString('base64')
 xs.forEach((x,j)=>{
  s+=rect(x-197,139,394,963,paper,9)
  s+=text(x,172,['01   正面','02   背面','03   人物左侧','04   人物右侧'][j],19,ink,'middle',700)
  if(j<2){
   const cx=j?1427:1000
   s+=`<svg x="${x-174}" y="${top+21}" width="348" height="889" viewBox="${cx-174} 21 348 889"><image xlink:href="${data}" width="1672" height="941"/></svg>`
  }else s+=group('translate('+x+' '+top+')',profile(j===2))
 })
 for(let [y,label] of [[22,'发顶'],[115,'眼线'],[205,'肩峰'],[332,'肘区'],[359,'腰带'],[445,'腕部'],[621,'膝区'],[802,'靴口'],[908,'鞋底']]){
  s+=text(42,y+top+6,label,17,muted)+text(138,y+top+6,((908-y)/8.86).toFixed(1),15,aqua,'end')
  for(let x of xs)s+=line(x-197,top+y,x-158,top+y,'#668395',1.6)+line(x+158,top+y,x+197,top+y,'#668395',1.6)
 }
 return s+text(50,1155,'H %     /     含发高归一     ·     正背取自确认稿     /     侧面为结构推定，近侧手臂遮住部分腰结',20,muted)+text(1860,1155,'左胯单带尾    /    不对称刘海    /    同一脚底线',20,gold,'end')
}
async function save(name,s){
 const img=sharp(svg(s)).removeAlpha()
 await img.clone().png().toFile(name+'.png')
 await img.resize(960).png().toFile('Saved/ART25/'+name.split('/').pop()+'.png')
}
const turnName=C+'/XiaoYan_Teen_QingYi_Ortho_v01'

// World coordinates in UE cm, horiz FOV. Lock-on is a fixed-arm look-at estimate.
const {PI,cos,sin,tan,atan2,hypot}=Math, rad=PI/180
function camera(d,lock=false,off=45,pitch=-14){
 const arm=lock?580:480, y=130+d, t=pitch*rad
 const eye=[off,y+arm*cos(t),170-arm*sin(t)], az=lock?atan2(-off,eye[1]-130):0
 const el=lock?atan2(100-eye[2],hypot(off,eye[1]-130)):t
 const f=768/tan(34*rad)
 function at(x,Y,Z){
  const a=x-eye[0],b=eye[1]-Y,c=Z-eye[2], u=a*cos(az)-b*sin(az),v=a*sin(az)+b*cos(az)
  const depth=v*cos(el)+c*sin(el)
  if(depth<8)throw Error('near clip')
  return [768+f*u/depth,432-f*(c*cos(el)-v*sin(el))/depth]
 }
 // Keep T at 130 for relative calculations. Convert world Y for artwork with P at 350.
 const project=(x,Y,z)=>at(x,Y+y-350,z)
 return {eye:[off,350+arm*cos(t),eye[2]],at,project,y,horizon:432+f*tan(el)}
}
const fmt=x=>Math.round(x)
function measure(d,lock,off=45,pitch=-14){
 const {at,y}=camera(d,lock,off,pitch)
 const head=at(15,y,160), shoulder=at(22,y,134), mid=at(0,130,100), face=at(0,156,100),base=at(0,130,0),top=at(0,130,160)
 return [d,lock?'锁定估算':'自由',off,pitch,...[mid,face,base,top].map(p=>p.map(fmt).join(',')),fmt(face[0]-shoulder[0]),fmt(face[0]-head[0])]
}
function post(){
 // Front elevation, 1 unit/cm, foot at y=160
 let s=rect(-16,148,32,10,'#795442')+rect(-17,150,6,10,'#aa7550')+rect(11,150,6,10,'#aa7550')
 s+=rect(-22,0,44,148,'#593c34',1)+rect(-18,1,9,146,'#775146')+rect(8,0,11,148,'#946c51')+rect(19,0,3,148,'#cc9972')
 for(let i=-18;i<=18;i+=6)s+=path('M'+i+' 5l1 16 -2 14 M'+i+' 88l-1 13 2 27 -1 15','none','#443039',.8)
 for(let i=0;i<9;i++){
  s+=rect(-25,42+i*4,50,4,'#b58959',1.6)+line(-23,43+i*4,23,43+i*4,'#ebcc94',.8)
  for(let j=-22;j<24;j+=6)s+=line(j,42+i*4,j-3,45+i*4,'#8b5d3a',.7)
 }
 return s+path('M-25 58L24 56L24 60L-25 61Z M17 60L25 82L21 86L16 65L13 77L10 73Z','#d14a3b','#782e2a',.5)+dot(16,59,3,'#ed7154')
}
function plan(){
 let s=title('02    /    PROP    +    PLAN','月下独练    /    牵引木靶与修炼场','GD-06   v0.1      •      单位 cm      /      结构提议')
 s+=rect(50,155,845,910,'#1c324a',14)+rect(915,155,950,910,'#162a42',14)
 s+=text(90,210,'01    活动靶     /     正视',26,light)+text(560,210,'02    底视     /     +Y 朝下',22,light)
 s+=group('translate(272 278) scale(4.3)',post())
 s+=path('M130 278H164M147 278V966M130 966H164 M161 258V232M383 258V232M161 247H383','none',aqua)
 s+=text(130,634,'160',21,aqua,'end')+text(272,239,'Ø 52',19,aqua,'middle')
 for(let [y,x,label] of [[383,355,'原木 Ø44'],[471,379,'麻绳 Ø50'],[537,343,'缠绕中心 Z100'],[634,373,'红结贴面'],[925,340,'底托 Z0–12']]){
  s+=line(x,y,407,y,gold,1)+dot(x,y,4,gold)+text(415,y+6,label,18,gold)
 }
 s+=group('translate(710 380) scale(5)',dot(0,0,26,'#243f56',aqua,.4)+dot(0,0,22,'#533e37')+rect(-17,-19,6,38,'#c5956a')+rect(11,-19,6,38,'#c5956a')+rect(-16,-10,32,20,'#885c48')+line(-6,0,6,0,light,.4)+line(0,-6,0,6,light,.4))
 s+=text(710,547,'34 × 38   /   角距 25.50',18,aqua,'middle')+text(710,582,'底心枢轴   (0, 0, 0)',18,muted,'middle')
 s+=text(566,730,'01   麻绳高 36，分九圈',19)+text(566,772,'02   滑木沿 Y，单条宽 6',19)+text(566,814,'03   红绳不超 R26',19)+text(566,856,'04   无独立碰撞或发光',19)+text(89,1020,'青线为玩法外包络     /     滑座、结绳随靶整体移动',20,muted)
 s+=text(956,210,'03    俯视布局     /     世界坐标',26)+text(1815,210,'−Y 向上    ·    +X 向右',20,aqua,'end')
 const X=x=>1370+x*.51,Y=y=>562+y*.51
 s+=dot(X(0),Y(0),306,'#233e55','#87a7c4',2)
 for(let i=-500;i<=500;i+=100){
  let k=Math.sqrt(360000-i*i)
  s+=line(X(i),Y(-k),X(i),Y(k),'#35516c',1)+line(X(-k),Y(i),X(k),Y(i),'#35516c',1)
 }
 s+=rect(X(-150),Y(-250),153,357,'#22565c')+path('M'+X(-150)+' '+Y(-250)+'h153v357h-153Z','none',aqua)
 for(let [x,y,r] of [[-265,-330,88],[-60,-430,100],[245,-380,91]])s+=dot(X(x),Y(y),r*.51,'#566b86','#8195ad')+text(X(x),Y(y)+6,'岩',17,light,'middle')
 s+=line(X(0),Y(-200),X(0),Y(130),gold,3)+path('M1359 593l11 18 11 -18Z',gold)
 for(let [y,l,c] of [[-200,'T    (0, −200)',gold],[130,'T′   (0, 130)',gold],[350,'P    (0, 350)',aqua]]){
  s+=dot(X(0),Y(y),y===350?20:13,c)+line(1393,Y(y),1487,Y(y),c,1)+text(1498,Y(y)+7,l,20,c)
 }
 s+=text(1272,543,'330',23,gold,'end')+text(1272,579,'牵引',18,gold,'end')+text(1258,703,'净空 300 × 700',18,aqua,'end')
 s+=path('M1293 792V1040H1447V792','none','#5f829e',2)+dot(X(45),Y(816),8,aqua)+text(1462,982,'自由眼位   (+45, +816)',19,aqua)
 s+=text(959,920,'场径 1200    /    一格 100',19,muted)+text(959,958,'背后至 +1000 留空',19,muted)+text(959,997,'岩心沿用 ENV-01，轮廓示意',17,muted)
 return s+text(53,1140,'T、T′ 是同一个靶的两个时刻      /      场地原点 Z0      /      初距 550，拉至 220，前冲后 170',22)+text(1850,1140,'程序独占位移',22,gold,'end')
}
function shot(d,code){
 const cam=camera(d), p=cam.project, ty=350-d
 const [x,y]=p(0,350,0),[,h]=p(0,350,170)
 const [u,v]=p(0,ty,0),[,top]=p(0,ty,160),[hitX,hitY]=p(0,ty+26,100)
 const W=p(26,ty,100)[0]-p(-26,ty,100)[0]
 let b='<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#122a54"/><stop offset="1" stop-color="#7095c6"/></linearGradient></defs>'+rect(0,0,1536,360,'url(#sky)')+rect(0,310,1536,554,'#626f86')
 b+=dot(1118,49,28,'#e6f3ff')+dot(1107,38,30,'#223e68')
 b+=path('M0 181L210 82L335 150L544 62L685 116L720 104L833 152L982 90L1042 128L1204 94L1326 54L1536 142V360H0Z','#365681')
 b+=path('M0 210L280 158L460 227L745 169L925 218L1220 146L1536 191V353H0Z','#243d62')
 b+=path('M0 327L0 0H231L389 74L314 92L199 71L150 209L208 245L502 211L738 230L1043 203L1242 234L1536 175V352Z','#162d47')
 b+=path('M1162 247L1200 214H1330L1378 247H1359V316H1181V247Z','#2c4765')+path('M1150 228L1221 202H1318L1390 228L1370 236H1165Z','#101f34')
 for(let a=0;a<5;a++)b+=rect(1209+25*a,245,11,13,'#c19366')
 const ground=(points,c)=>path('M'+points.map(([X,Y])=>p(X,Y,0).join(',')).join('L')+'Z',c)
 b+=ground([[-1200,-730],[1200,-730],[850,600],[-850,600]],'#a2aabd')
 for(let X=-500;X<=500;X+=100)b+=line(...p(X,-600,0),...p(X,470,0),'#8794a9',1)
 for(let Y=-600;Y<=400;Y+=100)b+=line(...p(-650,Y,0),...p(650,Y,0),'#8794a9',1)
 for(let [X,Y,w,z] of [[-265,-330,207,122],[-60,-430,243,194],[245,-380,211,94]]){
  const A=p(X-w/2,Y,0),B=p(X-w*.34,Y,z*.73),D=p(X+w*.05,Y,z),F=p(X+w/2,Y,0),G=p(X+w*.4,Y,z*.6)
  b+=path('M'+[A,B,D,G,F].join('L')+'Z','#394d67','#192f4e')+path('M'+[B,D,G].join('L')+'Z','#8097b5')+path('M'+[D,G,F].join('L')+'Z','#536781')
 }
 if(d<550)for(let a of [-14,14])b+=line(...p(a,-200,1),...p(a,ty,1),'#69768c',3)
 b+=group('translate('+u+' '+top+') scale('+W/52+' '+(v-top)/160+')',post())
 // Orthographic silhouette proxy, based on the approved back view.
 b+=group('translate('+x+' '+h+') scale('+(y-h)/886+') translate(0 -22)',
 path('M-54 172L-109 200L-120 304L-135 346L-96 356L-63 268L-49 345L-78 460L0 492L78 460L49 345L63 268L96 356L135 346L120 304L109 200L54 172L50 148H-50Z','#285969','#e3eeff',5)+
 path('M-73 453L-90 620L-114 757L-107 836L-136 906H-56L-48 750L-12 613L0 521L12 613L48 750L56 906H136L107 836L114 757L90 620L73 453L0 484Z','#142839','#132135',4)+
 path('M-67 358L67 348L69 367L-57 376L-96 637L-119 597Z','#f9b939')+
 path('M-46 151L-58 105L-81 114L-62 80L-78 91L-43 46L-54 30L-16 36L12 22L40 46L79 78L58 78L83 113L55 108L43 151Z','#162740','#d1e8ff',4)+
 path('M-135 341L-147 505L-120 507L-93 345M135 341L147 505L120 507L93 345','#dba685')+
 path('M-135 349L-126 315L-82 322L-92 359Z M135 349L126 315L82 322L92 359Z','#e2e2f1'))
 b+=dot(hitX,hitY,10,'none',gold,3)+line(hitX+11,hitY,1010,hitY,gold,2)+rect(1010,hitY-20,229,40,'#11243f',5)+text(1024,hitY+7,'近侧面   /   Z 100',19,gold)
 b+='<g stroke-dasharray="7 6">'+path('M'+(u-W/2)+' '+top+'h'+W+'v'+(v-top)+'h-'+W+'Z','none',aqua,2)+'</g>'
 b+=line(0,cam.horizon,1536,cam.horizon,'#91b5db',1)+text(24,cam.horizon-10,'HORIZON',16,light)
 let s=title(code+'    /    CAMERA','月下独练    /    '+(d===550?'A    出生':'B    吸掌到位')+'     ·     自由越肩','GD-06    /    1536 × 864     •     投影示意，非 UE 截图')
 s+='<svg x="48" y="164" width="1536" height="864" overflow="hidden">'+b+'</svg>'
 const entries=[['人靶中心距',d+' cm'],['眼位 XYZ','45, 816, 286'],['Yaw  /  Pitch','−90°   /   −14°'],['水平视场','68°    ·    16:9'],['右偏  /  臂长','45   /   480'],['脚底  px',[x,y].map(fmt).join(', ')],['靶底  px',[u,v].map(fmt).join(', ')],['靶顶  px',[u,top].map(fmt).join(', ')],['近侧面  px',[hitX,hitY].map(fmt).join(', ')]]
 entries.forEach(([l,n],i)=>s+=text(1630,204+92*i,l,18,muted)+text(1630,241+92*i,n,24,i===8?gold:aqua))
 return s+text(48,1096,'青框    靶身外包络       /       金圈    朝人侧表面测试点，穿透标示       /       人物    170 cm 对位剪影',22,light)+text(48,1147,'远景和树冠仅示意层次。三岩取 ENV-01 平面中心与包围盒近似，人物与靶用直立投影。画幅左上为像素原点。',20,muted)
}
async function build(){
 fs.mkdirSync('Saved/ART25',{recursive:true})
 const jobs=[[turnName,await turn()],[E+'/HillCourt_Post_v01',plan()],[E+'/HillCourt_A550_v01',shot(550,'03')],[E+'/HillCourt_B220_v01',shot(220,'04')]]
 for(const [name,s] of jobs)await save(name,s)
 const digest=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')
 const manifest={schema_version:1,art_direction_brief:'README.md',assets:[]}
 for(const [name] of jobs){
  const file=name+'.png',meta=await sharp(file).metadata(),ref=name===turnName?[source]:[moon,source]
  if(meta.width!==1920||meta.height!==1200||meta.hasAlpha)throw Error(file)
  manifest.assets.push({id:name.split('/').pop(),role:'ART-25 internal design review only',path:file,status:'review',sha256:digest(file),
   technical:{dimensions:'1920x1200',alpha:false,anchor:'top-left',frames:1,filtering:'native',collision:'none',max_colors:500000},
   visual_locks:['QingYi v01','HillCourt C v01','GD-06 v0.1'],
   source:{kind:'local vector board with project references',url_or_tool:'boards.cjs / sharp '+sharp.versions.sharp,creator:'主美 ART-25',created_at:'2026-12-27',license:'Project internal use only. External rights not reviewed.',references:ref.map(path=>({path,sha256:digest(path)}))},
   verification:{technical_checks_passed:true,scope:'PNG dimensions and RGB format only',native_scale_reviewed:false,in_engine_reviewed:false,approved_by:''}})
 }
 fs.writeFileSync(E+'/manifest.json',JSON.stringify(manifest,null,2)+'\n')
 const rows=[]
 for(let d of [550,220,170])for(let l of [false,true])for(let off of [45,85])rows.push(measure(d,l,off))
 for(let t of [-62,14])rows.push(measure(220,false,45,t))
 if(fmt(camera(550).eye[1])!==816||fmt(camera(550).eye[2])!==286||hypot(17,19)>26)throw Error('GD-06')
 fs.writeFileSync(E+'/projection.md','# ART-25 · 静态投影复核（非实机）\n\n以 1536 × 864 左上为原点，坐标为 x,y。近面取 Z100、靶心向角色 26。后两列为近面横坐标减角色右肩外缘（X22 Z134）或发缘（X15 Z160）横坐标，负数提示横向重合，须结合高度与实机姿势判断。右偏 85 是单变量对照。锁定保持初始俯仰布臂后朝靶心 Z100 看，未模拟跟随或碰撞。\n\n|距离|镜头|右偏|布臂俯仰|靶心|近面|底心|顶心|距肩 px|距发 px|\n|---|---|---|---|---|---|---|---|---|---|\n'+rows.map(r=>'|'+r.join('|')+'|').join('\n')+'\n')
}
build().catch(e=>{console.error(e);process.exitCode=1})
