# ART-25 · 萧炎 · 少年期 · 青衣 · 四向参考与同版核对

**实机 v04**　现用样件已单独按同一流程出图。可查 [V04 四向清单](V04/manifest.json)、[正面](V04/Full/main_view.png)与[重跑记录](../../../Model/V04/README.md)。新版也有 14 张图，全身、含发头与发组各四向，另两张核对眼区。下文图片和命令保留 V03 基准，两个版本按各自清单取用。

## V03 反推试制对照

第一章 1-3 后山修炼。2026-12-27 主美交制作人、角色美术和 TA。造型依据仍为[青衣 v01](../../XiaoYan_Teen_QingYi_Concept_v01.png)。本批是根据现有可编辑网格反推的静态结构对照，**不重新确认造型，不代替 ART-17 动态验收，不授权生成**。未使用工坊、UE 或外部服务。内部参考，未作为引擎资产发布。

## 按端口交接

依据 [ART-22](../../../../../../../../docs/art/ART-22.md)，从[本批清单](V03/manifest.json)的 sets 中只取一行对应的一组，按 ports 绑定。文件夹中的字母排序和拼版顺序不代表端口。三组不能混用，即使文件同名。旧设计板、局部检查图和预览拼版不作四路输入。

| 部件 | main_view 正 | back_view 背 | left_view 人物左 | right_view 人物右 |
| --- | --- | --- | --- | --- |
| 全身 114 件 | ![Full main](V03/Full/main_view.png) | ![Full back](V03/Full/back_view.png) | ![Full left](V03/Full/left_view.png) | ![Full right](V03/Full/right_view.png) |
| 含发头部 61 件 | ![Head main](V03/Head/main_view.png) | ![Head back](V03/Head/back_view.png) | ![Head left](V03/Head/left_view.png) | ![Head right](V03/Head/right_view.png) |
| 独立发组 31 件 | ![Hair main](V03/Hair/main_view.png) | ![Hair back](V03/Hair/back_view.png) | ![Hair left](V03/Hair/left_view.png) | ![Hair right](V03/Hair/right_view.png) |

Blender 世界 +Z 朝上、−Y 朝前、+X 为人物左。相机依次位于 −Y、+Y、+X、−X。正面带尾在画面右，背面在画面左，左侧图鼻尖朝画面左。SashTail 顶点均值 X=+0.19271 m，投影横坐标正面 59.69%、背面 40.31%。四向同一源姿势、形态键全部置零，脚底 Z0，含发高 175.024 cm。Full 以身体原点对齐，Head 与 Hair 共用头部中心和正交尺度，内含 Cap 与 30 个 Lock。人物左侧卷袖会遮住部分腰结，勿靠镜像补齐。

| [ART-17](../../../../../../../../docs/art/ART-17.md) 左 38° | 右 38° |
| --- | --- |
| ![人物左](V03/EyeCheck/left38.png) | ![人物右](V03/EyeCheck/right38.png) |

正面双瞳可见，右 38° 远眼仅余窄条，斜刘海与虹膜贴近。后续试制优先对比转头时远眼是否连续露出，保留主发束走向。局部图隐藏颈和领，须回到 Full 检查发领。单独发组内侧空腔是拆件结果，不推断闭合或佩戴质量。

## 复跑

源自第一关分支快照 ef7ab6558e351b012e596c57d7740b2033ee4f93 的 `SourceArt/Characters/XiaoYan/Teen/QingYi/Model/V03/XiaoYan_Teen_QingYi_v03.blend`。本任务树无 Model/V03 时，从本机已存在的 LFS 对象读取校验副本。下面在工作树根运行，PowerShell 7、Blender 5.3、Python 3.10+ 与 Pillow。无需联网。已合入 V03 的树可将 $src 直接指向已校验的 .blend。已有批次禁止覆盖。

~~~powershell
$wf = (Resolve-Path 'SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/ART25/Workflow').Path
$concept = (Resolve-Path "$wf/../../XiaoYan_Teen_QingYi_Concept_v01.png").Path
$rev = 'ef7ab6558e351b012e596c57d7740b2033ee4f93'
$version = 'V03'
$hash = 'b20aa8a1e75ba990360612151b62b45f087cec6a725f278e950062478afb1830'
$media = (git lfs env | Select-String '^LocalMediaDir=').Line.Split('=')[1]
$qa = New-Item -ItemType Directory -Force "$wf/.qa"
$src = Join-Path $qa.FullName 'XiaoYan_Teen_QingYi_v03.blend'
if (!(Test-Path $src)) { [IO.File]::Copy((Join-Path $media "b2/0a/$hash"), $src, $false) }
if ((Get-FileHash $src).Hash -ne $hash) { throw 'Wrong local source' }
python "$wf/verify.py" "$wf/V03" $src $concept $version
if ($LASTEXITCODE) { throw 'Archived batch invalid' }
$out = 'V03_check01'
& 'D:/Softwares/blender/blender.exe' -b --factory-startup --disable-autoexec --offline-mode -t 6 --python-exit-code 1 -P "$wf/render.py" -- --source $src --sha256 $hash --revision $rev --version $version --concept $concept --out $out --marker SashTail --side left --meters-per-unit 1 --height-cm 175.024
if ($LASTEXITCODE) { throw 'Render aborted' }
python "$wf/verify.py" "$wf/$out" $src $concept $version
if ($LASTEXITCODE) { throw 'Verification failed' }
$images = (Get-ChildItem "$wf/$out" -Recurse -Filter '*.png').FullName
python .agents/skills/create-game-assets/scripts/asset_report.py @images --expect-size 1024x1024 --max-colors 200000 --json
if ($LASTEXITCODE) { throw 'Raster check failed' }
python .agents/skills/create-game-assets/scripts/build_preview_sheet.py @images --out "$wf/.qa/$out.png" --columns 4 --cell-size 275
~~~

换版时改源文件、SHA-256、版本、提交号、实测高度及输出目录。源文件须以 _vNN.blend 结尾。LFS 对象子目录取对应哈希前两位和第 3–4 位。--marker / --side 指定偏侧网格及人物侧，--head-bone / --hair 选择头部骨属性与发件全名正则。--meters-per-unit 必须与场景一致，不自动缩放。--size 为正方形像素边长。限本角色同系、Face 和 Iris 命名、常色不透明无修改器的静态网格；有绑定、贴图或动画时先另备合适的静态副本。仅在内存换成相机空间法线明暗，保留逐面常色。固定中灰底无贴地阴影，便于查轮廓，与 UE 夜光分开验收。

## 复验记录

- 14 张均为 1024²、8 位 RGB PNG，底色 (192,192,192)。create-game-assets 报告无异常，拼版、全身正面与右 38° 原图已检查。全身四向非底色像素 y=61–963，头与发四向 y=117–906，斜面偏差 1 px。未裁切。
- 离线重开复跑，两批 14 张解码 RGB 逐像素一致。PNG 内含 Blender 时间等元数据，重新渲染需配新清单。清单按文件原始字节校验，脚本按 LF 规范化校验。版本号误传 V04、带尾侧错误、已有输出和模拟左右哈希错配均拒绝。未修改模型与确认稿。
- [渲染脚本](render.py)在所有图片完成后才写清单。[复核脚本](verify.py)拒绝缺图、夹带旧文件、跨组路径、重复图、相机顺序或哈希异常。无清单的中断目录不得交付。清单与参考图已释放，临时副本与检查拼版不入库。
