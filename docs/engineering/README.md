# 客户端交接

**客户端接单先读 [CL-08 技术选型与职责](CL-08.md)**。后续业务脚本统一使用 TypeScript 严格模式，桥接选 PuerTS + V8。实时战斗与最终结算归 C++，蓝图、UMG 和 Niagara 承接表现。脚本接入和 Win64 打包待派单验证。

## CL-11 · 后山修炼

1. 在仓库根目录运行 `./Tools/M1/Training.ps1 -Mode Tests -Build`。默认引擎在 `D:\Softwares\Epic Game\UE_5.8\Engine`，可通过 `-Engine` 修改。测试通过后直接打开 [Doupo.uproject](../../Doupo.uproject)。
2. 默认地图为 [L_Training](../../Content/Doupo/Maps/L_Training.umap)。编辑器先显示月夜环境。按 Alt + P 开始，角色、活动靶与 HUD 在运行时生成。参见[试玩和复验](../../Handoff/M1/README.md)。
3. 启动编辑器前可运行 `./Tools/M1/Training.ps1 -Mode Editor` 实测默认地图、环境层和连续两次 PIE。附加 `-PIECycles 10` 可在每个会话连续完成十轮教学和自由练习。普通 Tests 使用 NullRHI，图像与性能另验。`-Mode Play` 启动独立游戏窗口。`-Mode Replay -FPS 60` 回放一轮教学和三轮自由练习。日志在 `Saved/M1/`，同名测试会覆盖前一轮。

[默认地图配置](../../Config/DefaultEngine.ini) · [C++ 训练逻辑](../../Source/Doupo/Private/Training/) · [构建与验证脚本](../../Tools/M1/Training.ps1) · [录制与对时](../../Tools/QA/PM16/README.md) · [总装复验](../../Tools/QA/PM17/README.md) · [实机接入记录](CL-11.md)。本轮 UE 编辑器版使用 C++ 和项目 UE 资源。脚本桥接和打包仍在 CL-08 后续范围。

## CL-09 · 主工程与基础规则

正式工程统一为仓库根目录的 [Doupo.uproject](../../Doupo.uproject)。后续只在该仓库或其 Git 工作树开发。CL-09 的引擎模板入口已由 CL-11 替换。以下命令用于单独复验早期战斗规则。

使用 UE 5.8.4 Win64 与 VS 2022 C++ 工具链，在项目根目录执行以下命令。将路径替换为实际安装目录下的 Engine 文件夹。首次编译后可用 UE 打开工程，后续仅测试可省略 `-Build`。

```powershell
./Tools/VerifyClient.ps1 -Engine 'D:\Softwares\Epic Game\UE_5.8\Engine' -Build
```

- [模块入口](../../Source/Doupo/Private/Doupo.cpp) 在编辑器中为后山入口临时加载环境层，退出后不写回地图。运行时加载由训练场负责。详见[模块依赖](../../Source/Doupo/Doupo.Build.cs)。编译产物与日志保存在本机。
- [基础规则](../../Source/Doupo/Public/Combat/CombatRules.h) 保留配置读取、动作阶段、输入缓存、闪避与扇形判定，按需显式调用。[规则回归](../../Source/Doupo/Private/Tests/CombatRulesTests.cpp) 使用已有数据作为历史样本，后山专用规则另见 [GD-06](../design/GD-06.md)。
- CL-10 已清理外部客户端、旧关卡、试玩包与迁移副本。[早期战斗规则](CL-01.md)、[角色预览](CL-06.md) 和 [后山实测](CL-07.md) 只供复盘，旧版启动命令已失效。

交付可玩版本时写明进入地图的方法、操作、已验证范围和待解决问题，方便按 [后山试玩清单](../qa/GD-07/README.md) 验收。
