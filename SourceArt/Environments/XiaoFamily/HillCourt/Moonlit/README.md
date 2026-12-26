# ENV-02 · 萧家后山月夜修炼场 · R2 复验

**主光修正**　`a0f0c9c` 将月光的前向着色优先级调至 1，轮廓光和补光保留为 0。主工程 [编辑器首屏](../../../../../Handoff/M1/Editor.png) 和[两轮 PIE](../../../../../Handoff/M1/Verification.md) 已复核。[出生和拉近机位的同版灰盒实机对照](../../../../../Handoff/M1/Verification.md#出生与拉近的同机位对照)补齐两处自由镜头的布局与偏差。

**版本导航**　实机沿用本页 R2 的月夜布局，后续地貌、树冠与近岩复验见 [R6](Review/R6/README.md)。[AGE Genesis 本地复核](Workflow/README.md)记录源场景、坐标与落地流程。当前教学地图见 [CL-11](../../../../../docs/engineering/CL-11.md)。

2026-12-27 · 场景美术 · M1 第一章 1-3。以下为首版 034841b 和 R2 对照基准 fce0a46 的交接记录。

![R2 出拳近景，临时青衣与活动靶](Review/Punch.png)

## 同机位复查

[月下独练 C v01](../StyleStudy/Concept/HillCourt_C_v01.png) 为视觉基准。复验看 PM13/R2 的近景。依据 Shots-30.log 的眼位、角色与靶距离，结合 TrainingCourt.cpp 的轨道参数，在 UE 5.8.4 独立工程重拍。角色和动画取自[项目青衣副本](Review/qy.txt)。R2 基线和复验间主工程更新了 M_QY_Palette，见[基线版本](Review/Baseline/qy.txt)。灯光判断使用同材质独立开关对照。拍摄不保存人物或木靶。未加载 HUD、受击倾斜、震屏、特效和伤害字。

|参考帧|上版同机位|复验图|观察点|
|---|---|---|---|
|00015 出生|[上版](Review/Baseline/Spawn.png)|[本版](Review/Spawn.png)|月牙与院落、角色脚下对比|
|00087 拳距 98 cm|[上版](Review/Baseline/Punch.png)|[本版](Review/Punch.png)|头发与树干、拳面与绳圈|
|00189 前冲后 170 cm|[上版](Review/Baseline/Rush.png)|[本版](Review/Rush.png)|肩、袖、靶身与后方树列|

[拉近](Review/Pull.png) · [66 cm 贴近](Review/Close.png) · [锁定待机](Review/IdleLock.png) · [原关卡无靶](Review/Clear.png) · [木靶正面](Review/Detail.png) · [眺望](Review/Vista.png) · [右转](Review/East.png) · [左转](Review/West.png) · [反向](Review/Reverse.png)

**camera-systems** [机位表](Review/views.json) 使用 1280×720，R2 肩偏 100 cm、自由臂长 320、锁定 315、俯仰 −11°。用日志 X 坐标和臂长反算偏航，动作选对应关键姿势。主工程标称视场 68°，按保持 4:3 垂直视野换算 16:9 的水平视场，复现 00087 中约 x630 的靶轴和约 x467 的头部。近景用客户端 +90° 木靶偏航，红结因此偏到背侧。模型约定保持 +Y 正面。若想在出生时看见红结，可由客户端复核底座是否需要此偏航。实际动态跟随、前冲时点及贴边防穿由客户端回归。

## 改动与判断

- 林带拆成不同深度、树高和分叉位置。体积叶簇用自绘枝叶图案加低反差渐变，保留小轮廓。树皮和训练靶木纹分开。树冠从初次体积试验的 128688 面压至 83440 面，外围八向枝叶剪影另用 7776 面。
- 按 AGE Studio / Genesis [ART-10 原网格](../../ART10/HillCourt.glb) 的三岩范围切出大岩面。相邻两岩使用分离平面，脚边补草与碎石。中轴牵引区不加碎石。试摆中心和尺寸沿用 [CL-11 交接](CL-11.md)。
- [关闭轮廓光](Review/RimOff.png) 对照 [开启](Review/Punch.png)。低角度冷光选取偏航 86°、俯角 8°，不投影。出拳近景中，头发和肩背选区的蓝通道增量 P95 分别为 37 和 51，袖口为 12，手部为 9。发肩分离较明显，前臂保留较柔和的亮边。
- [核对数值](Review/comparison.json) 只比较同一相机区域的 sRGB 像素，不代表显示器实测亮度。出拳图左下地面区域的平均 RGB 由 (146,149,159) 变为 (100,121,146)，亮度编码值 P90−P10 由 87.44 降至 62.94，下降约 28%。
- 8 片灰绿叶分布在两侧场外，高约 101–234 cm。M_Breeze 按每片 UV 相位在顶点着色器中作约 7.35 秒的缓慢摆动，水平位移小于 26 cm，垂直小于 23 cm。无发光闪烁、碰撞、阴影或蓝图 Tick。见[风动 A](Review/BreezeA.png) 和[风动 B](Review/BreezeB.png)。对 360 组相位计算保守半径下界 6.48 m。无需客户端另加微粒。

## 交接与证据

流载 `/Game/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/L_Moonlit`，世界原点、恒等变换、普通非分区关卡。Z=0 圆场直径 1200 cm，仍按 [GD-06](../../../../../docs/design/GD-06.md) 试摆。10 个环境网格全部 NoCollision、3 盏可移动方向灯、1 个无界手动曝光体。无 PlayerStart、角色、固定靶、镜头或玩法。主图保留碰撞，避免重复主光与曝光。

`SM_TrainingTarget` 单独加载，底心原点，包围盒 (−26,−26,0) 到 (26,26,160) cm。木柱、绕绳、红结、双条木座、铆钉与直径 52 cm 底盘共用 M_Grain。客户端只生成一件，按靶底定位，不加 ENV-01 烘焙偏移。R2 复练镜头的靶位随角色退距变化，未改默认初位。

**create-game-assets** 自制几何、材质和程序纹理。沿用主美 ART-25 的 HillCourt_Moonlit_Ridges_120_v01.png，源图为项目 imagegen 输出，内部制作，发行授权另核。原图映射至 8192×2048 环图 x [2526,5256)、y [747,1387)，线性光域融合，月牙独立定位。地面 2048²，其余 5 张 1024²。6 张 RGB 纹理和 1 张 RGBA 枝叶剪影通过 asset_report，环图左右边列相同。[预览](Review/Swatches.png) · [尺寸和哈希](Review/textures.json)

[Blender 读回](Review/blender.json) 检查 UV、顶点色、范围和三角面。[UE 重载清单](Review/audit.json) 记录 11 个网格共 255928 三角面、零简单碰撞，10 个默认材质绑定正确。[日志摘录](Review/validation.txt) 含 11 条中间 GLB 无内嵌材质的警告，脚本在 UE 内绑定，重载后逐一核对。

**performance-optimization** [实测记录](Review/perf.json) 为 RTX 5060、UE 5.8.4、1600×900，UnrealEditor-Cmd -game -RenderOffscreen -benchmark，关闭垂直同步和帧率限制，固定模拟步长。Probe 主图使用 Always Loaded 流载环境，放置青衣出拳定帧与单靶，视点取 R2 第 87 帧。采集 840 帧，去掉前 180 帧。帧耗平均 2.76 ms、P95 5.85 ms、P99 6.35 ms，GPU 平均 1.72 ms。单机位样本低于 60 FPS 的 16.67 ms 预算。上轮未放角色，镜头不同，不据此推算环境增量。完整动态玩法、HUD 和特效叠加、连续复练、打包平台及遮挡恢复由客户端与 QA 复核。

## 复跑

在干净工作树运行 [rebuild.ps1](rebuild.ps1)，依赖 PowerShell 7、Python 3.12、NumPy、SciPy、Pillow、OpenCV、Blender 5.3 与 UE 5.8.4。生产脚本顺序为 textures、geometry、qa、readback、build、capture、compare、probe、stats。各阶段单独执行。需要主美 ART-25 绘景和上述青衣版本。优先读合并后同树资源，隔离树可只读邻树 ART-25 和主工程青衣。缺源时以已交资产直接加载。

临时 GLB、Blender 检查文件、复制的青衣、独立工程和性能 CSV 均留在 Saved/Studio。正式包仅 Moonlit 下 29 件 UE 文件，不含测试用 Probe。未提交缓存、外部角色或其他岗位文件。
