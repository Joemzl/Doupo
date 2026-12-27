# VFX-03 · 3e0d5fe 启动日志补证

2026-12-27，Windows UE 5.8.4-58902052。**13 条来自编辑器启动时的三项 Core 本地化相关冒烟测试。空工程无项目模块、资产或预览脚本也能复现。** 无需修改已发布 Niagara 包，原始中文失败记录保留。此次只用 NullRHI，没有重跑渲染。

## 证据

[原交接](../../../Handoff/VFX03/README.md) 的 Preview/Saved/Logs/VFX03Lab.log 第 1662 行输出中文“空错误”，1667–1679 行连续 13 条 Condition failed，随后才有 Initializing Engine，首张截图在第 279 帧。CL-12 的 Saved/CL12/EngineControl/Control.log 空工程同样 13 条，Saved/CL12/b7213ee/Tests-30.log 亦有 13 条，但后续 Doupo 9 项均 Success。原日志未展开测试名，以本次详细对照定位。

本树 Saved/VFX03/StartupCheck 下空工程 Control.uproject 只含 FileVersion=3、EngineAssociation=5.8。沿用预览的插件、分辨率与启动选项，去掉 ExecutePythonScript，以 NullRHI 代替 RenderOffscreen，加载 NullDrv。仅增加日志详细度。A/B 除日志文件名和语言参数外相同，两次均保持区域 zh-CN。

|日志和 SHA256 前 16 位|启动测试|Condition failed|结束方式|
|---|---:|---:|---|
|default.log · bfcf6ecac235a630，系统中文|429|13|Cmd: Quit 后驻留，仅终止本次空白进程，退出 −1|
|en.log · 9ab886a71c275383，-language=en|429|0|同上，仅用于比较启动段|
|clean.log · b48a8b38b048435a，-language=en|429|0|追加指定测试 15/15 Success，TestExit 正常退出 0，无 Error 行|

三份日志的启动测试名单一致（名称排序后按 LF 连接，UTF-8 SHA256 前缀 631aa8e140d80191）。原始日志留本机，不提交缓存。default.log 的具体分组如下，en.log 和 clean.log 对应三项均 Success。

|行|失败的引擎测试|条数|本机 Engine/Source/Runtime/Core/Tests 下源码|
|---|---|---:|---|
|1846|FUnifiedErrorTest_CreateErrorMessage|7|Experimental/UnifiedError/UnifiedErrorTests.cpp 485–509|
|1854|FUnifiedErrorTest_CreateErrorMessageWithContext|4|同文件 522–533|
|1885|FStructuredLogFormatTest|2|Logging/StructuredLogFormatTest.cpp 256–338|

前两项比较本地化 FText 输出与固定英文，样例在中英文分别输出“空错误”和“Empty error”。第三项用本地化模板与固定格式串比较，日志未提供两个失败表达式的行号。Core/Public/Misc/LowLevelTestAdapter.h:130 的 CHECK 只记通用错误。Runtime/Launch/Private/LaunchEngineLoop.cpp:4376 调 RunSmokeTests，Core/Private/Misc/AutomationTest.cpp:531–605、1243–1270 说明启动测试关闭栈捕获、按测试分组输出，名称为 Log 级别。默认 cooked 和 commandlet 跳过该轮，DataValidation 通过不能证明启动测试通过。

## 处理与重验

中文编辑器仍可能报错，按全日志 Error 判定的 CI 会失败。保留中文检查及日志，不过滤 Condition failed。英文仅作为自动化进程参数，不改用户设置。以下是本次可正常退出的空工程重验入口，使用本机已有 Control.uproject，工作目录为任务树根。复验另取日志名。要求检查 429 项启动结果、目标测试数量、各项结果及退出码，不能只看退出码。

~~~powershell
$d=(Resolve-Path Saved/VFX03/StartupCheck).Path
$ue='D:/Softwares/Epic Game/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$opts=@("$d/Control.uproject",'-WaitMutex','-unattended','-nop4','-nosplash','-NoSound','-NoLiveCoding','-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities','-nullrhi','-NoRestoreOpenAssets','-NoLoadStartupPackages','-NoTextureStreaming','-windowed','-ResX=1280','-ResY=720','-NoScreenMessages','-LogCmds="LogAutomationTest VeryVerbose"',"-abslog=$d/recheck.log",'-language=en','-ExecCmds="Automation RunTests UnifiedError+StructuredLogFormat"','-TestExit="Automation Test Queue Empty"')
(Start-Process -FilePath $ue -WorkingDirectory $d -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru).ExitCode
~~~

CL-12 如需对照，可在其原有 Doupo 测试指令中仅追加进程级语言和详细日志参数，保留项目测试与中文实机专项。本补证没有验证英文主工程、打包版或中文 UI，亦不替代同版实机验收。交制作人和 CL-12 复核。
