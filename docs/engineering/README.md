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
- CL-10 已清理外部客户端、旧关卡、试玩包与迁移副本。[早期战斗规则](CL-01.md)、[角色预览](CL-06.md) 和 [后山实测](CL-07.md) 只供复盘，旧版启动命令已失效。

交付可玩版本时写明进入地图的方法、操作、已验证范围和待解决问题，方便按 [试玩清单](../qa/ACCEPTANCE_LIST.md) 验收。
