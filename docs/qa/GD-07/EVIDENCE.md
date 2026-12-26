# GD-07 · 首版工具与证据范围

> 历史记录，仅适用于当时的版本。当前基线与命令见 [R10 复验](R10.md)。复核原版工具请使用 GD-07 提交 `d5b0993` 的对应源码。

2026-12-27 · 第一章第 1 关 1-3 · 主策划 · 基线 4fe20e0，派单提交 71db884，首版清单 769b8b9。范围见 [PM-13](../../project/M1.md)。

## 复跑方法

在含 GD-07 的本地工作树根目录用 Python 3.10+ 执行。标准库即可。[验收工具](../../../Tools/QA/GD07/verify.py) 只读本地文件，结果以 UTF-8 JSON 写至标准输出。[自测](../../../Tools/QA/GD07/test_verify.py) 使用内存样例。

```powershell
python -B Tools/QA/GD07/test_verify.py -v
python -B Tools/QA/GD07/verify.py matrix
```

- `matrix` 读取 [16 项清单](README.md) 和 [战斗配置](../../../data/combat_params.json)，列出操作、预期、证据与独立推算。所有用例状态均为 pending。A4 中的模式、时点和按键为交叉组合，先测牵引中 F5、顿帧 F5+2、闪避中 F5+H 和长按左键跨轮。B7 忽略决策瞬间之后的自然回复，比较同一时刻扣费前后值。
- `log` 对应 [VerifyClient.ps1](../../../Tools/VerifyClient.ps1) 的 UTF-8 控制台记录和 [CombatRulesTests.cpp](../../../Source/Doupo/Private/Tests/CombatRulesTests.cpp) 的测试路径。**每次只读同一次运行的完整日志和实际进程退出码。** 由集成岗按 [客户端交接](../../engineering/README.md) 完成基线回归，保留本轮日志和退出结果。若当前 PowerShell 会话刚执行完该脚本且未抛异常，可立即运行下列命令。

```powershell
$ueResult = $LASTEXITCODE
python -B Tools/QA/GD07/verify.py log Saved/ClientChecks/Core.log --exit-code $ueResult
```

已归档的日志用随附的真实退出码。未保留退出码时省略该参数，报告会标注缺证。默认要求 Doupo.Core.CombatRules 恰好成功一次。如另一份自动化日志采用同一格式，可重复传入 `--require` 指定该次运行要求的完整测试路径，显式列表会替换默认项。用例清单中 C2 的核心规则回归始终单列。

返回 0 表示生成预期成功或所选自动化记录符合条件。返回 1 表示证据不足或失败，包括所需测试缺失、重复、任一结果非 Success、完成行损坏或退出码不为零。返回 2 表示调用或文件异常。查看 tests 中的行号和 issues，回到原日志核查。工具不判断日志是否属于目标构建，需一并提交运行时间、构建哈希和原始文件。自动化通过时仍保留 `m1_acceptance=pending`。

## 已验证

| 本地范围 | 证据与结果 |
| --- | --- |
| 单元自测 | 17/17 通过，含 7 项日志解析、10 项清单与独立预期校验。对照 GD-06 的 A1–C4 编号、链接、技能参数和临界值 |
| 命令行合成样例 | 带 BOM 的成功记录加退出码 0 返回 0。成功后混入同名失败返回 1。遗漏进程退出码返回 1。文件缺失返回 2。样例仅置本树 Saved/GD07，不随提交交付 |
| 教学与自由 | 140 起手的三拳后距 108/82/66，退闪至 516。自由起点 550。两条路线的最早崩命中分别为按 1 后 0.6525 / 0.663125 战斗秒，均停在 170。详见 [计算和风险](../../design/GD-07.md) |
| game-feel | 以 30/60/144 FPS 参考演算两个间隔 30 ms 的反馈，后一次结束于 120 ms，较早的结束时刻未提前解除慢放，强度按真实时间衰减至 0。真人对顿帧、输入和闪光的感受待测 |
| camera-systems | 以 600 cm/s 直线移动 2 秒、位置系数 14、先移动后跟随计算，30/60/144 FPS 理论滞后约 33.63/38.05/40.81 cm。与离散递推解析值交叉检查。该参考不含遮挡与转向，不能作为实机合格阈值 |

## CL-11 初版回放与规则记录

本岗未启动 UE，已只读核对 CL-11 首版 d4ca936 对应的主工程日志。主地图 `/Game/Doupo/Maps/L_Training`，固定步长，reach=110，shoulder=45。客户端脚本 Replay 用 NullRHI，无画面。两个日志 M1Assets 全为 0，严格资产检查按预期拒绝。未合入青衣、月夜和正式特效，不能据此下视觉或性能结论。

| 证据文件，位于 CL-11 本树 Saved/M1 | 实际观测 | 复核范围 |
| --- | --- | --- |
| First.log 第 1895、1901、1909 行 | Doupo.Core.CombatRules 与 Doupo.M1.Training 均报告 Success，队列完成两项。跟随 300 cm/s 的 30/144 Hz 滞后 16.816/20.404 cm，符合参考 | 客户端交接报告构建和测试通过。原始进程退出码未随日志保存，离线工具保留该项缺证 |
| Replay-30.log 第 1388–1472 行 | 456 帧，教学第 185 帧连招成功，共 5 击 185。三轮自由分别在 288、354、420 帧成功，均 2 击 85 | 逐事件核对通过。无渲染的 wallAvgMs / wallP95Ms 为 0.359 / 0.653 |
| Replay-60.log 第 1388–1472 行 | 912 帧，教学第 371 帧连招成功，共 5 击 185。三轮自由分别在 576、708、840 帧成功，均 2 击 85 | 逐事件核对通过。无渲染的 wallAvgMs / wallP95Ms 为 0.307 / 0.444 |

三份原件按上表顺序的 SHA-256 如下。再次运行会覆盖同名日志，复验请标注新哈希。

```text
e03c2ece193aed2ee770c63362b45b3ed62719729d23b1bd8953ea3282ae667e
e927dbf0efd119e570c5e620542bdc05755256f2c1923e6b08ffdfc77efeba71
ad6c1a3e8e0d7d229a9599bae5346d23483fff6fa0656392181ca5664d9cac53
```

**双时钟与重置**　轮 1 教学，轮 2 F5 后切自由，轮 3–5 各从 F5 开始。三次 Punch 的命中距为 98、72、66。两档教学均退到 516，按 1 后 0.2725 到位、0.3725 起崩、0.6525 成功，余气 49.973。六轮自由以按 1 为零点，分别为 0.283125、0.383125、0.663125，终距 170。30/60 的余气 3.089/3.139 相差 0.05，对应 F5 帧不推进导致起手前约 1/60 秒的自然回复差。核对每次快照均满足 50 + 实际回气 − 消耗 + 自然回复。Hit 和 Chain 在同一刻发出，崩的顿帧从此后才计入。

## 集成版重跑

以下命令在合入 CL-11 和 GD-07、生成本轮日志后使用。先按客户端脚本 `Tools/M1/Training.ps1` 分别选 Tests 和 Replay，后者使用两档 FPS。读取实际保留的 Tests 文件与进程值，首版文件名为 First.log。缺退出码时保留待核状态。

```powershell
python -B Tools/QA/GD07/verify.py log Saved/M1/Tests-30.log --require Doupo.Core.CombatRules --require Doupo.M1.Training --exit-code $ueResult
python -B Tools/QA/GD07/replay.py Saved/M1/Replay-30.log --fps 30
python -B Tools/QA/GD07/replay.py Saved/M1/Replay-60.log --fps 60 --require-assets
python -B Tools/QA/GD07/test_replay.py Saved/M1
```

[逐轮检查](../../../Tools/QA/GD07/replay.py) 读取 M1Start、M1Assets、M1Lesson、M1Event 和 M1Result。依据首版 TrainingReplay.h 对照教学顺序、五轮事件、动作编号、时间、命中、资源、坐标与距离，检查通过返回 0，内容不符返回 1，参数或数据格式异常返回 2。时间差容许 0.00001 秒，打印坐标误差至 0.003 cm，气量误差 0.001。脚本路线变化时先对照新输入，不要把固定回放当作任意真人操作。FPS 以传入档位和 15.2 秒帧数交叉复核。默认只判日志事件。加 `--require-assets` 还要求环境、靶、角色、牵引材质各 1，动画 8，特效 3，加载计数仍不能证明视觉合格。

[负例复测](../../../Tools/QA/GD07/test_replay.py) 在内存中分别改变到位、连招、教学完成、伤害、重置斗气、距离、最终状态，另测错误帧率、拼接和空日志。本批 30/60 各 10/10 均拒绝。原始日志未改。

## 接手

制作人提供集成版本和录像后，主策划按 [16 项清单](README.md) 补齐各行的未验子项。先核 [青衣三拳](CONTACT.md)、暗部与贴身遮挡，再复验失败恢复、F5 跨轮、六轮渲染复练和真实帧耗。手感以真人反馈为准。
