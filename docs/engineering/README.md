# 客户端交接

**客户端接单先读 [CL-08 技术选型与职责](CL-08.md)**。后续业务脚本统一使用 TypeScript 严格模式，桥接选 PuerTS + V8。实时战斗与最终结算归 C++，蓝图、UMG 和 Niagara 承接表现。脚本接入和 Win64 打包待派单验证。

## CL-09 · 当前工程

正式工程统一为仓库根目录的 [Doupo.uproject](../../Doupo.uproject)。后续只在该仓库或其 Git 工作树开发。当前保留 C++ 模块和独立规则测试，使用引擎模板启动。具体角色、场景、技能、UI 和脚本接入等待制作人派单。

使用 UE 5.8.4 Win64 与 VS 2022 C++ 工具链，在项目根目录执行以下命令。将路径替换为实际安装目录下的 Engine 文件夹。首次编译后可用 UE 打开工程，后续仅测试可省略 `-Build`。

```powershell
./Tools/VerifyClient.ps1 -Engine 'D:\Softwares\Epic Game\UE_5.8\Engine' -Build
```

- [模块入口](../../Source/Doupo/Private/Doupo.cpp) 与 [模块依赖](../../Source/Doupo/Doupo.Build.cs) 不加载角色、关卡或战斗数据。编译产物与日志保存在本机。
- [基础规则](../../Source/Doupo/Public/Combat/CombatRules.h) 保留配置读取、动作阶段、输入缓存、闪避与扇形判定，按需显式调用。[规则回归](../../Source/Doupo/Private/Tests/CombatRulesTests.cpp) 使用已有数据作为历史样本，未确定新玩法参数。
- [CL-01](CL-01.md)、[CL-06](CL-06.md)、[CL-07](CL-07.md) 及下方操作只供复盘。外部 `Doupo_Client` 保持原样，主工程不依赖其文件。旧地图、白衣萧炎及对应自动化用例均不属于当前交付。

## 历史记录 · CL-06 乌坦少年预览

在下方 CL-02 训练场中按 **V** 进入或退出角色预览。默认播放 TA-05 两秒防守待机。按 **B** 依次查看 T 姿、抬膝、出拳、骨骼变形测试，再回到待机。按 **C** 将外观旋转 45°，**Z** 依次切换全身、上身、下摆和常规镜头。想看正面，按 V、C 四次、Z。

三个静态姿势来自 [ART-08 / TA-04](../tech-art/WUTAN_CLOTH.md)。待机和变形测试独立循环，移动时会滑步，尚未按输入播放跑步、挥尺和爆步动画。Z 观察模式会临时隐藏训练靶并开启补光，移动、出招、爆步或退出预览时恢复。评估遮挡与实战光照请用常规镜头。V 切回白模可查看占位武器和程序动作。[接入与复测记录](CL-06.md)

## 历史记录 · CL-02 试玩

1. 打开 `../Doupo_Client/Doupo.uproject`（相对主仓库根目录），等待训练场加载。使用默认 Player Start，选择 Play → Selected Viewport，点击视口获取焦点。跨机器交接使用副本根目录的 `Doupo_CL06_UE584.zip`，解压后打开同名工程。保留的 CL-02 压缩包只含白模。
2. WASD 移动，鼠标观察。Tab 或中键锁定。出生点直接左键攻击，每次靶心闪白后再按一次，三段共 100 点伤害。F3 查看动作阶段、扇形、缓存、无敌期和拒绝原因。
3. 在 RECOVERY 阶段按 D + Space，确认能横向爆步。向靶心正面爆步会受碰撞阻挡。Shift+F1 释放鼠标，Esc 结束 PIE。
4. 副本的 `Tools/Verify.ps1` 可复跑 30、60 FPS 测试与 PIE 自动化。操作说明在副本 README。仍需制作人和 GD-03 确认键鼠手感、镜头遮挡与取消窗口。

## 历史记录 · 试炼阶段拆分

| 任务 | 交付与对应规格 |
| --- | --- |
| CL-02 | [控制与战斗](../design/COMBAT.md) 中的移动、镜头、锁定、三段普攻、爆步与后摇取消 |
| CL-03 | [斗技与异火](../design/SKILLS.md)、双资源、格挡、跳跃与 HUD |
| CL-04 | [紫晶翼狮王](../design/BOSS/AMETHYST_LION.md) 的选招、预警、狂化、破韧与受击反馈 |
| CL-05 | [关卡流程](../design/LEVELS/MOUNTAIN_TRIAL.md) 从出生、共鸣到炼化通关和死亡重试 |

交付可玩版本时写明进入地图的方法、操作、已验证范围和待解决问题，方便按 [试玩清单](../qa/ACCEPTANCE_LIST.md) 验收。
