# 客户端交接

**后山按 [GD-06](../design/GD-06.md) 接入和验收。** [CL-08](CL-08.md) 划分职责。实时战斗与结算归 C++，蓝图、UMG 和 Niagara 承接表现。后续业务脚本用 TypeScript 严格模式与 PuerTS + V8，脚本桥接和 Win64 打包待验证。

## CL-12 · 当前工程

仓库根目录的 [Doupo.uproject](../../Doupo.uproject) 是正式工程。默认加载 [L_Training](../../Content/Doupo/Maps/L_Training.umap)，接手查 [CL-12](CL-12.md) 与[任务清单](../project/TASKS.md)。模板地图仅适用于历史基线。

使用 UE 5.8.4 Win64 与 VS 2022 C++ 工具链，在项目根目录执行以下命令。将路径替换为实际安装目录下的 Engine 文件夹。首次编译后可用 UE 打开工程，后续仅测试可省略 `-Build`。

```powershell
./Tools/VerifyClient.ps1 -Engine 'D:\Softwares\Epic Game\UE_5.8\Engine' -Build
```

- [模块入口](../../Source/Doupo/Private/Doupo.cpp) 与 [模块依赖](../../Source/Doupo/Doupo.Build.cs) 与[后山入口](../../Source/Doupo/Private/Training/)同版核对。编译产物与日志保存在本机。
- [基础规则](../../Source/Doupo/Public/Combat/CombatRules.h) 保留配置读取、动作阶段、输入缓存、闪避与扇形判定。[Doupo.Core.CombatRules](../../Source/Doupo/Private/Tests/CombatRulesTests.cpp) 通过只说明基础规则满足样例。跳跃、后闪表现和教学复练还需独立验收。
- CL-10 已清理外部客户端、旧关卡、试玩包与迁移副本。[早期战斗规则](CL-01.md)、[角色预览](CL-06.md) 和 [后山实测](CL-07.md) 只供复盘，旧版启动命令已失效。

交付时写明构建、地图入口和键位。按本关用例附日志、原速实机录像与未验项，交主策划组织真人试玩。
