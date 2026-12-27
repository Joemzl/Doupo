# VFX-03 第一批 · M1 后山修炼特效

**交接状态**　特效设计，基线 8c17381，适用第一章 1-3，萧炎 · 少年期 · 青衣 v01 与[月下独练 C v01](../../SourceArt/Environments/XiaoFamily/HillCourt/StyleStudy/Concept/HillCourt_C_v01.png)。依据 ART-24、[GD-06](../../docs/design/GD-06.md)、[M1 验收单](../../docs/qa/M1_ACCEPTANCE.md)。确认范围仅限概念。供 CL-12 接入，独立 UE 窗口已交还，主美与 TA 待审。未动主工程代码、玩法地图、配置、公共材质、任务表和进度表。

## CL-12 先接这里

- [TrainingFX.h](../../Tools/VFX/VFX03/TrainingFX.h) 为可单独编译的 C++17 表现适配器。每人一个 Doupo::VFX03::Router。由客户端在模块引入 Niagara 并启用插件，绑定六个 Niagara 系统、一个 Cylinder 与一个 Plane。预加载强引用，进入可操作状态前检查 IsReadyToRun。预建可复用组件，关闭自动激活与自动销毁。当前基线没有旧 TrainingPawn，不能假定旧委托或 Niagara 依赖存在。
- **真实原件** 在 [VFX03Lab](Preview/VFX03Lab.uproject) 的 [Content/Doupo/VFX/VFX01](Preview/Content/Doupo/VFX/VFX01/) 中。保留 709ebc1 的四系统与六材质原始包名，仅供独立预览。[已发布联调包](../../Content/Doupo/FX/VFX03/) 路径为 /Game/Doupo/FX/VFX03/ 加下表名称，例如 /Game/Doupo/FX/VFX03/NS_Punch.NS_Punch。六系统与八材质成套合入，勿拷入旧目录。仅在本分支发布，主工程合入归制作人。
- 开局与 F5 用 Reset(NewRound)，轮号从 1 递增，先执行全部 Stop。按事件顺序调用 Event(Round, Id, Clock, Cue)，Id 取正数动作实例号，同一动作的 PullStart、Arrive、Hit 共用编号。按 (Round, Id, Cue) 去重，攻击和闪避共用递增序列，跳落独立，禁止回放旧轮。先消费 F5，丢弃该帧旧轮输入。H 不发 Reset 或 Interrupt。每帧消费完调用 Tick(Clock, Stage==Travel)。每次返回的 Change 先 Stop 再 Start，按 Bit(Slot) 处理。Stop 同帧隐藏并 DeactivateImmediate，清线、地波标量及挂点跟随。Start 设置位置、方向、缩放后 SetVisibility(true)、Activate(true)，复用同槽重置年龄。禁用特效、EndPlay、重开清全部并废弃旧回调，H 切模式不复位。
- Clock 用战斗秒。粒子用与 Clock 一致的单一时间倍率，顿帧不能乘两次。首帧检查在预热后做，若慢放时首帧缺失，再验证原型 ForceSolo 下仅对就绪的新命中系统预进 2 ms 的办法。参数见下文。Strength 是建议组件等比缩放，需在 UE 核对渲染器实际大小。若槽未发布则跳过渲染并记录一次，不用其他效果顶替。

|槽|目标名称与来源|Cue 和事件来源|定位和最长表现时间|
|---|---|---|---|
|0|NS_Qi，原件|PullWindup ← 已获准 Start + Pull|按当前伸掌与 Facing 跟随，0.180 s，24 粒|
|1|NS_Pull，原件|PullStart ← 实际开始拉动|起拉靶面向人，21 粒、0.103 s 上限，先到即停|
|2|NS_Impact，原系统改材质|HitBurst ← Hit + Burst|接触侧向外，单精灵 0.210 s，首段压紧再释放|
|3|NS_Punch，原系统改材质|HitPunch1/2/3 ← 对应实际 Hit|各一张淡金短弧 0.125 s，建议缩放 0.84 / 0.94 / 1，拳心留空|
|4|NS_Palm，新增系统|HitPull ← Hit + Pull，含近身|靶面青绿内收短弧 0.090 s，区分结算与牵引|
|5|NS_Step，新增系统|JumpTakeoff、Land、BackstepPush、BackstepPlant|实际离地、落地、后闪蹬地和落脚，各 0.145 s，缩放 0.55 / 1 / 0.76 / 0.63|
|6|M_PullThread，R7 收束气流|PullStart 至 Arrive / Blocked 或退出 Travel|随掌和活动靶面更新，独立于粒子寿命|
|7|M_GroundWave，减亮源码|仅 HitBurst|固定在该次命中靶底的地面，0.240 s|

**CL-12 参数与调用**

世界空间 cm，局部 +X 为发射朝向。NS_Pull 逐帧用 SetVariablePosition 写 User.Start（Position，手）和 User.End（Position，靶面），NS_Punch 激活前 SetVariableInt 写 User.Combo（Int32，1–3）。其余没有必传 User 参数。已在独立场景通过组件写入和读回。短粒子从初始靶面向掌面飞散，连续线由外部组件读取两个端点驱动，Combo 由调用端映射成缩放，单独设置 Niagara 变量不会自行生成网格或调整缩放。按 [scene.py](../../Tools/VFX/VFX03/scene.py) 的 place 对接，示例省略空指针和组件初始化。

~~~cpp
// Travel 内每帧。粒子仅在 PullStart 激活一次，初始位置 End，+X 指向 Start。
PullFX->SetVariablePosition(TEXT("User.Start"), Hand);
PullFX->SetVariablePosition(TEXT("User.End"), End);
const FVector Delta = End - Hand;
Thread->SetVisibility(!Delta.IsNearlyZero());
if (!Delta.IsNearlyZero())
{
    Thread->SetWorldLocationAndRotation((Hand+End)*.5, FRotationMatrix::MakeFromZ(Delta).Rotator());
    Thread->SetWorldScale3D(FVector(.36,.36,Delta.Size()*.01));
}
// 仅在 Hit+Punch 对应的 Start 位有效时执行以下片段。
PunchFX->SetVariableInt(TEXT("User.Combo"), Combo);
PunchFX->SetWorldScale3D(FVector(Change.Strength));
PunchFX->SetWorldLocationAndRotation(Contact + Normal*5., Normal.Rotation());
PunchFX->SetVisibility(true);
PunchFX->Activate(true);
~~~

**接触与中断约束**

1. 事件需携带或可同步查询世界坐标（cm）的接触点、朝外法线、掌面、Facing、桩脚与实际脚底接触点。由 TA 和动作提供当前拳面、掌面和脚挂点。使用客户端实际命中侧，爆点沿外法线偏约 2–6 cm 试拍。原型 hand_r 偏置与三拳 112.63 / 111.19 / 113.99 cm 高度不沿用。TA-10 的 QY_01 v01 是纯骨架，临时取 hand_l/r、foot_l/r 或 ball_l/r 并记日志，掌心和拳面偏移等实模校准，不拿靶中心冒充接触。退出蓄力即停跟手。起跳落脚只触发一次，落地不取消空中已成立的攻击。未离地、空闪拒绝、原地受阻、无实际蹬离或制动时不补脚纹。后闪自身必须先靠动作辨清。
2. 线用无碰撞、无阴影 BasicShapes/Cylinder，Hand 至 End 长度 L，中心取中点，局部 +Z 指向 End−Hand，缩放 (.36,.36,L/100)，零长隐藏。到位、受阻、取消当帧断线。地波用水平 BasicShapes/Plane，贴地抬高 3 cm，缩放 (2.35,2.35,1)，MID 标量 Phase=clamp((Clock−HitClock)/.24,0,1)。真实接触侧的爆点与地波分开。牵引材质 Time 仅用于纹样，行程完全跟随实际位置。
3. 起手不等于命中。拒绝、冷却、缺气、Chain、按键和动画通知不生成命中。Miss 清聚气和牵引，空招保留出招动作。近身吸掌只发获准起手和实际 HitPull，不发 PullStart。Arrive 只断线，Blocked 不发 Hit。插闪取消或异常打断发 Interrupt，先清再播真实后闪。未接成连招的独立八极崩若真实命中仍播一次。表现层不发伤害、震屏、顿帧或资源事件。

## 适用范围与验证

2026-12-27 首轮，独立 UE 5.8 Win64，按 GD-08 47ebe78、CL-12 f0c07ae、TA-10 8fa5003 对接。仅参考纯骨架挂点说明。[静音分段预览](VFX03.mp4) 9.87 秒，按战斗时间每秒 30 个样本慢放四倍，片段间插入关闭帧，末段用 17、18 同距离对照。取样以特效年龄为准，材质 Time 用编辑器时钟。由 Entry 空地图临时搭建，青色柱、球、木色靶分别代表衣服、拳面、练习桩。没有正式角色、场景、客户端移动和 HUD。

|检查|证据与结果|
|---|---|
|unreal-niagara|[原件 SHA256](sources.json) 与 709ebc1 LFS 指针及 R2、R7 记录逐个一致。Qi、Pull 复用发射配置与程序化材质，连线沿用 R7 气流，弃用旧线圈。Punch、Impact 保留单精灵和年龄曲线，重写亮心与压缩节奏，冲击精灵由 172 收到 124 cm，地波减亮。Palm、Step 从 Punch 派生新材质与寿命，脚纹改为非速度对齐。无额外项目贴图，未采用旧角色、动作、环境、游戏代码。重载验证六系统单次、确定性、粒子数和寿命上限以及三个用户参数类型，确认 14 包无旧路径依赖。[逐包结果](verification.json)|
|game-feel|[三拳首击](Shots/01_Punch_One.png)、[八极崩压缩](Shots/05_Impact_Squeeze.png)、[外放](Shots/06_Impact_Release.png)、[聚气](Shots/15_Qi_Windup.png)、[牵引](Shots/17_Pull_Travel.png)、[受阻](Shots/18_Blocked_Off.png)、[掌击](Shots/11_Palm_Hit.png)、[落地](Shots/13_Step_Land.png)。共 28 帧，逐帧断言槽位、激活、连线和波面。两秒模拟后六系统均非活动。关闭帧 12 空招与 20 重置完全一致，18 受阻与 28 重置的 RGB 任一通道差大于 16 的像素为 4，10 到位与 24 重置为 1，未见可辨残线。独立场景先隐藏并推进排空，未覆盖真实客户端同帧销毁。|
|performance-optimization|RTX 5060、D3D12 SM5、1280×720 离屏，额外 SceneCapture2D，普通拳、牵引加线、爆发加地波各三轮开关，18 段各 180 帧。[CSV 汇总](metrics.json) 每段均值及 P95，[回调和槽位](timings.json)。关闭 / 开启的整场 GPU 段均值中位数 0.561 / 0.685 ms，段 P95 中位数 0.568 / 0.701 ms。FrameTime 段均值中位数均 8.334 ms，受编辑器调度影响，不推算主工程帧率。脚纹朝向在计时后修正，未计脚纹与多招叠加。|
|运行记录|MSVC 14.44 事件测试通过。首次无界面添加端口时 NiagaraEditor 视图模型触发 MessageAssetKey 断言，改为直接写 ExposedParameters 后重建和重载通过。DataValidation 返回 0 错误 0 警告。离屏进程启动、脚本运行前记录 13 条 LogAutomationTest Condition failed，原因未定，专项脚本退出 0，未见材质编译失败。见[日志摘录](Evidence.txt)。|

## 复验与释放

- 三个独占目录交付后释放。主美审青绿与青衣、林地分离和金光亮度，TA 核准挂点，CL-12 合入后验真实事件，GD-08 核 B4、B6。制作人登记状态。新版本和地图需复测 30/60 FPS、自由与锁定、临界接触和首发加载、同帧断线、遮挡、边缘裁剪、重练及帧耗。主工程未验，真人体验待用户。
- A3 标准 550→220，开拉 0.18，0.283125 到位，0.383125 接招，0.663125 崩命中。B3 逐测 220/221/800/801、25°/26° 和擦岩截断。B4 同靶两击，B6 空放、背向、插闪、近身不误报。H 续播，F5 任意阶段中断后同帧旧事件不得复燃。C3 取 127/168/169 和空中越顶，按拳面与靶高 [0,160] 交集由客户端判定，不补判。B9/C5/C6 落地不重播，后闪蹬离、制动必须与实际位移对应。
- 从任务树根执行下列命令。仅第一条可在没有 UE 窗口时运行。后续需独占实验室，复跑会更新本地抓帧与测量文件，构建产物留在 Preview 下，不会自动替换已发布包。需 Python、NumPy、Pillow、OpenCV、ffmpeg 与 MSVC。重建可能改变包 GUID，以已提交版本与 verification.json 核对发布件。

~~~powershell
./Tools/VFX/VFX03/Test.ps1
$bin='D:/Softwares/Epic Game/UE_5.8/Engine'
$proj=(Resolve-Path Handoff/VFX03/Preview/VFX03Lab.uproject).Path
& "$bin/Build/BatchFiles/Build.bat" VFX03LabEditor Win64 Development "-Project=$proj" -WaitMutex -NoHotReloadFromIDE
$cmd="$bin/Binaries/Win64/UnrealEditor-Cmd.exe"
./Tools/VFX/VFX03/BuildLab.ps1 -EditorCmd $cmd
./Tools/VFX/VFX03/Preview.ps1 -EditorCmd $cmd
~~~
