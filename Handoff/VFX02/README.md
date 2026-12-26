> **当前交付见 [R2 v0.3 接入、实拍和验证](R2/README.md)。** 下文为 b2ca155 的 v0.2 记录，原版复跑需使用该提交的资产和脚本。新版本使用 R2/Run.ps1。

# VFX-02 · 后山修炼 v0.2

2026-12-27 · 特效设计 · 第一章第 1 关 1-3 · 待验收。PM-13 登记基准 4fe20e0，工作树开工 HEAD 71db884。主工程直接使用 [七项资产](../../Content/Doupo/VFX/VFX01/)，同名入口覆盖范围仅限本任务目录。[原独立工程](../VFX01/README.md) 保留。无新增 User 参数，无共享母材质、碰撞或判定修改。

## CL-11 接入

包目录为 /Game/Doupo/VFX/VFX01/。组件局部 +X 为发射轴，单位厘米。三个 NS 各一个轻量发射器、一个速度对齐 Sprite 渲染器，单次、确定性。时长为末次发射加最大寿命，不能用来驱动玩法结算。客户端 C++ 使用 Niagara 类型时由 CL-11 给模块加 Niagara 依赖。运行时保持系统硬引用或显式烹饪目录，独立工程验证没有覆盖打包。

| 客户端已确认事件 | 系统与放置 | 发射数 / 粒子结束上限 |
| --- | --- | --- |
| 吸掌获准起手 | NS_Qi 跟随右掌，前移约 8 cm，沿出招方向。薄荷绿短弧向掌前收拢，冷却或缺气拒绝时不播 | 24 / 0.180 s |
| 实际开始移动木桩 | NS_Pull 固定在起始桩近侧，高约 110 cm，+X 朝人，沿牵引方向拉出短迹。同时显示 M_PullThread | 21 / 0.103 s |
| 八极崩前冲后确认命中 | NS_Impact 在实际接触侧向外约 3 cm，+X 沿攻击方向。琥珀色短芒两批相隔 12 ms，形成一次局部冲击。独立命中也播放，落空不播 | 34 / 0.210 s |

- M_PullThread 用引擎 BasicShapes/Cylinder，禁碰撞、投影和导航影响。每帧更新掌面与当前桩近侧之间的中点，局部 Z 沿连线，缩放 (0.019, 0.019, 两端距离 / 100)。端点重合直接隐藏。手端留在掌面内侧约 2 cm，避免可见断口。线和粒子共同启动，细线单独追踪行程。
- [GD-06](../../docs/design/GD-06.md) B4 的理论战斗秒为 0 起手、0.18 开拉、0.283125 抵达、0.383125 最早起第二招、0.663125 确认命中。实际根据事件启动。贴身吸掌只保留起手和客户端普通命中反馈。标准距离 550 到 220，最长距离 800 到 220 时行程 0.18125 s，短迹先消退，线保留至结束。只拉 1 cm 时即使同帧到位也立即断线。到位不冒用八极崩爆点。
- 每个角色预建三个可重用组件，AutoActivate 和 AutoDestroy 关闭。用轮次、动作序号、事件类型去重。启动前定位、恢复可见并 Activate(true)。同一次命中不叠播。粒子按战斗时间，若世界已缩放则不叠乘顿帧倍率。反馈不写入相机、时钟或输入。降低闪光时允许关闭额外粒子，保留牵引线与客户端命中标记。
- **同帧终止**。到位、阻断、取消都先隐藏线和 NS_Pull，再对持有的组件调用 DeactivateImmediate()。取消起手同样停 NS_Qi。F5、重开或 EndPlay 先使旧轮次失效，清待处理事件，隐藏线及所有组件并立即停用。复用前恢复可见，销毁角色时释放组件。仅 Deactivate() 允许尾粒子存活，固定年龄预览尤其容易残留。UE Python 未暴露 DeactivateImmediate，试验用隐藏、切回 TickDeltaTime、停发和手动推进排空作验证，客户端无需手动快进。
- 依赖 M_QiStroke、M_PullStroke、M_ImpactStroke 随三个系统一并交接。四份材质均局限于本任务。主美审色，TA 复核材质兼容，CL-11 接入，GD-07 对照命中、失败与复练用例。

## 月夜可读性

依据 [萧炎 · 少年期 · 青衣 v01](../../SourceArt/Characters/XiaoYan/Teen/QingYi/Concept/XiaoYan_Teen_QingYi_Concept_v01.png) 和 [C「月下独练」v01](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png)，按青衣、浅袖、金腰带、暖木靶、冷蓝林地搭建独立三维配色与遮挡试台。只使用引擎基础体，未使用废弃角色。下图为 UE 实拍，正式角色、山景与动作仍须集成复测。

| 掌前 25 ms | 掌前 118 ms | 牵引 35 ms | 牵引 75 ms |
| --- | --- | --- | --- |
| ![起势](Shots/01_Qi_side.png) | ![聚拢](Shots/02_Qi_side.png) | ![起拉](Shots/03_Pull_side.png) | ![收短](Shots/04_Pull_side.png) |
| 到位断开 | 命中 48 ms | 命中 135 ms | 出生直接按 2 落空 |
| ![断开](Shots/05_Arrive_side.png) | ![桩面](Shots/06_Impact_side.png) | ![衰减](Shots/07_Impact_side.png) | ![无爆点](Shots/08_Miss_free.png) |
| 自由牵引 | 同位中断 | 自由冲击 | 复位 |
| ![牵引](Shots/09_Pull_free.png) | ![中断](Shots/10_Interrupt_free.png) | ![自由](Shots/11_Impact_free.png) | ![清空](Shots/12_Reset_free.png) |
| 锁定牵引 | 锁定冲击 | 仅对照右偏 95 cm | 自由聚气 |
| ![锁定](Shots/13_Pull_lock.png) | ![头部遮挡](Shots/14_Impact_lock.png) | ![偏移](Shots/15_Impact_offset.png) | ![袖口](Shots/16_Qi_free.png) |

自由机位肩偏 45 cm、臂长 480 cm、俯角 14°，锁定臂长 580 cm，FOV 68°。头部挡住近身爆点左缘，右侧短芒仍可见。右偏 95 cm 的试拍可见更多木桩接触面，仅供客户端对照，未修改主镜头。前冲后中心距 170 cm，手与桩的实际空隙保留，需与正式拳路一起看。青绿光与青衣靠亮度、运动方向区分，命中靠尖角和向外散射区分。无全屏闪白、额外点光或震屏。

## 本地复跑

在本目录用 PowerShell 运行。Run.ps1 默认仅校验发行资产并复制到忽略的独立工程 Content，拒绝覆盖本地异版。执行 Prepare 后可打开 [MoonLab](MoonLab.uproject) 检查单项。离屏运行临时搭景，不保存地图。UE 路径可用 -UE 指定。完整复测会更新本目录截图和 JSON，需 Python 3、Pillow、NumPy 和 OpenCV。

~~~powershell
./Run.ps1 -Mode Prepare
./Run.ps1 -Mode All
~~~

- Verify 执行 DataValidation 和 [资产读回](probe.py)。Preview 调用 [试台](scene.py) 与 [固定年龄拍摄](stage.py)。Replay 调用 [事件夹具](replay.py)。Bench 调用 [离屏采样](bench.py)。完整复测最后用 [指标脚本](metrics.py) 复算像素变化与最近 18 份 CSV。原始缓存、日志和 HDR 留在本地 Saved。
- [制作脚本](build.py) 只供特效岗在独立副本重建。初始输入为 VFX-01 三个同名系统，使用 UE PythonScript commandlet 改写试台本地副本。验收无需运行制作脚本。交接的资产及截图已释放。

## 2026-12-27 自测记录

[验证日志节选](validation.txt) · [读回与 SHA-256](verification.json) · [事件样本](replay.json) · [组件和时间](timings.json) · [截图与 CSV 统计](metrics.json)

- unreal-niagara 检查了 UE 5.8 DataValidation、材质编译、渲染器引用、单次发射和固定包围盒。三套粒子在推进 2 秒后均不再活动。首轮牵引着色器关键字冲突已修复，最终验证命令 0 错误、0 警告。离屏编辑器启动仍有 13 条 LogAutomationTest Condition failed，发生在本任务脚本前，原因未验。截图、回放和采样均独立检查完成标记和退出状态。
- game-feel 检查了掌面连接、接触侧、技能分级和清理。21 帧逐项断言可见组件与活动组件一致。30/60 Hz 合成步长各三轮成功夹具及一次中断分支，共 54 个事件样本，反复使用同三个组件，结束均归零。30 ms 重复命中与旧轮回调模拟为上游已过滤，未验证客户端去重逻辑。自由机位牵引与中断、命中与同位无特效分别有 0.087% 和 0.075% 像素任一通道变化超过 16/255，变化区未出现三通道同时超过 240 的像素。仅代表这两个采样时刻。
- performance-optimization 使用 RTX 5060、D3D12 SM5、UE 5.8 WindowsEditor，关闭 VSync 与显式帧率上限。SceneCapture2D 每帧强制渲染 960×540，固定自由机位，按 70 / 55 / 48 ms 粒子年龄分别做三轮关闭与开启对照。18 份 CSV 各 180 帧，共 3240 帧。首轮 HDR 差分确认三种效果确实进画面。下表单位是毫秒，均值取三轮均值，P95 取三轮中最高值。

| 效果 | 关闭 GPU 均值 | 开启 GPU 均值 | 均值增加 | 开启 GPU P95 |
| --- | ---: | ---: | ---: | ---: |
| 掌前 | 0.604 | 0.704 | 0.100 | 0.734 |
| 牵引含细线 | 0.600 | 0.716 | 0.116 | 0.749 |
| 八极崩 | 0.600 | 0.716 | 0.116 | 0.747 |

整帧最高组 P95 为 15.848 ms。编辑器帧间隔集中在 8.33 ms 附近，GameThreadTime 出现 1503.348 ms 固定读数，与实测帧间隔冲突，CPU 分项不可用。上述 GPU 差值仅作试台量级参考。主工程仍需在目标分辨率实测首次加载、移动中开销、Game/Draw/GPU、30/60 FPS 各三轮、真实顿帧、F5 同帧取消与回收。60/30 FPS 整帧参考预算为 16.67 / 33.33 ms。
