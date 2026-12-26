# ART-26 · 萧炎 · 少年期 · 青衣 · v04 局部对照

角色美术已释放 [v04 源文件](XiaoYan_Teen_QingYi_v04.blend)，[TA 已完成 UE 接入](../../Rig/V04.md)。可直接回到 [v03](../V03/XiaoYan_Teen_QingYi_v03.blend)。本地 Blender 5.3 读取 v03 制作，造型依据为[用户青衣原图](../../Concept/XiaoYan_Teen_QingYi_Concept_v01.png)，问题定位用 PM-15 的 R8/Audit-60/Audit/M1_16_BlinkOpen.png。未使用其他资产或云端生成。

## 同光对照，左 v03，右 v04

![正面近景](Compare_Face.png)

[斜侧](Compare_Turn.png) · [正面中景](Compare_Mid.png) · [背面](Compare_Back.png) · [闭眼](Compare_Blink.png) · [握拳](Compare_Fist.png)

同一套冷色灯光、镜头和曝光，禁用原材质自发光，模拟顶点色接入后的明暗。近景刘海亮面更接近原画，暗部发束更容易区分。外发梢局部平顺，保留整体轮廓。稍抬眉头，放轻下睫线，调整蓝色虹膜渐变。用胸前已有顶点形成浅锁骨折面，分开领缘明暗。保留古戒、服装和背部布褶。背面收益小于正面，亮面近看仍有折线，颈胸交界还有轻微色差。

## 验证和接入

按 create-game-assets 检查比例、方向、轮廓、材质、面索引和形变。见[重开结果及两版校验值](validation.json)。114 件、26,572 点、52,696 个三角面，脚底 0，含发高 1.75024 m。对象名、矩阵、骨名、面索引以及带键分件的 Basis 和目标坐标逐项一致。三键默认 0，0 至 1 每 0.1 一档复测无分件内部自交，排除共顶点面。非流形边及退化三角均为 0。Blink 满值正面未见虹膜外露，拳形保持。未逐帧检查跨件穿插。

建议 TA 沿用 v03 骨架、权重、三键及按面转顶点色流程，常色色值从 80 增至 102。请用 R8 同机位和曝光核对发梢闪烁、额前高光、低头颈领接触和眨眼峰值，再看越肩轮廓。当前只做 Blender 同光对照，未运行 UE 或 TA 导出。若实机高光抢眼或背面收益不足，保留 v03。

从 ART-26 工作树根目录执行 Blender 后台 -P detail.py 重建、-P validate.py 验证、-P render.py 渲染，再以 Python 和 Pillow 执行 sheet.py 并排输出。脚本路径相对本说明，原帧放在本树 Saved/QY04。复跑请使用副本，避免覆盖释放文件。

## 2026-12-27 · v04 已接入 UE，补同版四向对照

上文保留初次交付状态。主工程 TA-09 已按 `eee3a0b` 接入 v04 骨骼网格。主树同角色目录的 `Rig/V04.md` 和 `Rig/v04.json` 记录了 UE 5.8.4 重载验证，22 骨、单材质、52,696 三角形，60 Hz 回放图 16 至 18 的 Blink 为 0、1、0，满值闭合，双拳可驱动并回零。本次对照用的源文件 SHA-256 与该接入记录、[模型自测](validation.json)及[四向清单](../../Concept/ART25/Workflow/V04/manifest.json)一致。上述实机结果引用 TA 记录，本次只离线出图。

### 端口与观察

每次只取同一行四张图，按清单 ports 对应，不按文件名排序。三组共享 v04 基础姿势，三键均归零。只供项目内部对照，不作为新概念定稿或生成授权。

| 分件 | main_view 正 | back_view 背 | left_view 人物左 | right_view 人物右 |
| --- | --- | --- | --- | --- |
| 全身 114 件 | [正面](../../Concept/ART25/Workflow/V04/Full/main_view.png) | [背面](../../Concept/ART25/Workflow/V04/Full/back_view.png) | [左侧](../../Concept/ART25/Workflow/V04/Full/left_view.png) | [右侧](../../Concept/ART25/Workflow/V04/Full/right_view.png) |
| 含发头 61 件 | [正面](../../Concept/ART25/Workflow/V04/Head/main_view.png) | [背面](../../Concept/ART25/Workflow/V04/Head/back_view.png) | [左侧](../../Concept/ART25/Workflow/V04/Head/left_view.png) | [右侧](../../Concept/ART25/Workflow/V04/Head/right_view.png) |
| 独立发组 31 件 | [正面](../../Concept/ART25/Workflow/V04/Hair/main_view.png) | [背面](../../Concept/ART25/Workflow/V04/Hair/back_view.png) | [左侧](../../Concept/ART25/Workflow/V04/Hair/left_view.png) | [右侧](../../Concept/ART25/Workflow/V04/Hair/right_view.png) |

[左 38°](../../Concept/ART25/Workflow/V04/EyeCheck/left38.png)和[右 38°](../../Concept/ART25/Workflow/V04/EyeCheck/right38.png)仅作眼区检查。正面双瞳可见，人物右 38° 的远眼被斜刘海遮住大半，不能据此判断转头全程。人物左为 +X，左侧图鼻尖向画面左，右侧相反。SashTail 均值 X 为 +0.19271 m，正面投影横坐标 59.69%，背面 40.31%。头与发共用裁切，发组内侧留空。

### 复验与复跑

原样复用主树 ART-25 `8a60c21` 的 render.py 和 verify.py。两次 Blender 5.3 离线 CPU 渲染均通过原校验，14 对图片解码 RGB 逐像素相同。create-game-assets 的 asset_report 通过，已查看拼版。14 张均为 1024 × 1024、8 位 RGB，灰底 (192,192,192)。全身四向有效像素 y=61–963，头、发均为 117–906，两张斜面相差 1 px。错传 V03、带尾标右、已有输出目录、临时副本左右哈希互换均按预期被拒绝。未修改脚本、原图、模型及 UE 资产。四向图和清单已释放给主美、TA 与制作人。

从已合入 ART-25 与 ART-26 的第一关工作树根运行 PowerShell 7。渲染器只向自身旁边的新目录写入，因此在本树 Saved 使用逐字节一致的临时脚本。每次复跑新建临时目录，已交付的图和清单只读。PNG 时间元数据可能不同，复跑请比较解码像素。

~~~powershell
$ErrorActionPreference = 'Stop'
$base = 'SourceArt/Characters/XiaoYan/Teen/QingYi'
$wf = (Resolve-Path "$base/Concept/ART25/Workflow").Path
$src = (Resolve-Path "$base/Model/V04/XiaoYan_Teen_QingYi_v04.blend").Path
$concept = (Resolve-Path "$base/Concept/XiaoYan_Teen_QingYi_Concept_v01.png").Path
$dest = (Resolve-Path "$base/Concept/ART25/Workflow/V04").Path
$hash = 'b117d8270ed3c8e40958743429cfa801ea26031422a24c30575f8240ab52dfaf'
$rev = '27ee117fad7c9eac8883246080cd9b5b33ee0fe3'
$qa = (New-Item -ItemType Directory -Path ("Saved/ART26_" + [guid]::NewGuid().ToString('N'))).FullName
foreach ($f in 'render.py','verify.py') {
    Copy-Item -LiteralPath "$wf/$f" -Destination $qa
    if ((Get-FileHash "$qa/$f").Hash -ne (Get-FileHash "$wf/$f").Hash) { throw '脚本不一致' }
}
python "$wf/verify.py" $dest $src $concept V04
if ($LASTEXITCODE) { throw '原批次校验失败' }
$out = 'V04_replay'
& 'D:/Softwares/blender/blender.exe' -b --factory-startup --disable-autoexec --offline-mode -t 6 --python-exit-code 1 -P "$qa/render.py" -- --source $src --sha256 $hash --revision $rev --version V04 --concept $concept --out $out --marker SashTail --side left --meters-per-unit 1 --height-cm 175.024
if ($LASTEXITCODE) { throw '渲染失败' }
python "$wf/verify.py" "$qa/$out" $src $concept V04
if ($LASTEXITCODE) { throw '复跑校验失败' }
$images = (Get-ChildItem "$qa/$out" -Recurse -Filter '*.png').FullName
python .agents/skills/create-game-assets/scripts/asset_report.py @images --expect-size 1024x1024 --max-colors 200000 --json
if ($LASTEXITCODE) { throw '像素规格异常' }
python -c "import sys,pathlib; from PIL import Image,ImageChops; a,b=map(pathlib.Path,sys.argv[1:]); files=list(a.rglob('*.png')); assert len(files)==14 and all(ImageChops.difference(Image.open(p), Image.open(b/p.relative_to(a))).getbbox() is None for p in files); print('14 RGB identical')" $dest "$qa/$out"
if ($LASTEXITCODE) { throw '像素不一致' }
~~~
