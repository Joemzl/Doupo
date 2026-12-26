# 后山整合复验

PM-17，Windows + UE 5.8.4，Python 3.10 以上，仅用标准库。从工作树根目录执行。关闭使用该工程的编辑器，同一个工作区内串行运行，保留不同工作区的验证路径。

```powershell
python -I -X utf8 Tools/QA/PM17/verify.py --build --review --profile --pie-cycles 10
```

- 默认执行八项自动化、UE 数据验证、编辑器默认地图与两次渲染 PIE、30 和 60 Hz 标准回放以及两档专项检查。Practice 在 30、60、120 Hz 复验断拳、接招超时和同轮补练。日志须出现完整的关卡、青衣、八段基础动作、四套特效、牵引和地波。测试键由 PIE 模拟输入注入。原编辑器、两轮出生和成功截图分别留档。
- `--build` 先编译 Development Editor。省略时需已有匹配的本机模块。引擎路径可传 `--engine` 指向 Engine 文件夹。
- 各次运行须加载左移、右移和后跑。八项自动化另查斗气 19/20、29/30 门槛与封顶，以及挥空后第一次连段剩余拳次不计入新三拳。
- 编辑器测试还会检查当前场景三盏方向光中只有一盏拥有最高前向着色优先级。复核 `Editor-30/Editor/Editor.bmp` 原始首屏时，应能看到完整弯月，画面中央无多主光竞争提示。玩家起点、体积线框等编辑辅助图标在 PIE 中自动隐藏。离屏编辑器启动时显式指定窗口大小，避免新工作树在没有上次分辨率记录时得到 0×0 视口。默认窗口 1280×720。实际停靠视口会小一些，尺寸查 `M1EditorShot size`。
- PM-20 的 `--pie-cycles N` 让每个有渲染的 PIE 会话完成 N 轮，默认 1 次，最大 20 次。大于 1 时，同一名玩家反复完成自由连招和教学。每轮在起拳后、自由连招命中后、闪避中、教学成功后按住左键这四种状态分别触发 F5。每次检查原始角色、单场景层、唯一活动靶位置、四个 Niagara 组件、牵引线、地波、伤害、冷却、缓存和锁定。日志逐轮记录 `M1Cycle`，保留各会话首次出生和最后一次成功的图。只跑此项可在编译后用 `./Tools/M1/Training.ps1 -Mode Editor -PIECycles 10`。检查覆盖场景与玩法状态，不测进程内存泄漏。
- `--review` 增加无界面取景、自由镜头、20 组专项机位、双帧率绕岩、锁定与自由后闪、玩家视角命中及无特效侧拍。以 1024×768、1680×720、854×480、656×430 及 400×260 保留带界面原帧。重点看窄窗口中自由练习、H、F5、三拳计数、技能和资源提示是否分离。
- `--profile` 在 1920×1080 固定步长 60 Hz 下单独跑三次，另加一次关闭特效的对照。采样时不要并行渲染。墙钟、游戏线程、绘制线程和 GPU 时间分别记录，不能相加。截图和录像期间的开销另计。

## PM-21 当前参数的边界

[Boundaries](../../../Source/Doupo/Private/Training/TrainingBoundaryTests.cpp) 以 108 cm 止步、82 cm 徒手范围运行。每次输入按 30、60、120 Hz 分段推进，在输入时刻缩短最后一步。时窗验证取规则时钟，独立于画面帧率和设备延迟。

- 每档 2 种模式 × 5 种时机 × 5 种按法。牵引途中、到位顿帧、八极崩前摇、闪避中、站在原桩位分别按复位，单按或同帧加 H、闪避、八极崩、左键按下。两秒内不再输入，确认不会自行续招。左键的按住及松开另有 PM-20 的控制器模拟。走过旧桩位后再等 30 秒检查木桩位置。
- 正向闪避前移 442 cm。出拳前摇和命中段不能闪避，后摇可闪并清除已缓存的下一拳。只查角色状态，木桩没有攻击，不能由此确认受击免伤。
- 吸掌测试 220/221、800/801 cm，偏角 25°/26°，直线遮挡和牵引途中受阻。接招用到位后 1.00 和 1.01 战斗秒起手，另查提前输入过期、顿帧输入与覆盖。各档都要求三个缓存用例通过。
- [Audit](../../../Source/Doupo/Private/Training/TrainingAudit.cpp) 在原有 19 个机位后追加 Punch141。60 Hz 的 Punch140 结算距离 108 cm，命中 25。Punch141 结算距离 109 cm，挥空。核对伤害、命中特效和日志，保持眨眼组三张图的原始编号。

## 证据目录

首次打印的 `Saved/M1/Evidence/<UTC时间>/` 存本轮独立日志与截图。中途返回非零时查最后一个子目录的 Process.txt 和对应日志。通过所有项目后才写 Verification.json，保留提交、输入改动计数、每项原始日志和 Process.txt 的 SHA-256、UE 进程退出码、帧号和实测帧耗。Validation 直接读取 UE 返回值。其余模式在 Training.ps1 内紧跟 UE 命令读取退出码，按模式写入 `M1EngineExit`，复验同时要求脚本成功。使用发布记录时应对应实际提交，并核对输入改动数。原始日志包含本机路径，仅留本地。

正式复验使用同一提交和同一编译结果，完成 [PM-16](../PM16/README.md) 的补练两档录制，再用[策划工具](../../../docs/qa/GD-07/PM18.md)独立核验落点、时刻、镜头、短闪曲线、三段锁定移动和补练。PM-21 起同时保留 `--boundaries` 和 `--strict-practice`，旧检查使用早期匀速闪避的落点。

```powershell
$batch = (Get-ChildItem Saved/M1/Evidence -Directory | Sort-Object Name -Descending | Select-Object -First 1).FullName
python -I Tools/QA/PM16/capture.py --practice --fps 30 --width 1280 --height 720
python -I Tools/QA/PM16/capture.py --practice --fps 60 --width 1280 --height 720
python -X utf8 -B Tools/QA/GD07/suite.py $batch --strict-practice --practice-root Saved/M1 --dodge --rocks --boundaries
```

离屏跑批使用静音，设备听感和真人手感需单独验证。
