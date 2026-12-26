# VFX-02 · R2 接入单 v0.3

2026-12-27 · 特效设计。接手 CL-11 / 制作人，主美核色。第一章 1-3 后山，青衣与月下独练 C。仅使用本工作树独立副本做验证。[资产目录](../../../Content/Doupo/VFX/VFX01/) 对应 /Game/Doupo/VFX/VFX01/，共 10 个 uasset。保留旧索引，无新 Niagara User 参数。

## 接入端必改

| FX 数组 | 系统 | 消费的已确认事件 | 开始位置、方向和时长 |
| --- | --- | --- | --- |
| 0 | NS_Qi | Start + Pull | 掌前，沿 Facing，0.180 战斗秒 |
| 1 | NS_Pull | PullStart | 起始靶面，−Axis，粒子最长 0.103 s，线跟随实际行程 |
| 2 | NS_Impact | Hit + Burst | Contact − 6 × Axis，Z 改为靶底 +117 cm，方向 −Axis，0.210 s |
| **3，追加第四项** | **NS_Punch** | **Hit + Punch1、Punch2 或 Punch3** | **Contact − 6 × Axis，Z 改为靶底 +130 cm，方向 −Axis，0.125 s** |

全部 Niagara 缩放 **(1,1,1)**，单次 Activate(true)。Axis 从人指向桩，Contact 已在桩中心向人偏 26 cm。上述高度只用于表现，别改伤害结算、HUD 定位或碰撞。普通拳使用独立淡金弧和尖芒，八极崩用金色双弧和地波。检查 FX 容器容量及清理循环覆盖第四项。每轮、动作、事件去重，未命中、近身吸掌和牵引到位均不触发拳击或重击特效。

- **吸掌**。M_PullThread 沿用 BasicShapes/Cylinder，局部 +Z 指向 End − Hand，中心 (Hand+End)/2。必须把原来的 (.019,.019,L/100) 改为 **(.36,.36,L/100)**。L 用厘米。优先用当前前伸掌面，缺骨骼数据时试台采用 P + 82 × Facing + 16 × Right + 125 × Up。桩端继续用原近侧 Z=110。半透明双螺旋顺行程缩短，短粒子显示向掌心回流。材质 Time 仅旋转纹理，行程和显隐由 Travel 控制。Arrive / Blocked / 取消当帧隐藏并 DeactivateImmediate，贴身不连。
- **地波**。单独预建 BasicShapes/Plane，水平、无碰撞、无阴影、默认隐藏。绑定 M_GroundWave 的 MID，缩放 **(2.9,2.9,1)**，位置为命中事件靶底 + (0,0,3) cm。仅 Hit + Burst 时锁定该位置并重置标量 Phase=0，再显示。逐帧 Phase=clamp((Loop.Clock−本次 C.Clock)/0.24,0,1)，到 1 立即隐藏。不要跟随命中后靶身倾斜。不加额外震屏或白闪。
- Reset、F5、EndPlay、重新开始、M1NoFX 清理或禁用全部四组件、线和地波，归零 Phase，废弃旧回调。命中系统和地波都用战斗时间。沿用 ForceSolo 和现有一次时间倍率，不重复乘 0.05。
- 初次加载建议在可输入前确认四个系统 IsReadyToRun()，避免在 Hit 时同步阻塞。冲击弧出生就有半径。若激活帧早于组件首次 Tick，需要同帧视觉时可在确认就绪且 ForceSolo 下仅对新激活的拳击/重击 AdvanceSimulation(1,0.002f) 一次，勿逐帧手动推进或重复预滚。打包时强引用新系统和地波材质。

## R2 根因与证据

只读复核制作人主树 Saved/PM13/R2/Shots、Shots-30.log、TrainingScene.cpp 和 TrainingPawn.cpp。M1Assets 记录 effects=3、line=1。实际触发分支在 ATrainingPawn::Present。

1. 帧 86、102、123 普通拳命中，旧 Fire(2,...) 只覆盖 Burst。普通拳没有 Niagara 调用，HUD 米字线移除后尤其明显。
2. 帧 288 八极崩命中，290 截图在 0.09 真实秒顿帧内，按 0.05 倍推算粒子只扩散几毫秒。原粒子从同一点散射，接触点与桩面重合，首帧只有小亮斑。新材质直接绘制有半径的弧和火花，用 ScaleColor 的红通道从 1 到 0 驱动扩大与淡出。每次仅一张面向相机的 Niagara 精灵。
3. 帧 170 开拉、173 到位，172 截图只见细线。首轮 NS_Pull 的编译完成记录在开拉后一个引擎帧，可能挤占短窗口，日志不足以证明粒子完全没运行。第二轮 275 截图时已到位，该帧本来就应断开。改为网格材质直接呈现螺旋，避免只依赖短粒子。

## 首帧与遮挡复查

在隔离 [R2Lab](R2Lab.uproject) 加载制作人 R2 的 L_Moonlit、SM_TrainingTarget、SK_XiaoYan_Teen_QingYi 和 A_QY 动作副本。UE 5.8 D3D12 SM5 离屏 1280×720，68° 视场，按 R2 眼位近似取景，未叠加 HUD。指定年龄取样不包含首次异步加载或实际客户端首个显示帧。

| 普通拳 2 ms | 普通拳 48 ms | 第 2 拳 2 ms | 第 3 拳 2 ms |
| --- | --- | --- | --- |
| ![首拳](Shots/01_Punch_Punch1.png) | ![光弧扩张](Shots/02_Punch_Punch1.png) | ![二拳](Shots/17_Punch_Punch2.png) | ![三拳](Shots/18_Punch_Punch3.png) |
| 八极崩 2 ms | 50 ms | 129 ms | 落空 |
| ![首帧](Shots/04_Impact_Burst.png) | ![地波扩张](Shots/05_Impact_Burst.png) | ![衰减](Shots/06_Impact_Burst.png) | ![无爆点](Shots/12_Miss_Burst.png) |
| 吸掌 2 ms | 41 ms | 中断 | 到位 |
| ![牵引开始](Shots/07_Pull_Pull.png) | ![双螺旋](Shots/08_Pull_Pull.png) | ![断线](Shots/11_Interrupt_Pull.png) | ![到位](Shots/10_Arrive_Pull.png) |

- **game-feel**。首轮固定 Z 110 时光弧落在第一拳下方，抬至 130 后靠近拳面。第二拳前臂遮住部分中心，弧线仍在上下可见。地波是命中反馈，不表示额外范围。普通拳、八极崩和吸掌在 2 ms 时相对同机位无特效截图，变化超过 16/255 的像素分别占 0.608%、2.782%、1.687%。这是五组定点差分中的三组，未做连续闪光安全评估。
- **unreal-niagara**。[日志节选](validation.txt) 与 [资产读回](verification.json) 覆盖四套单次系统、材质引用和可复用组件。独立工程 DataValidation 检查 42 项，0 错误、0 警告。离屏编辑器仍有启动阶段 LogAutomationTest Condition failed，出现在脚本执行前，未判定来源。22 个取样逐一核对 Active、Visible、牵引线与地波状态。[回放](replay.json) 按 30/60 Hz 合成事件步长，各三轮成功及中断、落空、普通拳、重置分支，58 个样本复用四组件，结束活动数为 0。模拟上游已拒绝重复和旧轮回调。UE Python 测试以隐藏后停发、手动排空验证回收，主工程应直接 DeactivateImmediate。

## 复跑

在已集成的仓库中运行本目录 [Run.ps1](Run.ps1) 的 -Mode All。仅有 VFX 工作树时，另传 -ArtContent 指向含 Characters 和 Environments 的 R2 Content/Doupo 绝对路径，源目录只读。Prepare 仅做哈希检查与副本准备，Verify 做数据验证和读回，Preview / Replay / Bench 分别运行截图、事件和帧耗。All 最后需要 Python 3、Pillow、NumPy、OpenCV。复跑会更新本目录证据，临时副本和缓存已忽略，不保存关卡。[制作脚本](build.py) 只用于从 v0.2 资产隔离副本重建，不是接入步骤。

待 CL-11 在主工程核对冷启动第一拳、实际触发帧、落空、阻断与 F5，检查 M1NoFX、HUD、动态目标、正式镜头和烹饪。主美核色与可读性。特效设计未修改客户端、玩法判定、动作、场景或共享母材质。

## performance-optimization · 离屏帧耗边界

[18 组 CSV 统计与像素差分](metrics.json) · [组件及回调采样](timings.json)。RTX 5060，D3D12 SM5，WindowsEditor，SceneCapture2D 1280×720 每帧渲染，关闭 VSync 和显式帧率上限。每项固定同一机位三轮关闭与开启对照，每组 180 帧，共 3240 帧。HDR 差分核对渲染目标中确实存在效果。

| 固定取样 | GPU 关闭均值 ms | 开启均值 ms | 均值差 ms | 开启后最高组 P95 ms |
| --- | ---: | ---: | ---: | ---: |
| 普通拳 2 ms | 1.091 | 1.158 | +0.067 | 1.307 |
| 牵引与螺旋 41 ms | 1.135 | 1.267 | +0.132 | 3.301 |
| 八极崩含地波 50 ms | 1.155 | 1.207 | +0.052 | 1.317 |

整帧最高组 P95 为 11.688 ms。牵引组出现波动，关闭冲击的对照组 GPU P95 也曾达 2.527 ms，不能将波动直接归因于螺旋。GameThreadTime 有 2342.575 ms 固定异常值，CPU 分项不可用。以上仅为固定取样的编辑器结果，主工程需在目标分辨率复测连续战斗帧耗和首播开销。

**释放清单**。新增 NS_Punch、M_PunchStroke、M_GroundWave，更新 NS_Impact、M_ImpactStroke、M_PullThread。其余四项沿用 v0.2。十项资产均已释放，R2Lab 的 Content 属于本地副本，不提交。
