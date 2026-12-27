# 后山修炼 · 19 项证据交接

**采集预备，正式候选待指定。** 主策划 / QA 维护本页，客户端采集原件，制作人从 `Handoff/M1/README.md` 汇总。遵循 [M1 验收单](../../../docs/qa/M1_ACCEPTANCE.md) 和 [GD-06 第 5 节](../../../docs/design/GD-06.md#5验收用例与交接) 全部正反例。下表只列如何找证，技术演练另放页尾。未通过 0，受阻 0，未验 19，待用户确认 0，通过 0。单项取这五档中最靠前的状态。

## 同版归档

正式批次待填。记录关卡分支、40 位提交、工作树状态、UE 版本、机器与驱动、画幅、画质和实测帧耗。保存 `Build-<id>.json`、构建日志、DLL 摘要、配置原字节、青衣 CL05Nape 两份 LF 清单与 74 包。每场保留完整启动行、同场地图、`M1Origin/Binary/Run/HillCourt/Sources/SourcePolicy/Start/Ready`、退出和异常。核对 `run`、`receipt`、实读 16 项、`official=1`、63 段动作，清点试装开关与 Saved 依赖。正式运行不能靠旧试件启动。固定专项有辅助的要单列，不能补签普通入口或实时场次。

回填时在原行把定位补成「相对日志路径和行号、run、Hz、round/id、帧区间、原帧或影片时间、差异与接手人」。失败保留前后帧和重试轮。同一文件内多次 PIE 按所属 `M1Run` 分段，不能只查整份日志中有无关键字。事件 `t` 为战斗秒，`real` 为真实秒，每轮独立归零。跨轮以帧号和输入序列关联。

- **规则** 用 `Automation.log` 和 `EnglishCI.log`。按测试名、`hz=30/60/120`、`case`、`seq` 读 `M1Proof` 和 `M1ProofEvent`。另存渲染 PIE 截图、分辨率与同场日志。NullRHI 不提供画面。
- **固定** 用 `Replay-30/60.log` 和 `Motion-30/60.log`。下表 M 后数字为 39 段标准 Motion 的零基槽号，取各自 `M1Case first…last` 和实际 `round`，名义首帧为槽号 × 2 × Hz。专项重排槽位时按本场日志重新定位。画面另配同版渲染场，核对其自身按键、事件及帧号。
- **原帧** 用同场 `M1Shot frame=f` 找 `M1_{f:05d}.png`，逐帧序列或录像保留源目录和帧表。抽拍缺帧写缺证，不能插值补图。实时按 CSV 的 PTS、偏移及原帧摘要找画面。录音、引擎音效事件和真人听感分列。
- **入口** A 是正常渲染编辑器当前视口 Play 零输入，B 是独立离屏编辑器自动键鼠。两场各自保留 `Receipt-Editor-<run>.json`、`QA02Slate` 外置实例号、插件 DLL 摘要和原帧，不能合并成普通键鼠教学。默认 Play、前台 Slate、AutoPIE、独立 `-game`、Realtime 各记来源。真人理解与手感由用户确认。

## 19 项主表

| 项 | 原日志与轮次索引 | 原帧、反例和验法 | 正式状态 |
| --- | --- | --- | --- |
| A1 出生 | A 场 r1 初始 Reset、Start、Ready、QA02Passive、Readback。另看 M20 和普通 PIE | A 的 Frame0 与转镜、锁定、解锁连续帧。人桩各一、脚底齐地、d550，核实眼位、光学 yaw、跟靶和解锁恢复，不能只对名义坐标 | 未验 |
| A2 边界 | 规则 M1Lap、M1Path、M1Seam、M1Approach/Exit，M13/14/24/25/29，ResetProof case 1 | R546 双向绕岩、向外走闪、向桩闪。人心半径 ≤560、距桩 ≥66，穿过移桩后的空位。看左岩缩臂解除、窄窗、斜闪及连续反向回正 | 未验 |
| A3 标准牵引 | 规则 A3.Second，ResetProof r1 case −1 offset 0/1/2 与两次 PullStart、Arrive、Hit | 出生 P 不动，靶 Y 从 −200 到 130，首拉只中一次。退开等冷却，第二拉从 130 到 340，检查两次停点和断线 | 未验 |
| A4 复位 | ResetProof 六个切点见下，规则 M1Retry 两模式和渲染 M1World，M12/27/30–33 | 逐个查切前、F5 同帧、次帧按 1、半秒后。清旧锁定、空中、顿帧、资源、连招、缓存、镜头和特效，靶仍唯一 | 未验 |
| B1 三拳 | M17 正对 140，Replay 教学轮三次 Start/Hit，规则 B1.Timeout、M1Limits | 25/55/100 累计，扣除自然恢复后回气 +32。查三段最早续按 0.48/0.47/0.67，背向挥空无回气，超时回首拳 | 未验 |
| B2 闪避 | 规则 B2.Window/Cooldown/Buffer，PIE 第一个世界 M1KeyEdge，M7/23/35/38 | 前闪至 Y−100，锁定 140 后退到 590，无阻 0.28 秒 450。前摇、判定拒绝，后摇闪清同帧补拳。核无敌与冷却边沿，木桩不测实际免伤 | 未验 |
| B3 吸掌边界 | 规则 B3.0–7，M24/25/26，M1PullBoundary | 220 近身、221 拉 1、800 拉 580、801 空，25° 可拉、26° 空。T=(X,−530)、P=(X,20)，X115 通、75 中途止于 Y≈−382.006。另测起点遮挡。核扣 20、冷却 5 和失败无 Chain | 未验 |
| B4 成功 | Replay 自由三轮与实时逐轮，M2 另验空中派生 | 出生标准战斗秒 0.18 开拉、0.283125 到位、最早 0.383125 起崩、0.663125 命中。d170 同靶 2 击 85、扣 50、一次 Chain。崩看发力端至命中侧的短促外放 | 未验 |
| B5 时间边界 | 规则 B5 六流，逐档定位见下，另看正常吸掌提示及晚按 | 按键、保存、起招、命中分开计时。1.00/1.01 战斗秒、提前按、顿帧覆盖和超过 0.40 真实秒丢弃都要有正反例 | 未验 |
| B6 失败 | 规则 B6.Direct、M1Interrupt、M1Late，M26/34/35 | 直接崩空扣 30、冷却 7。背向、插闪、近身未拉动均无 Chain。看失败侧无命中光、震屏、顿帧或残留线 | 未验 |
| B7 资源 | M1Limits、B7.Cooldown/Qi/MissRetry，ResourceProof 46 秒四轮、M1Resource/Released | 19/20、29/30 与封顶。核空崩后重按、无冷却缺气、拒绝不再扣费或重开冷却、回气再试。核双模式提示、松键恢复及清除原帧 | 未验 |
| B8 教学 | B 场同轮 step 2–6，PIE M1KeyEdge，OmitProof r1、RetryProof、M1Approach、M1Advice | 故意挥空、断段、过期与主动打断、漏闪后补练、近距与必空不误荐、绕岩进退。H 往返保姿态资源与锁定，新走动后推进。两模式 F5、跨状态长按和完成后续练 | 未验 |
| B9 跳跃 | M2–5/12–15，M1Cross、M1C3、M1C3Air，见下方高低空组合 | Ctrl 真起跳，脚底峰值 90、滞空 0.55 战斗秒。移动、左键、1、2、贴边贴靶。顶点和落地前拒空闪与二跳，落地无补闪，新按有效。跨落地不重播、不重复收费 | 未验 |
| C1 画面与动作 | M2/25/34，三拳、空招、绕岩原速段，M1ArcEvent、M1HitPose、M1FX/FXState、M1Sole | 同步掌面、命中侧、收线、爆点和脚步。66→79 插值与两侧 3° 看第二拳停点和 30 档奇偶帧，前冲只一次，衣袖、发带和空招不能遮判定 | 未验 |
| C2 连续复练 | 两套 Realtime 同场原件，M1Walk、M1Sample、M1Event、M1Raw。另核 Doupo.Core.CombatRules | 每档一段连续教学 5 击 185，H 后自由三轮各 2 击 85，各轮 F5。核输入、帧数、双钟、逐帧摘要与实测帧率。不能拼轮或用固定步长代替 | 未验 |
| C3 拳距 | M16–19，FistProof 双机位，规则 M1Case C3、M1C3，M1ArcEvent 与 M1FistGap 分列 | 127/140/168/169 起手，对应推进后 95/108/136/137。实触中中空空。侧面无特效与越肩看接触、挥空和穿入，保留 70 对照、近距、偏角、变向和空中 | 未验 |
| C4 近身视野 | M20/21/22 各看切锁前后，M36、M1Projection、M1Lens、M1Sample | d550/220/170 × 自由和锁定，共六组。核角色、桩、手、HUD 和爆点。66 左右绕行、解锁 W/斜走/鼠标、反向闪和触岩恢复另留连续片段 | 未验 |
| C5 后闪 | M6–11/23/28/29/37，M1Retreat、M1KeyEdge，标准三拳后闪和 OmitProof 补闪分开 | 锁定、自由、受阻、接吸掌，与前闪、侧闪、无方向对照。原速侧面与越肩遮键辨向。蹬地先于质心退移，持续朝靶，对齐峰速、落脚、短撤和回架取消 | 未验 |
| C6 跳跃体验 | M0/1、JumpFollow、M1PIE Ctrl，原速连续段标升空、最高、落地、承重、续跑帧 | 自由和锁定各看原地、W+Ctrl、空中转向及出招、落地续行。同步胶囊 Z、眼高和俯仰，核脚底、袖摆和遮挡。真人操控和眩晕感另记 | 未验 |

## 关键片段与拒收条件

**A4**　ResetProof 每档共 27 条，含 A3 三条。每个 case 取 offset −1、0、1、Hz/2，逐条核对 `M1Sample`、事件及 `posts=1`。切前按状态辨认，不以时间推断。复位帧只发 Reset，脚底 (0,350,0)、桩 (0,−200)、胶囊中心 Z90、斗气 50、双钟与三冷却归零，未锁定、空闲、无竖速、旧缓存、命中、伤害或连招。下一帧第一招吸掌，半秒后仅命中一次。模式按原模式保留，特效余影与重复桩查原图。

| case | 切前实态 | 30 / 60 档 F5 帧 | 轮号变化 |
| --- | --- | --- | --- |
| 0 | 闪避中且无敌 | 214 / 428 | 2 → 3 |
| 1 | 桩已到 Y130，人站在原桩点 | 330 / 660 | 3 → 4 |
| 2 | 空中近顶点，脚底 Z > 89 | 383 / 766 | 5 → 6 |
| 3 | 牵引途中，桩 Y 介于 −200 和 130 | 441 / 882 | 7 → 8 |
| 4 | 已到位、顿帧剩余大于零 | 504 / 1008 | 9 → 10 |
| 5 | 接招八极崩前摇 | 570 / 1140 | 11 → 12 |

**B5**　每档六流。以到位 `t=0.283125` 为原点，取 Burst 的 Start，不拿 Hit 算起手。Gap100 和 Gap101 的起手分别是 1.283125 和 1.293125，真实秒为 1.330625 和 1.340625，两者都打到 85，只有前者报 Chain。Early01 在真实 0.01 秒按 2，至 0.41 到期，在 0.430625 可起招时已 Expired，不扣第二笔。Early20 途中、Early30 顿帧按 2，均在战斗 0.383125、真实 0.430625 起崩。Replace 在真实 0.30 左键、0.32 按 2，以后一键覆盖前一键，只起一次崩。保留逐次输入与余额，`M1Boundary chain=1/0` 单行不能代验。

**B8**　OmitProof 先步退并提前连招，5 击 185 时仍为第 3 步，明确缺后闪。用 `M1OmitEdge displayed` 找输入前可见图，用 `frame` 配 `M1OmitResult` 与 Start。第一帧禁止时不能催闪，下一帧允许后只启动一次，再走 step 4/5/6，同轮累计 7 击 270。PIE 另看 11 条 `M1KeyEdge`，含先按 S 后 Space 松 S、同帧按松、空格后才按 S、斜键、F5 优先、空闪拒绝、漏闪和 H/F5 恢复。留 `PIE_Edge_MissingDodge` 与 `PIE_Edge_Recovered` 原帧。实际控制器边沿不能由直接回放替代。

**B9 / C3**　查 30、60、120 Hz 两种锁定状态。起跳后 0.055 秒出拳，0.275 秒抵顶，越顶空。0.30 秒出拳，0.52 秒尚在空中，d127 低空中，d108 扫到但终点无交，d140 空。0.35 秒出拳，0.55 秒落地，0.57 秒仅判一次，d127 中、d140 空。另核 jump=0.275/0.32/0.48/0.54/0.56 的实际高度和结果，以及空中 1 到位接 2 跨落地、空中单独按 2。规则样本用精确输入时间，实拍按实际采样时刻复算。冲刺或降落不能重复结算。

- 地面 FistProof 按 `slot=16…19` 取各自 `frame` 和同号 PNG，不套 39 段长片的绝对帧号。两机位分别核 `side=0/1` 且 `noFX=1`。对齐起手后 0.22 秒，核前冲量、扇形、终点掩码及实际 Hit/Miss。110 只作初筛，168 初筛过但实触空。d141/142/143、66/82/95/108、左右 3/5/10/15°、前摇变向、岩阻另查。
- `signedCm` 是沿出拳轴移动到结构面首次接触的距离，正为分离，负为穿入。它不能独自决定命中。终点须掌面或至少两根不同手指触及实体，单指、装饰与仅扫掠均不计。测量值与侧面画面分列。FistProof 仅地面首拳，补拍低空正反例、跨落地及近身后两拳。
- C2 每档保留 `Realtime-<Hz>-<run>.log/.csv/.json/.mp4` 和 `<run>.raw`。真实走近按 W 的区间是 [1.40,2.15)，固定回放到 2.10。核每帧 input，不能用计划代替实按。记录各档帧数、实测 FPS、异常间隔、每轮首尾与 F5 同帧状态。视频封装帧率不能代替实测。

## 复查命令

从已合入 QA 工具的主工程根目录执行 PowerShell。以下仅读证据，不启动游戏。把变量指向同一批实际目录，构建 ID 与日志内的 receipt 对齐。两档实时原件须在同一目录，逐场回执放在构建 JSON 旁。脚本非零即查错，缺证提示即使退出码为零也须逐行补验。

```powershell
$Batch = 'Saved/M1/Evidence/<批次>'
$BuildFile = "$Batch/Build-<id>.json"
$Version = (Get-Content -LiteralPath $BuildFile -Raw | ConvertFrom-Json).build
$Common = @('--build',$Version,'--receipt',$BuildFile,'--params','data/combat_params.json')
$Fixed = "$Batch/<六份固定与自动化日志所在目录>"
$RT = "$Batch/<两档实时原件所在目录>"
$A = "$Batch/<A日志>.log"
$B = "$Batch/<B日志>.log"
$AF = "$Batch/<A原帧上级>/<A外置实例号>"
$BF = "$Batch/<B原帧上级>/<B外置实例号>"
python -X utf8 -B Tools/QA/M1/index.py $Fixed @Common
python -X utf8 -B Tools/QA/M1/live.py $RT @Common
python -X utf8 -B Tools/QA/M1/index.py --play-only $A --frames $AF @Common
python -X utf8 -B Tools/QA/M1/index.py --slate-offscreen $B --frames $BF @Common
python -X utf8 -B Tools/QA/M1/index.py --pie "$Batch/<普通PIE日志>.log" @Common
python -X utf8 -B Tools/QA/M1/live.py "$Batch/<B7单档日志>.log" --resource-proof --build $Version
```

- A 只认一笔初始 Reset、无 Lesson/Input/ArcEvent、无聚焦或按键，游戏视口稳定取 `Frame0.png`。B 核 18 个按下与松开边沿、`Frame0.png` 和 `Frame19.png`，同轮五步 5 击 185。两者均查 EndPIE → Stopped → 正常退出。回执分别为 PlayOnly、SlateOffscreen，均为 `unassisted=false`。没有普通 PIE 原件就保留缺项，不把 A 和 B 加在一起签。
- 普通 PIE 用 `--pie`，独立游戏用 `--player`，前台专窗自动键鼠用 `--slate` 加 `--frames`，三者分场。B7 专项对 30、60 各跑一次，只验日志逻辑。配置、回执和实物还须另核。
- 专项原日志按下列命令找实际行号。每次只选一场。按输出中的 round、id、frame，回查同场 `M1Event`、`M1Sample`、`M1ArcEvent` 和截图。B5 用 seq 对齐，OmitEdge 同时查 displayed 帧。输入前状态与结算后状态不得互换。

```powershell
$Log = "$Batch/<单场专项>.log"
Select-String -LiteralPath $Log -Pattern 'Display: M1(ResetProof|OmitEdge|OmitResult|FistGap|AirTake|AirResolve|FirstRetreat|KeyEdge) ' |
    Select-Object LineNumber,Line
Select-String -LiteralPath "$Fixed/Automation.log" -Pattern 'Display: M1Proof(Event)? case=B5\.' |
    Select-Object LineNumber,Line
$Frame = 214
Select-String -LiteralPath $Log -Pattern "Display: M1(Sample|ArcEvent|Shot) frame=$Frame\b|Display: M1Event .* frame=$Frame\b" |
    Select-Object LineNumber,Line
Get-Item -LiteralPath (Join-Path "$Batch/<同场原帧目录>" ('M1_{0:00000}.png' -f $Frame))
```

## 取证演练索引 · 只用于核对接口

路径相对 `Saved/W/CL-12/Saved/CL12/`。以下开发样本跨构建且含 dirty 或试装，不计入主表。正式批次必须重新取行号、实际帧和文件摘要。

| 样本 | 复算与定位 |
| --- | --- |
| `Gate01/Suite.log` | `1a6118f`，B5 三档逐例在 L2199–2292、2872–2969、3883–3981，已用 [proof.py](../../../Tools/QA/M1/proof.py) 核 B3/B5。60 Hz 自由 d108 低空、跨落地见 L5181/5188，d127 见 L5194/5201。规则样本不含实机画面 |
| `Gate01/O30.log`、`O60.log` | 同一轮两次 Chain 分别为 f164/415、328/829。相邻拒绝和启动在 L3050–3075、4278–4300。按 `O30/M1_00169.png` 至 f172 和 `O60/M1_00340.png` 至 f343 查提示交还。终局 f479/959 只有日志定位，稀疏原帧不能当连续片 |
| `Fill01/Reset30.log`、`Reset60.log` | `662415c`。A4 六次 offset 0 分别在 L3259/4099/4526/5012/5548/6116 和 L4677/6307/7128/8050/9078/10156。上表帧号已与同名子目录的前一帧、切点和次帧对应。60 档 A3 两拉见 L2145/3933/4205 |
| `Fill02/Front30.log`、`Side30.log`、`Front60.log`、`Side60.log`、`Short30.log` | `662415c`，按同名帧目录查 30 档 f18/78/138/198、60 档 f37/157/277/397。20 处 Gap、ArcEvent、Hit/Miss 和文件名已对应。四点 signedCm 依次 −2.1851、−2.0817、+25.9182、+26.9182。70 对照的 140 虽几何相交，sector=0 仍应空 |
| `Air01/N60.txt` 与 `Air01/N60-failed.log` | **异常场，拒收**。场次 `4a29fbc0a0864b1d89846d37d3940496`，L2486 首个可后闪 f178。六组 AirResolve 在 L2938/3238/3556/3776/4138/4454，对应 f277/337/400/442/517/580，命中、空、命中、空、空、空。尽管 L6142–6143 有 Exiting 和 closed，N60.txt 的进程退出码为 −1073741819。不能据 PASS 或日志尾签证 |

正式复录时，AirProof 在前四秒留连续三拳和首个可后闪输入 `M1FirstRetreat`，随后按 `M1AirTake take=0…5` 的 round、jump、punch、actual 配同场 `M1AirResolve`、ArcEvent 和原帧。对应 127 低空、108 低空、127 跨落地、140 越顶、140 低空和 140 跨落地。缺任一视角、只给 NullRHI 或只见诊断摘要，保留相应画面缺口。每场都须另查启动器进程退出码为 0，保留失败日志，禁止以重录覆盖。

客户端交原件后由 QA 复算，动作、特效、主美和 TA 按原帧复看，制作人汇总。用户首次无口头提示试玩，单记退距与接招理解、跳跃、后闪、故意失误、F5、青衣辨识和月夜可读性。
