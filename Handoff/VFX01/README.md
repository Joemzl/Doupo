# VFX-01 · 后山双招技术样例 v0.1

2026-12-26 · 特效设计 · 待验收。独立 [QiLab 工程](QiLab.uproject)，UE 5.8，基于工作区 [GD-06 v0.1](../../docs/design/GD-06.md) 第 4 节、B4、B6 和参数 0.1.0。仅一个占位人、一根活动桩。青绿斗气和琥珀冲击待主美审核。未修改共享母材质、玩法地图或判定。

## UE 实拍

| 起手 85 ms | 开拉后 35 ms | 开拉后 75 ms |
| --- | --- | --- |
| ![掌前短促聚气](Shots/1_Qi.png) | ![桩向左移动](Shots/2_Pull.png) | ![牵引线缩短](Shots/3_Pull.png) |
| 命中后 55 ms | 命中后 140 ms | 出生直接按 2 落空对照 |
| ![接触侧爆点](Shots/4_Impact.png) | ![向外散开](Shots/5_Impact.png) | ![无命中爆点](Shots/6_Miss.png) |
| 越肩牵引 55 ms | 到位断线 | 越肩冲击 55 ms |
| ![牵引](Shots/7_Pull.png) | ![断线](Shots/9_Arrive.png) | ![头部部分遮挡](Shots/8_Impact.png) |

侧视可辨牵引向掌心收缩和冲击从桩面散开。自由越肩按 FOV 68°、右偏 45 cm、臂长 480 cm、俯角 14° 试拍，头部遮住部分爆心，仍能看到右上方散射。正式角色、袖口、锁定标记与山景亮度需合并复核。占位手未做触靶动画。到位图仅检查断线，落空图仅检查无爆点。

## 客户端接入

从 Content/Doupo/VFX/VFX01 整目录迁移四个已释放资产。三个系统均为引擎 DirectionalBurstLightweight 派生的独立单次系统，默认局部 +X 为发射轴。时间用战斗秒，下面的上限取末次发射加最长粒子寿命，组件回收另走完成回调。以客户端已确认的事件驱动，按轮次和动作实例去重。

| 事件 | 表现与挂点 | 单次发射总数 | 粒子结束上限 |
| --- | --- | --- | --- |
| 吸掌获准起手 | NS_Qi 挂右掌前方，朝出招方向。拒绝输入不播 | 30 | 0.180 s |
| 有效牵引开始 | NS_Pull 在起始桩面固定发射一次，+X 向人。同步显示细线 | 27 | 0.103 s |
| 八极崩命中 | NS_Impact 在前冲后确认的接触侧世界坐标播一次。打空不播 | 48 | 0.210 s |

- 细线用无碰撞、无投影的引擎 Cylinder 和独立 M_PullThread。每帧取掌前与活动桩近侧两点，中点定位，局部 Z 沿连线，缩放 (0.019, 0.019, 两点厘米距 / 100)。示例掌前 (16,268,116)，桩近侧 (0,桩 Y+26,110)。实机按接触方向换算。线段更新见 [preview.py](preview.py) 的 place。
- B4 理论时刻从按 1 算起。0.18 开拉，330 cm / 3200 cm/s 后于 0.283125 到位断线并交吸掌命中反馈。最早 0.383125 起第二招，前摇 0.28 后前冲 50 cm，中心距 170 cm，0.663125 确认命中才爆发。顿帧按 GD-06 战斗倍率 0.05 统一推进，客户端避免重复缩放。
- 不用粒子寿命决定牵引结束。短行程到位或受阻当帧隐藏细线并立即停止 NS_Pull，长行程保留细线到实际结束。近身、拉空不连线。近身吸掌可有普通反馈。插闪后独立八极崩若命中仍有爆点，连招资格由玩法层判断。F5 清空所有实例和旧轮回调。失败提示、伤害、震屏与顿帧归客户端。

## 复查与性能范围

在本目录用 PowerShell 运行。预览临时生成场景并覆盖 Shots 下九张同名图片，不保存地图。打开工程可分别搜索 NS_Qi、NS_Pull、NS_Impact。仅重建副本时才需用 [build_fx.py](build_fx.py) 替换第一条命令的 probe.py，重建会写入资产。

~~~powershell
$ue = 'D:\Softwares\Epic Game\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project = "$PWD\QiLab.uproject"
$flags = @('-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities')
& $ue $project @flags -run=pythonscript -nullrhi -NoShaderCompile "-script=$PWD\probe.py"
& $ue $project @flags -RenderOffscreen -NoRestoreOpenAssets -NoLoadStartupPackages -NoTextureStreaming -windowed -ResX=960 -ResY=540 -NoScreenMessages "-ExecutePythonScript=$PWD\preview.py"
~~~

- [读回脚本](probe.py) 通过，见 [资产校验、发射表和 B4 复算](verification.json)。每系统一个轻量发射器、一个渲染器，标准一轮合计发射 105 粒，单次最多 48 粒，牵引另有一根动态细线。此为资产配置统计。
- D3D12 离屏 960×540，按指定年龄推进并人工核对九帧。首轮因未显式推进模拟而未拍到粒子，退出时 Python 插件异常。补显式推进并在退出前释放引用，后两轮正常退出。编辑器启动阶段仍有 LogAutomationTest 的 Condition failed，发生在预览脚本执行之前，未定位原因。
- 未测 PIE、打包、GPU/CPU 毫秒、透明过绘及客户端真实事件。CL-07 接入后对照 B4、B6、C1、C2，在同机同视角开关特效，30/60 FPS 各三轮记录 Niagara 实例数、Game/GPU 帧耗、顿帧、受阻、贴身与 F5 残留。主美审颜色和遮挡，TA 核兼容，主策划组织复练。
