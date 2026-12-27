# ART-29 · 萧炎 · 少年期 · 青衣 · 两姿试绑交接

第一章第一关 1-3 萧家后山。交 TA-10、主美和制作人复核。限项目内部试绑与审形。源文件已释放，只在副本上做绑定。公共骨架、UE 资源未改。

| 版本 | 接手文件 | 量测与外观 |
| --- | --- | --- |
| A 姿 c902ffd | [编辑源](FitA/QY_A.blend) · [锁序三角件](FitA/QY_A_Tri.blend) · [分件说明](FitA/README.md) | [分件与摘要](FitA/fit.json) · [复验](FitA/validation.json) · [六向](FitA/Views.png) · [自由和越肩](FitA/Camera.png) · [指节与衣装](FitA/Details.png) |
| 自然姿 | [编辑源](Natural/QY_Natural.blend) | [分件与摘要](Natural/fit.json) · [复验](Natural/validation.json) · [六向](Natural/Views.png) · [自由和越肩](Natural/Camera.png) · [指节与衣装](Natural/Details.png) |

![A 姿六角度同光](FitA/Views.png)

## 来源和实际采用

- [全身原件](../Full_v01/Received/original.glb) 来自 603bb1d。本次保留原躯干、青衣交领、卷袖、前后摆、腰封、左带尾、裤腿、靴口、靴、腕掌及其轮廓。按几何和颜色分区，增加衣料切边内折与掌端补面。袖与腋下、前后摆侧口和带尾为独立面区，留口在试绑后调整。复制原 UV 作为投射参考，新增内折、指节、戒绳和单色眼部 UV 尚需整理。三张身图和三张头图均内嵌。
- 头部来源 ART-28 fbd4881 的 `Head_v01/Edit02/HeadStudy.blend`。弃用全身原头，导入修订头全套眼控、眉嘴、原发根与亮面。下移颈底过渡至上胸，颈根以局部重叠接缝试装。不可整件刚性跟随 head。自然姿与 A 姿保留相同眼部接口，无新增公共骨。
- 原手在四指末端粘合。保留腕掌，在掌指交界修口，依自然掌宽和弯向做十指独立环线、三段顶点组及 Flex_L/R 试弯，含放松、半弯、弯曲、复位。弯指键目前是粗模运动范围，尚需 TA 验拳峰和拇指，再定握拳。戒由独立中空环与穿过环孔的双绳代替胸口贴图，环中心线半径 11.8 mm，截面半径 2.8 mm。原图旧戒区在胸前以局部肤色覆盖。
- 原始放松姿为工坊 GLB，自然姿是拆件并换头后的对照。两份使用相同拓扑来源。A 姿对前臂和手使用腕心锚定的刚体旋转和平移，肘上渐变到肩部变换，未横向拉长掌指。转换后手指形态只作为活动性预演。QY_01 参考骨不缩放。

## 自测与未验

- Blender 5.3.0 米制、Z 上、面朝 −Y。两姿各 60 网格，A 姿 300,426 三角面。全部复开校验，18 个非空形态通道、6 张内嵌图，全部物体有 UV，零面积三角形计数 0。锁序件的逐件世界坐标顶点摘要、三角索引摘要通过。重建时补边与掌端的 Blender 面序可能变化，10 件索引摘要曾与重建不同，顶点坐标摘要相同。**绑定使用已提交的三角件及其 triangle_lock，勿用重新生成的模型替换。**
- 自然姿左右腕横距 25.30、25.28 cm，A 姿为 43.39、43.37 cm，目标 43.5。肩、肘、腕、膝、踝在目标高度 ±6 mm 区间取分件包围盒中点，距对应参考点均在 1 cm 内，只说明截面对位。靴底左 0，右 +0.033 mm。静止两姿的头领、戒绳和戒与上衣 BVH 相交对数均为 0。未以此推定全身无自交。
- 试验用头轴 (0,−8,1515) mm。模拟 ±45° 转头、±20° 俯仰、肩端抬 30 mm 与组合共 11 姿。第一组颈根从 1411 至 1515 mm 混合，左转 46 对、左转低头 36 对相交，其余 0。颈根随动过多时碰到后领，组合低头时下颌碰到前领。供 TA 复测的第二组把颈根过渡改为 1466 至 1515 mm，半径 55 至 72 mm 过渡到刚性头部，低头转向时局部前领压低最多 12 mm，11 姿均为 0。具体公式见 [verify.py](../verify.py) 的 head_sweep。仅内存几何预演，未写入模型和公共骨架，**必须在实际绑定上复测**。
- 机位固定，六向基础色和灰模 880×1200，自由和越肩 1280×800，局部 640²。create-game-assets 检查两姿 47 张图及六张拼版。自然姿右拇指改从 18° 观察，避开前摆。越肩只验后发、领缘和肩袖。仍可看见颈胸肤色交界、腋下折角、手腕及指根台阶，需结合揽拳、抬臂、抬膝、转头实测针对性返修。胸口旧绳印、领缘微小杂色、低模预算、正式 UV、烘焙和 UE 均未验收。

## 离线复验

ART-29 工作树根运行。未打开工坊、未触发推理。以下命令仅要求已有本地 LFS 文件和 Blender。重建需要两份授权源，第二参数可替换为 fbd4881 对应的同摘要本地路径。

~~~powershell
$d = 'SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART29'
$opts = @('--background','--factory-startup','--offline-mode','-t','6','--python-exit-code','1')
$bl = 'D:/Softwares/blender/blender.exe'
& $bl @opts --python "$d/verify.py" -- "$d/Assembly/FitA" Saved/ART29/CheckFit.json
& $bl @opts --python "$d/verify.py" -- "$d/Assembly/Natural" Saved/ART29/CheckNatural.json
$head = '../ART-28/SourceArt/Characters/XiaoYan/Teen/QingYi/Model/ART28/Head_v01/Edit02/HeadStudy.blend'
& $bl @opts --python "$d/assemble.py" -- "$d/Full_v01/Received/original.glb" $head Saved/ART29/Rebuild
~~~
